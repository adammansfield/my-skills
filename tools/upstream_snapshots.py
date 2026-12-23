#!/usr/bin/env python3
"""Refresh, check and sync Diff snapshots and pins, and report and record upstream
checks. Python 3.9+, standard library only.

External upstreams are fetched into the Upstream cache (see upstream_cache); `--status`
never touches the network. Deciding which upstream changes to adopt stays with the
agent.
"""

# Annotations here stay evaluated, without `from __future__ import annotations`: tests
# load this module by path without registering it in sys.modules, and dataclasses then
# fail on string annotations. So Optional and Union stay instead of `X | None`.
# ruff: noqa: FA100

import argparse
import difflib
import json
import os
import re
import sys
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Protocol, Union

import catalog
import check_record
import intent_docs
import repo
import upstream_cache
import upstream_changes

# (pending, report): pending (doc path, updated text) pairs, and a report per skill.
Compared = tuple[list[tuple[str, str]], list[dict[str, object]]]


class RootedTree(repo.Tree, Protocol):
    """A tree of files under a directory, such as repo.WorkingTree."""

    root: Path


class Cache(Protocol):
    """The Upstream cache that commands read, such as upstream_cache.Cache."""

    def fetch(self, url: str, commits: Iterable[str] = ...) -> str: ...

    def head(self, url: str) -> Optional[str]: ...

    def resolve(self, url: str, ref: str) -> str: ...

    def tree(self, url: str, commit: str) -> repo.Tree: ...

    def history(
        self, url: str, last_check: Optional[str] = ...
    ) -> upstream_changes.History: ...


def _catalog(tree: repo.Tree) -> catalog.Catalog:
    """Return the Skill catalog of `tree`; raise ValueError naming the first tracked or
    unreadable doc that fails to parse. A readable doc without ## Upstream or
    ## Influences is not tracked, so a broken one is left to the pre-commit check."""
    skill_catalog = catalog.read(tree)
    for _, doc in sorted(skill_catalog.docs.items()):
        if doc.parsed is None and doc.declares_sources is not False:
            raise ValueError(f"{doc.path}: {skill_catalog.problem(doc.path)}")
    return skill_catalog


def tracked(tree: repo.Tree) -> list[catalog.Doc]:
    """Return the skills in `tree` with an upstream or influences as catalog.Doc values
    (see _catalog)."""
    return _catalog(tree).tracked()


def _parsed(item: catalog.Doc) -> intent_docs.IntentDoc:
    """Return the parsed intent doc of a tracked skill, which always has one."""
    if item.parsed is None:
        raise ValueError(f"{item.path} is not a parsed intent doc")
    return item.parsed


def _upstream(item: catalog.Doc) -> intent_docs.Upstream:
    """Return the upstream of an adapted skill, which always has one."""
    if item.upstream is None:
        raise ValueError(f"{item.path} names no upstream")
    return item.upstream


def _draws_on(item: catalog.Doc, repo_url: str) -> bool:
    """Whether the item is adapted from, influenced by or cites the external upstream
    `repo_url`."""
    return (
        bool(item.upstream and item.upstream.repo == repo_url)
        or any(i.repo == repo_url for i in item.influences)
        or any(c.repo == repo_url for c in item.cited)
    )


def _named(
    candidates: Sequence[catalog.Doc], names: Optional[Collection[str]]
) -> list[catalog.Doc]:
    """Return the candidates, limited to `names` when given; every name must be a
    candidate."""
    missing = set(names or ()) - {item.name for item in candidates}
    if missing:
        raise ValueError(
            f"no upstream documentation found for {', '.join(sorted(missing))}"
        )
    return [item for item in candidates if not names or item.name in names]


def _refs(selected: Iterable[catalog.Doc], url: str) -> set[str]:
    """Return the baselines and pins from `url` that the selected docs name."""
    refs: set[str] = set()
    for item in selected:
        upstream = item.upstream
        # An external upstream always has a baseline.
        if upstream and upstream.repo == url and upstream.baseline is not None:
            refs.add(upstream.baseline)
        refs.update(i.pin for i in item.influences if i.repo == url)
        refs.update(c.pin for c in item.cited if c.repo == url)
    return refs


def _select(
    candidates: Sequence[catalog.Doc],
    names: Optional[Collection[str]],
    repo_url: str,
) -> list[catalog.Doc]:
    """Return the candidates drawing on `repo_url`, limited to `names`."""
    named = _named(candidates, names)
    selected = [item for item in named if _draws_on(item, repo_url)]
    others = {item.name for item in named} - {item.name for item in selected}
    if names and others:
        raise ValueError(
            f"not adapted from or influenced by {repo_url}: {', '.join(sorted(others))}"
        )
    return selected


OPTIONAL = {
    "agents/openai.yaml"
}  # Upstream files a skill may lack: many suites ship no UI metadata.


def patch(before: Optional[str], after: str, source: str, local: str) -> str:
    """Return the unified diff from upstream `source` to `local`; a None `before` means
    the source lacks the file."""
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


def _sources(tree: repo.Tree, item: catalog.Doc, role: str) -> list[Optional[str]]:
    """Return the texts of the item's upstream FILES in `tree`, where `role` names that
    tree in errors.

    An OPTIONAL file the tree lacks is None; any other missing file is an error.
    """
    texts: list[Optional[str]] = []
    for filename in catalog.FILES:
        path = _upstream(item).source + "/" + filename
        try:
            texts.append(tree.read(path))
        except (OSError, ValueError) as error:
            if filename in OPTIONAL and path not in tree.paths():
                texts.append(None)
                continue
            raise ValueError(f"missing {role} file {path}") from error
    return texts


def _snapshot(
    item: catalog.Doc,
    tree: repo.Tree,
    sources: Sequence[Optional[str]],
    target: Optional[str],
) -> str:
    """Return the item's doc text with its Diff rebuilt from upstream `sources` against
    its files in `tree`."""
    patches: list[tuple[str, str]] = []
    for filename, before in zip(catalog.FILES, sources):
        local = catalog.skill_path(catalog.SKILLS, item.name, filename)
        try:
            after = tree.read(local)
        except (OSError, ValueError) as error:
            raise ValueError("missing local file " + local) from error
        patches.append(
            (
                filename,
                patch(before, after, _upstream(item).source + "/" + filename, local),
            )
        )
    return intent_docs.with_diff(_parsed(item), target, patches)


def snapshot_in_repo(
    tree: repo.Tree, item: catalog.Doc, skill_catalog: catalog.Catalog
) -> str:
    """Return the in-repo adaptation's doc text with its Diff rebuilt from its source's
    files in `tree`.

    Raise ValueError when its upstream chain leads back to it or a file is missing.
    """
    chain = skill_catalog.cycle(item)
    if chain:
        raise ValueError("in-repo adaptation cycle: " + " -> ".join(chain))
    return _snapshot(item, tree, _sources(tree, item, "in-repo upstream"), None)


def _commit(at: Callable[[str], repo.Tree], sha: str, role: str) -> repo.Tree:
    try:
        return at(
            sha
        )  # The cache may lack a documented commit that upstream no longer has.
    except ValueError as error:
        raise ValueError(f"{role} {sha} is not in the upstream: {error}") from error


def _require(tree: repo.Tree, path: str) -> None:
    if path not in tree.paths():
        raise ValueError("missing upstream file " + path)


def _snapshot_external(  # noqa: PLR0913, PLR0917 - one item's whole comparison context
    item: catalog.Doc,
    tree: repo.Tree,
    url: str,
    current: repo.Tree,
    target: str,
    at: Callable[[str], repo.Tree],
) -> tuple[str, dict[str, object]]:
    """Return (text synced to `target`, report fields) for an item drawing on `url`: its
    Diff rebuilt at `target` if `url` is its upstream, and its influence and cited-file
    pins from `url` moved there.

    `diff_stale` says whether the Diff needs a refresh at its own baseline;
    `pins_behind` whether any baseline or pin from `url` lags `target`. A moved
    influence or cited file is an error.
    """
    text = _parsed(item).text
    fields: dict[str, object] = {}
    refs: list[str] = []
    upstream = item.upstream
    # An external upstream always has a baseline.
    if upstream and upstream.repo == url and upstream.baseline is not None:
        baseline = upstream.baseline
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


def _compare(
    selected: Iterable[catalog.Doc],
    snapshot: Callable[[catalog.Doc], tuple[str, dict[str, object]]],
) -> Compared:
    """Return (pending, report) from `snapshot(item)` -> (updated text, report fields);
    errors name the doc."""
    pending: list[tuple[str, str]] = []
    report: list[dict[str, object]] = []
    for item in selected:
        try:
            updated, fields = snapshot(item)
        except ValueError as error:
            raise ValueError(f"{item.path}: {error}") from error
        if updated != _parsed(item).text:
            pending.append((item.path, updated))
        report.append({"skill": item.name, **fields})
    return pending, report


def prepare(
    tree: repo.Tree,
    url: str,
    target: str,
    at: Callable[[str], repo.Tree],
    names: Optional[Collection[str]] = None,
) -> Compared:
    """Compare the skills adapted from or influenced by the external upstream `url` with
    its tree at `target`.

    `at(commit)` returns the upstream tree at a full commit SHA, raising ValueError for
    an unknown commit. Return (pending, report): pending is a list of (doc path, updated
    text) whose Diffs are rebuilt at `target` and whose baselines and pins from `url`
    move to it.
    """
    selected = _select(tracked(tree), names, url)
    if not selected:
        raise ValueError("no skills are adapted from or influenced by " + url)
    current = at(target)
    return _compare(
        selected, lambda item: _snapshot_external(item, tree, url, current, target, at)
    )


def refresh(
    tree: repo.Tree,
    at: Callable[[str, str], repo.Tree],
    names: Optional[Collection[str]] = None,
) -> Compared:
    """Rebuild each adapted skill's Diff after a local edit: an external upstream's at
    its own baseline, an in-repo upstream's from its source's files in `tree`.
    Baselines and pins never move.

    `at(url, commit)` returns an external upstream's tree at a full commit SHA. Return
    (pending, report).
    """
    skill_catalog = _catalog(tree)

    def rebuilt(item: catalog.Doc) -> tuple[str, dict[str, object]]:
        upstream = _upstream(item)
        fields: dict[str, object]
        if upstream.in_repo:
            text = snapshot_in_repo(tree, item, skill_catalog)
            fields = {"source": upstream.source}
        else:
            url, baseline = _external(upstream)
            sources = _sources(
                _commit(lambda commit: at(url, commit), baseline, "baseline"),
                item,
                "baseline",
            )
            text = _snapshot(item, tree, sources, baseline)
            fields = {"baseline": baseline}
        return text, dict(fields, diff_stale=text != _parsed(item).text)

    return _compare(_named(skill_catalog.adaptations(), names), rebuilt)


def _external(upstream: intent_docs.Upstream) -> tuple[str, str]:
    """Return the repository URL and baseline of an external upstream."""
    if upstream.repo is None or upstream.baseline is None:
        raise ValueError("an in-repo upstream has no repository or baseline")
    return upstream.repo, upstream.baseline


@dataclass(frozen=True)
class Status:
    """Report whether each external upstream's check is due, without touching the
    network."""

    def run(
        self,
        tree: RootedTree,
        now: datetime,
        cache: Cache,  # noqa: ARG002 - every command's run takes the same arguments
    ) -> tuple[int, Mapping[str, object]]:
        return 0, check_record.status(tracked(tree), check_record.load(tree.root), now)


@dataclass(frozen=True)
class Refresh:
    """Rebuild stale Diff snapshots after local edits, fetching only baselines the cache
    lacks."""

    skills: Optional[list[str]]

    def run(
        self,
        tree: RootedTree,
        now: datetime,  # noqa: ARG002 - every command's run takes the same arguments
        cache: Cache,
    ) -> tuple[int, Mapping[str, object]]:
        return _finish(tree, refresh(tree, cache.tree, self.skills))


@dataclass(frozen=True)
class Check:
    """Fetch `upstream`, compare every skill drawing on it at `ref`, by default the
    remote's HEAD, and report what changed in the sources they draw on, without writing
    tracked files. Exit 1 when a source changed. A check of the remote's HEAD records
    itself."""

    upstream: str
    ref: Optional[str]

    def run(
        self, tree: RootedTree, now: datetime, cache: Cache
    ) -> tuple[int, Mapping[str, object]]:
        selected = _select(tracked(tree), None, self.upstream)
        wanted: set[str] = _refs(selected, self.upstream) | (
            {self.ref} if self.ref and FULL_SHA.fullmatch(self.ref) else set()
        )
        head = cache.fetch(
            self.upstream, wanted
        )  # Every commit at once: no branch may reach a baseline.
        target = cache.resolve(self.upstream, self.ref) if self.ref else head

        def at(commit: str) -> repo.Tree:
            return cache.tree(self.upstream, commit)

        _, skills = prepare(tree, self.upstream, target, at)
        last = check_record.load(tree.root).get(self.upstream)
        record: dict[str, object] = {**last} if isinstance(last, dict) else {}
        last_sha = record.get("upstream_sha")
        history = cache.history(
            self.upstream, last_sha if isinstance(last_sha, str) else None
        )
        changes = upstream_changes.compare(selected, self.upstream, target, at, history)
        recorded = self.ref is None or target == head
        if recorded:
            _record(tree, self.upstream, target, now)
        return int(changes["changed"]), {
            "target": target,
            "recorded": recorded,
            **changes,
            "skills": skills,
        }


@dataclass(frozen=True)
class Sync:
    """Rebuild the Diffs of skills drawing on `upstream` at the reviewed commit `ref`
    and move their baselines and pins to it. A sync of every skill at the remote's HEAD
    records itself as a check."""

    upstream: str
    ref: str
    skills: Optional[list[str]]

    def run(
        self, tree: RootedTree, now: datetime, cache: Cache
    ) -> tuple[int, Mapping[str, object]]:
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


def _record(tree: RootedTree, url: str, sha: str, now: datetime) -> None:
    """Record a completed check of every skill drawing on `url` at `sha`, under a lock
    so sessions sharing the clone keep each other's records."""
    with upstream_cache.lock(check_record.path(tree.root)):
        check_record.save(
            tree.root,
            check_record.record(
                tracked(tree), check_record.load(tree.root), url, sha, now
            ),
        )


def _finish(
    tree: RootedTree, compared: Compared, target: Optional[str] = None
) -> tuple[int, dict[str, object]]:
    """Write the pending docs; every selected doc was validated before any is
    written."""
    pending, report = compared
    for path, content in pending:
        repo.atomic_write(tree.root / path, content)
    output: dict[str, object] = {"skills": report, "written": len(pending)}
    if target:
        output = {"target": target, **output}
    return 0, output


FULL_SHA = re.compile(r"[0-9a-f]{40}")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--status",
        action="store_true",
        help="report whether each external upstream's 30-day check is due and why, and "
        "list the skills drawing on each; no network access",
    )
    modes.add_argument(
        "--refresh",
        action="store_true",
        help="after local edits, rebuild every stale Diff: external ones at their own "
        "baselines, in-repo ones from their sources; never moves baselines or pins",
    )
    modes.add_argument(
        "--check",
        metavar="URL",
        help="fetch the external upstream and compare every skill drawing on it; "
        "read-only",
    )
    modes.add_argument(
        "--sync",
        metavar="URL",
        help="with --ref SHA, rebuild Diffs at that reviewed commit and move baselines "
        "and pins to it",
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


def plan(argv: Optional[Sequence[str]]) -> Union[Status, Refresh, Check, Sync]:
    """Return the command for `argv` (Status, Refresh, Check or Sync), each with
    `run(tree, now, cache) -> (exit status, JSON output)`; raise ValueError for an
    invalid combination of options."""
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


# Variables that point Git at one repository, such as a hook's temporary index. This
# tool works in several repositories, so it must never inherit them.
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


def main(argv: Optional[Sequence[str]] = None) -> int:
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
                f"upstream cache: {cache.directory} (safe to delete)",
                file=sys.stderr,
            )
        return 2
    print(json.dumps(dict(output, cache=str(cache.directory)), indent=2))
    return status


if __name__ == "__main__":
    sys.exit(main())
