#!/usr/bin/env python3
"""Refresh, check and sync Diff snapshots and pins, and report and record upstream checks.
Python 3.9+, standard library only.

External upstreams are fetched into the Upstream cache (see upstream_cache); `--status` never
touches the network. Deciding which upstream changes to adopt stays with the agent.
"""

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import difflib
import json
import os
from pathlib import Path
import re
import sys
from typing import List, Optional

import catalog
import check_record
import intent_docs
import repo
import upstream_cache
import upstream_changes


def _catalog(tree):
    """Return the Skill catalog of `tree`; raise ValueError naming the first tracked or unreadable doc that
    fails to parse. A readable doc without ## Upstream or ## Influences is not tracked, so a broken one is
    left to the pre-commit check."""
    skill_catalog = catalog.read(tree)
    for _, doc in sorted(skill_catalog.docs.items()):
        if doc.parsed is None and doc.declares_sources is not False:
            raise ValueError("{}: {}".format(doc.path, skill_catalog.problem(doc.path)))
    return skill_catalog


def tracked(tree):
    """Return the skills in `tree` with an upstream or influences as catalog.Doc values (see _catalog)."""
    return _catalog(tree).tracked()


def _draws_on(item, repo_url):
    """Whether the item is adapted from, influenced by or cites the external upstream `repo_url`."""
    return (
        bool(item.upstream and item.upstream.repo == repo_url)
        or any(i.repo == repo_url for i in item.influences)
        or any(c.repo == repo_url for c in item.cited)
    )


def _named(candidates, names):
    """Return the candidates, limited to `names` when given; every name must be a candidate."""
    missing = set(names or ()) - {item.name for item in candidates}
    if missing:
        raise ValueError(
            "no upstream documentation found for {}".format(", ".join(sorted(missing)))
        )
    return [item for item in candidates if not names or item.name in names]


def _refs(selected, url):
    """Return the baselines and pins from `url` that the selected docs name."""
    refs = set()
    for item in selected:
        if item.upstream and item.upstream.repo == url:
            refs.add(item.upstream.baseline)
        refs.update(i.pin for i in item.influences if i.repo == url)
        refs.update(c.pin for c in item.cited if c.repo == url)
    return refs


def _select(candidates, names, repo_url):
    """Return the candidates drawing on `repo_url`, limited to `names`."""
    named = _named(candidates, names)
    selected = [item for item in named if _draws_on(item, repo_url)]
    others = {item.name for item in named} - {item.name for item in selected}
    if names and others:
        raise ValueError(
            "not adapted from or influenced by {}: {}".format(
                repo_url, ", ".join(sorted(others))
            )
        )
    return selected


OPTIONAL = {
    "agents/openai.yaml"
}  # Upstream files a skill may lack: many suites ship no UI metadata.


def patch(before, after, source, local):
    """Return the unified diff from upstream `source` to `local`; a None `before` means the source lacks the file."""
    lines = difflib.unified_diff(
        ("" if before is None else before)
        .replace("\r\n", "\n")
        .splitlines(keepends=True),
        after.replace("\r\n", "\n").splitlines(keepends=True),
        fromfile="/dev/null" if before is None else "upstream/" + source,
        tofile=local,
    )
    return "".join(
        line if line.endswith("\n") else line + "\n\\ No newline at end of file\n"
        for line in lines
    )


def _sources(tree, item, role):
    """Return the texts of the item's upstream FILES in `tree`, where `role` names that tree in errors.

    An OPTIONAL file the tree lacks is None; any other missing file is an error.
    """
    texts = []
    for filename in catalog.FILES:
        path = item.upstream.source + "/" + filename
        try:
            texts.append(tree.read(path))
        except (OSError, ValueError) as error:
            if filename in OPTIONAL and path not in tree.paths():
                texts.append(None)
                continue
            raise ValueError("missing {} file {}".format(role, path)) from error
    return texts


def _snapshot(item, tree, sources, target):
    """Return the item's doc text with its Diff rebuilt from upstream `sources` against its files in `tree`."""
    patches = []
    for filename, before in zip(catalog.FILES, sources):
        local = catalog.skill_path(catalog.SKILLS, item.name, filename)
        try:
            after = tree.read(local)
        except (OSError, ValueError) as error:
            raise ValueError("missing local file " + local) from error
        patches.append(
            (
                filename,
                patch(before, after, item.upstream.source + "/" + filename, local),
            )
        )
    return intent_docs.with_diff(item.parsed, target, patches)


def snapshot_in_repo(tree, item, skill_catalog):
    """Return the in-repo adaptation's doc text with its Diff rebuilt from its source's files in `tree`.

    Raise ValueError when its upstream chain leads back to it or a file is missing.
    """
    chain = skill_catalog.cycle(item)
    if chain:
        raise ValueError("in-repo adaptation cycle: " + " -> ".join(chain))
    return _snapshot(item, tree, _sources(tree, item, "in-repo upstream"), None)


def _commit(at, sha, role):
    try:
        return at(
            sha
        )  # The cache may lack a documented commit that upstream no longer has.
    except ValueError as error:
        raise ValueError(
            "{} {} is not in the upstream: {}".format(role, sha, error)
        ) from error


def _require(tree, path):
    if path not in tree.paths():
        raise ValueError("missing upstream file " + path)


def _snapshot_external(item, tree, url, current, target, at):
    """Return (text synced to `target`, report fields) for an item drawing on `url`: its Diff rebuilt at
    `target` if `url` is its upstream, and its influence and cited-file pins from `url` moved there.

    `diff_stale` says whether the Diff needs a refresh at its own baseline; `pins_behind` whether any
    baseline or pin from `url` lags `target`. A moved influence or cited file is an error.
    """
    text, fields, refs = item.parsed.text, {}, []
    if item.upstream and item.upstream.repo == url:
        baseline = item.upstream.baseline
        refs.append(baseline)
        at_baseline = _sources(_commit(at, baseline, "baseline"), item, "baseline")
        fields["diff_stale"] = _snapshot(item, tree, at_baseline, baseline) != text
        text = _snapshot(item, tree, _sources(current, item, "upstream"), target)
    pinned = [(i.source + "/SKILL.md", i.pin) for i in item.influences if i.repo == url]
    pinned += [(c.path, c.pin) for c in item.cited if c.repo == url]
    for path, pin in pinned:
        _require(current, path)
        refs.append(pin)
    if pinned:
        text = intent_docs.with_pins(intent_docs.parse(text), url, target)
    fields["pins_behind"] = any(ref != target for ref in refs)
    return text, fields


def _compare(selected, snapshot):
    """Return (pending, report) from `snapshot(item)` -> (updated text, report fields); errors name the doc."""
    pending, report = [], []
    for item in selected:
        try:
            updated, fields = snapshot(item)
        except ValueError as error:
            raise ValueError("{}: {}".format(item.path, error)) from error
        if updated != item.parsed.text:
            pending.append((item.path, updated))
        report.append(dict(skill=item.name, **fields))
    return pending, report


def prepare(tree, url, target, at, names=None):
    """Compare the skills adapted from or influenced by the external upstream `url` with its tree at `target`.

    `at(commit)` returns the upstream tree at a full commit SHA, raising ValueError for an unknown commit.
    Return (pending, report): pending is a list of (doc path, updated text) whose Diffs are rebuilt at
    `target` and whose baselines and pins from `url` move to it.
    """
    selected = _select(tracked(tree), names, url)
    if not selected:
        raise ValueError("no skills are adapted from or influenced by " + url)
    current = at(target)
    return _compare(
        selected, lambda item: _snapshot_external(item, tree, url, current, target, at)
    )


def refresh(tree, at, names=None):
    """Rebuild each adapted skill's Diff after a local edit: an external upstream's at its own baseline,
    an in-repo upstream's from its source's files in `tree`. Baselines and pins never move.

    `at(url, commit)` returns an external upstream's tree at a full commit SHA. Return (pending, report).
    """
    skill_catalog = _catalog(tree)

    def rebuilt(item):
        if item.upstream.in_repo:
            text, fields = (
                snapshot_in_repo(tree, item, skill_catalog),
                dict(source=item.upstream.source),
            )
        else:
            url, baseline = item.upstream.repo, item.upstream.baseline
            sources = _sources(
                _commit(lambda commit: at(url, commit), baseline, "baseline"),
                item,
                "baseline",
            )
            text, fields = (
                _snapshot(item, tree, sources, baseline),
                dict(baseline=baseline),
            )
        return text, dict(fields, diff_stale=text != item.parsed.text)

    return _compare(_named(skill_catalog.adaptations(), names), rebuilt)


@dataclass(frozen=True)
class Status:
    """Report whether each external upstream's check is due, without touching the network."""

    def run(self, tree, now, cache):
        return 0, check_record.status(tracked(tree), check_record.load(tree.root), now)


@dataclass(frozen=True)
class Refresh:
    """Rebuild stale Diff snapshots after local edits, fetching only baselines the cache lacks."""

    skills: Optional[List[str]]

    def run(self, tree, now, cache):
        return _finish(tree, refresh(tree, cache.tree, self.skills))


@dataclass(frozen=True)
class Check:
    """Fetch `upstream`, compare every skill drawing on it at `ref`, by default the remote's HEAD, and
    report what changed in the sources they draw on, without writing tracked files. Exit 1 when a
    source changed. A check of the remote's HEAD records itself."""

    upstream: str
    ref: Optional[str]

    def run(self, tree, now, cache):
        selected = _select(tracked(tree), None, self.upstream)
        wanted = _refs(selected, self.upstream) | (
            {self.ref} if self.ref and FULL_SHA.fullmatch(self.ref) else set()
        )
        head = cache.fetch(
            self.upstream, wanted
        )  # Every commit at once: no branch may reach a baseline.
        target = cache.resolve(self.upstream, self.ref) if self.ref else head
        at = lambda commit: cache.tree(self.upstream, commit)  # noqa: E731
        _, skills = prepare(tree, self.upstream, target, at)
        last = check_record.load(tree.root).get(self.upstream)
        history = cache.history(
            self.upstream, last.get("upstream_sha") if isinstance(last, dict) else None
        )
        changes = upstream_changes.compare(selected, self.upstream, target, at, history)
        recorded = self.ref is None or target == head
        if recorded:
            _record(tree, self.upstream, target, now)
        return int(changes["changed"]), dict(
            target=target, recorded=recorded, **changes, skills=skills
        )


@dataclass(frozen=True)
class Sync:
    """Rebuild the Diffs of skills drawing on `upstream` at the reviewed commit `ref` and move their
    baselines and pins to it. A sync of every skill at the remote's HEAD records itself as a check."""

    upstream: str
    ref: str
    skills: Optional[List[str]]

    def run(self, tree, now, cache):
        compared = prepare(
            tree,
            self.upstream,
            self.ref,
            lambda commit: cache.tree(self.upstream, commit),
            self.skills,
        )
        status, output = _finish(tree, compared, target=self.ref)
        recorded = not self.skills and cache.head(self.upstream) == self.ref
        if recorded:
            _record(tree, self.upstream, self.ref, now)
        return status, dict(output, recorded=recorded)


def _record(tree, url, sha, now):
    """Record a completed check of every skill drawing on `url` at `sha`, under a lock so sessions sharing
    the clone keep each other's records."""
    with upstream_cache.lock(check_record.path(tree.root)):
        check_record.save(
            tree.root,
            check_record.record(
                tracked(tree), check_record.load(tree.root), url, sha, now
            ),
        )


def _finish(tree, compared, target=None):
    """Write the pending docs; every selected doc was validated before any is written."""
    pending, report = compared
    for path, content in pending:
        repo.atomic_write(tree.root / path, content)
    output = dict(skills=report, written=len(pending))
    if target:
        output = dict(target=target, **output)
    return 0, output


FULL_SHA = re.compile(r"[0-9a-f]{40}")


def _parser():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--status",
        action="store_true",
        help="report whether each external upstream's 30-day check is due and why, and list the "
        "skills drawing on each; no network access",
    )
    modes.add_argument(
        "--refresh",
        action="store_true",
        help="after local edits, rebuild every stale Diff: external ones at their own baselines, "
        "in-repo ones from their sources; never moves baselines or pins",
    )
    modes.add_argument(
        "--check",
        metavar="URL",
        help="fetch the external upstream and compare every skill drawing on it; read-only",
    )
    modes.add_argument(
        "--sync",
        metavar="URL",
        help="with --ref SHA, rebuild Diffs at that reviewed commit and move baselines and pins to it",
    )
    parser.add_argument(
        "--ref",
        help="the commit to compare: any ref for --check, a full SHA for --sync",
    )
    parser.add_argument(
        "--skill",
        action="append",
        dest="skills",
        help="limit --refresh or --sync to a skill; repeat as needed",
    )
    return parser


def plan(argv):
    """Return the command for `argv` (Status, Refresh, Check or Sync), each with
    `run(tree, now, cache) -> (exit status, JSON output)`; raise ValueError for an invalid combination of options."""
    args = _parser().parse_args(argv)
    if args.ref and not (args.check or args.sync):
        raise ValueError("--ref applies to --check and --sync")
    if args.skills and not (args.refresh or args.sync):
        raise ValueError(
            "--skill applies to --refresh and --sync; a check compares every skill"
        )
    if args.status:
        return Status()
    if args.refresh:
        return Refresh(args.skills)
    if args.check:
        return Check(args.check, args.ref)
    if args.sync:
        if not args.ref or not FULL_SHA.fullmatch(args.ref):
            raise ValueError(
                "--sync requires --ref with the full commit SHA that the check reviewed"
            )
        return Sync(args.sync, args.ref, args.skills)
    raise ValueError("choose a mode: --status, --refresh, --check URL or --sync URL")


# Variables that point Git at one repository, such as a hook's temporary index. This tool works
# in several repositories, so it must never inherit them.
REPOSITORY_ENVIRONMENT = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_OBJECT_DIRECTORY",
    "GIT_COMMON_DIR",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_PREFIX",
    "GIT_NAMESPACE",
    "GIT_SHALLOW_FILE",
    "GIT_GRAFT_FILE",
    "GIT_REPLACE_REF_BASE",
    "GIT_NO_REPLACE_OBJECTS",
)


def main(argv=None):
    try:
        command = plan(argv)
    except ValueError as error:
        _parser().error(str(error))
    for name in REPOSITORY_ENVIRONMENT:
        os.environ.pop(name, None)
    os.environ.update(
        GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never"
    )  # Fail rather than wait for a login.
    cache = None
    try:
        root = repo.toplevel(Path.cwd())
        with (
            repo.WorkingTree(root) as tree,
            upstream_cache.Cache(upstream_cache.directory(root)) as cache,
        ):
            status, output = command.run(tree, datetime.now(timezone.utc), cache)
    except (ValueError, OSError) as error:
        print(str(error), file=sys.stderr)
        if cache is not None:
            print(
                "upstream cache: {} (safe to delete)".format(cache.directory),
                file=sys.stderr,
            )
        return 2
    print(json.dumps(dict(output, cache=str(cache.directory)), indent=2))
    return status


if __name__ == "__main__":
    sys.exit(main())
