"""Decide when each external upstream's check is due, from Check records.
Python 3.9+, standard library only.

A Check record notes, for one external upstream, when it was last compared, at which
upstream commit, and each entry that comparison covered: a skill, the kind of source it
draws on (upstream, influence or cited), the source's path, and its baseline or pin
then.

An entry stays fresh for 30 days after the check when the same skill and source was
checked and its baseline or pin is unchanged or now equals the checked commit, as after
a sync. A new entry is due even if pinned to the checked commit, since nothing compared
it. A missing record, or one in an older format, makes its upstream due.
`status` and `record` are pure; `load` and `save` keep records in the clone's Git
directory.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable
from datetime import datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, TypedDict

import repo

if TYPE_CHECKING:
    import os
    from collections.abc import Mapping, Sequence

    from catalog import Doc

FRESH_FOR = timedelta(days=30)
SHA = re.compile(r"[0-9a-f]{40}")
VERSION = 2  # Version 1 kept a hash of the scope, which could not say what changed.


class DueEntry(TypedDict):
    """An entry that makes its upstream's check due."""

    skill: str
    kind: str
    source: str
    reason: str


class UpstreamStatus(TypedDict):
    """Whether one external upstream's check is due, and why."""

    url: str
    skills: list[str]
    due_entries: list[DueEntry]
    due: bool
    checked_at: str | None
    upstream_sha: str | None
    reason: str | None


class Status(TypedDict):
    due: bool
    upstreams: list[UpstreamStatus]
    in_repo: list[str]
    skills: list[str]


def status(
    tracked: Sequence[Doc], records: Mapping[str, object], now: datetime
) -> Status:
    """Report whether each external upstream's check is due, and why.

    `tracked` are the skills with an upstream, influences or cited files (catalog.Doc
    values); `records` maps upstream URL to its record. In-repo adaptations are listed
    but never due: the pre-commit check keeps them current.
    """
    upstreams = [
        _status(url, items, records.get(url), now)
        for url, items in sorted(_external(tracked).items())
    ]
    return {
        "due": any(u["due"] for u in upstreams),
        "upstreams": upstreams,
        "in_repo": [a.name for a in tracked if a.upstream and a.upstream.in_repo],
        "skills": [a.name for a in tracked],
    }


def record(
    tracked: Sequence[Doc],
    records: Mapping[str, object],
    url: str,
    sha: str,
    now: datetime,
) -> dict[str, object]:
    """Return `records` with a completed check of every skill drawing on `url`,
    compared at commit `sha`."""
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
            url: {
                "checked_at": now.isoformat(),
                "upstream_sha": sha,
                "entries": [list(entry) for entry in _entries(url, items)],
            }
        },
    )


def path(root: str | os.PathLike[str]) -> Path:
    """The file that holds the records, in Git's common directory so every worktree of
    the clone shares it; Git neither tracks nor pushes it."""
    common = Path(repo.git(root, "rev-parse", "--git-common-dir").strip())
    return (
        common if common.is_absolute() else Path(root) / common
    ) / "upstream-check.json"


def load(root: str | os.PathLike[str]) -> dict[str, object]:
    """Return the stored records; an unreadable, malformed or older-format file holds
    none."""
    try:
        stored = json.loads(path(root).read_bytes().decode("utf-8"))
        records: object = (
            stored["upstreams"] if stored.get("version") == VERSION else {}
        )
        return {**records} if isinstance(records, dict) else {}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {}


def save(root: str | os.PathLike[str], records: Mapping[str, object]) -> None:
    repo.atomic_write(
        path(root),
        json.dumps({"version": VERSION, "upstreams": records}, indent=2) + "\n",
    )


def _external(tracked: Iterable[Doc]) -> dict[str, list[Doc]]:
    """Map each external repository URL to the skills drawing on it as an upstream,
    influences or cited files."""
    groups: dict[str, list[Doc]] = {}
    for item in tracked:
        repos = [i.repo for i in item.influences] + [c.repo for c in item.cited]
        if item.upstream and item.upstream.repo is not None:  # An external upstream.
            repos.append(item.upstream.repo)
        for url in sorted(set(repos)):
            groups.setdefault(url, []).append(item)
    return groups


def _entries(url: str, items: Iterable[Doc]) -> list[tuple[str, str, str, str | None]]:
    """Return the sorted (skill, kind, source, baseline or pin) entries that `items`
    draw on from `url`."""
    entries: list[tuple[str, str, str, str | None]] = []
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


def _recorded(
    entry: object, now: datetime
) -> tuple[str, datetime, str, dict[tuple[object, object, object], object]]:
    """Return (checked_at, its time, upstream SHA, {(skill, kind, source): baseline or
    pin}) from a stored record; raise ValueError, KeyError or TypeError when it is
    invalid."""
    if not isinstance(entry, dict):
        raise TypeError("invalid check record")
    fields: dict[str, object] = {**entry}
    checked_at, sha = fields["checked_at"], fields["upstream_sha"]
    if not isinstance(checked_at, str) or not isinstance(sha, str):
        raise TypeError("invalid check record")
    checked = datetime.fromisoformat(checked_at)
    if checked.tzinfo is None or checked > now or not SHA.fullmatch(sha):
        raise ValueError("invalid check record")
    entries = fields["entries"]
    if not isinstance(entries, Iterable):
        raise TypeError("invalid check record")
    recorded: dict[tuple[object, object, object], object] = {}
    listed: list[object] = [*entries]
    for item in listed:
        if not isinstance(item, Iterable):
            raise TypeError("invalid check record")
        values: list[object] = [*item]
        s, kind, source, ref = values
        recorded[s, kind, source] = ref
    return checked_at, checked, sha, recorded


def _status(
    url: str, items: Sequence[Doc], entry: object, now: datetime
) -> UpstreamStatus:
    skills = [a.name for a in items]
    due_entries: list[DueEntry] = []
    try:
        checked_at, checked, sha, recorded = _recorded(entry, now)
    except (ValueError, KeyError, TypeError):
        return {
            "url": url,
            "skills": skills,
            "due_entries": due_entries,
            "due": True,
            "checked_at": None,
            "upstream_sha": None,
            "reason": "no check recorded",
        }
    if now - checked >= FRESH_FOR:
        return {
            "url": url,
            "skills": skills,
            "due_entries": due_entries,
            "checked_at": checked_at,
            "upstream_sha": sha,
            "due": True,
            "reason": "last checked 30 or more days ago",
        }
    for skill, kind, source, ref in _entries(url, items):
        before = recorded.get((skill, kind, source))
        if before is None:
            due_entries.append(
                {
                    "skill": skill,
                    "kind": kind,
                    "source": source,
                    "reason": "not checked before",
                }
            )
        elif ref not in (before, sha):
            due_entries.append(
                {
                    "skill": skill,
                    "kind": kind,
                    "source": source,
                    "reason": "baseline or pin changed since the check",
                }
            )
    due = bool(due_entries)
    return {
        "url": url,
        "skills": skills,
        "due_entries": due_entries,
        "checked_at": checked_at,
        "upstream_sha": sha,
        "due": due,
        "reason": "entries changed since the last check" if due else None,
    }
