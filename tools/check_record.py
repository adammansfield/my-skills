"""Decide when each external upstream's check is due, from Check records. Python 3.9+, standard library only.

A Check record notes, for one external upstream, when it was last compared, at which upstream
commit, and each entry that comparison covered: a skill, the kind of source it draws on
(upstream, influence or cited), the source's path, and its baseline or pin then.

An entry stays fresh for 30 days after the check when the same skill and source was checked and
its baseline or pin is unchanged or now equals the checked commit, as after a sync. A new entry is
due even if pinned to the checked commit, since nothing compared it. A missing record, or one in
an older format, makes its upstream due.
`status` and `record` are pure; `load` and `save` keep records in the clone's Git directory.
"""

from datetime import datetime, timedelta
import json
from pathlib import Path
import re

import repo


FRESH_FOR = timedelta(days=30)
SHA = re.compile(r"[0-9a-f]{40}")
VERSION = 2  # Version 1 kept a hash of the scope, which could not say what changed.


def status(tracked, records, now):
    """Report whether each external upstream's check is due, and why.

    `tracked` are the skills with an upstream, influences or cited files (catalog.Doc values);
    `records` maps upstream URL to its record. In-repo adaptations are listed but never due: the
    pre-commit check keeps them current.
    """
    upstreams = [
        _status(url, items, records.get(url), now)
        for url, items in sorted(_external(tracked).items())
    ]
    return dict(
        due=any(u["due"] for u in upstreams),
        upstreams=upstreams,
        in_repo=[a.name for a in tracked if a.upstream and a.upstream.in_repo],
        skills=[a.name for a in tracked],
    )


def record(tracked, records, url, sha, now):
    """Return `records` with a completed check of every skill drawing on `url`, compared at commit `sha`."""
    if not SHA.fullmatch(sha):
        raise ValueError("record a full upstream commit SHA")
    items = _external(tracked).get(url)
    if not items:
        raise ValueError(
            "no skills are adapted from, influenced by or cite " + str(url)
        )
    return dict(
        records,
        **{
            url: dict(
                checked_at=now.isoformat(),
                upstream_sha=sha,
                entries=[list(entry) for entry in _entries(url, items)],
            )
        },
    )


def path(root):
    """The file that holds the records, in Git's common directory so every worktree of the clone
    shares it; Git neither tracks nor pushes it."""
    common = Path(repo.git(root, "rev-parse", "--git-common-dir").strip())
    return (
        common if common.is_absolute() else Path(root) / common
    ) / "upstream-check.json"


def load(root):
    """Return the stored records; an unreadable, malformed or older-format file holds none."""
    try:
        stored = json.loads(path(root).read_bytes().decode("utf-8"))
        records = stored["upstreams"] if stored.get("version") == VERSION else {}
        return records if isinstance(records, dict) else {}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {}


def save(root, records):
    repo.atomic_write(
        path(root),
        json.dumps(dict(version=VERSION, upstreams=records), indent=2) + "\n",
    )


def _external(tracked):
    """Map each external repository URL to the skills drawing on it as an upstream, influences or cited files."""
    groups = {}
    for item in tracked:
        repos = [i.repo for i in item.influences] + [c.repo for c in item.cited]
        if item.upstream and not item.upstream.in_repo:
            repos.append(item.upstream.repo)
        for url in sorted(set(repos)):
            groups.setdefault(url, []).append(item)
    return groups


def _entries(url, items):
    """Return the sorted (skill, kind, source, baseline or pin) entries that `items` draw on from `url`."""
    entries = []
    for a in items:
        if a.upstream and a.upstream.repo == url:
            entries.append((a.name, "upstream", a.upstream.source, a.upstream.baseline))
        entries.extend(
            (a.name, "influence", i.source, i.pin)
            for i in a.influences
            if i.repo == url
        )
        entries.extend(
            (a.name, "cited", c.path, c.pin) for c in a.cited if c.repo == url
        )
    return sorted(entries)


def _status(url, items, entry, now):
    found = dict(url=url, skills=[a.name for a in items], due_entries=[])
    try:
        checked = datetime.fromisoformat(entry["checked_at"])
        sha = entry["upstream_sha"]
        if checked.tzinfo is None or checked > now or not SHA.fullmatch(sha):
            raise ValueError("invalid check record")
        recorded = {(s, kind, source): ref for s, kind, source, ref in entry["entries"]}
    except (ValueError, KeyError, TypeError):
        return dict(
            found,
            due=True,
            checked_at=None,
            upstream_sha=None,
            reason="no check recorded",
        )
    found.update(checked_at=entry["checked_at"], upstream_sha=sha)
    if now - checked >= FRESH_FOR:
        return dict(found, due=True, reason="last checked 30 or more days ago")
    for skill, kind, source, ref in _entries(url, items):
        before = recorded.get((skill, kind, source))
        if before is None:
            found["due_entries"].append(
                dict(skill=skill, kind=kind, source=source, reason="not checked before")
            )
        elif ref not in (before, sha):
            found["due_entries"].append(
                dict(
                    skill=skill,
                    kind=kind,
                    source=source,
                    reason="baseline or pin changed since the check",
                )
            )
    due = bool(found["due_entries"])
    return dict(
        found, due=due, reason="entries changed since the last check" if due else None
    )
