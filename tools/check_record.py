"""Decide when each external upstream's check is due, from Check records. Python 3.8+, standard library only.

A Check record notes when the skills adapted from or influenced by an external upstream were last
compared with it, at which upstream commit, and over which scope (skill names, kinds, sources and
baselines or pins). A check is due
30 days after its record, when the scope changes, or when the record is missing or malformed.
`status` and `record` are pure; `load` and `save` keep records in the clone's Git directory.
"""

from datetime import datetime, timedelta
import hashlib
import json
from pathlib import Path
import re

import repo


FRESH_FOR = timedelta(days=30)
SHA = re.compile(r"[0-9a-f]{40}")


def status(tracked, records, now):
    """Report whether each external upstream's check is due.

    `tracked` are the skills with an upstream or influences (catalog.Doc values); `records` maps
    upstream URL to its record. In-repo adaptations are listed but never due: the pre-commit check
    keeps them current.
    """
    upstreams = [_status(url, items, records.get(url), now) for url, items in sorted(_external(tracked).items())]
    return dict(due=any(u["due"] for u in upstreams), upstreams=upstreams,
                in_repo=[a.name for a in tracked if a.upstream and a.upstream.in_repo],
                skills=[a.name for a in tracked])


def record(tracked, records, url, sha, now):
    """Return `records` with a completed check of every skill adapted from or influenced by `url`."""
    if not SHA.fullmatch(sha):
        raise ValueError("record a full upstream commit SHA")
    items = _external(tracked).get(url)
    if not items:
        raise ValueError("no skills are adapted from or influenced by " + str(url))
    return dict(records, **{url: dict(checked_at=now.isoformat(), upstream_sha=sha, scope=_fingerprint(url, items))})


def path(root):
    """The file that holds the records, in Git's common directory so every worktree of the clone
    shares it; Git neither tracks nor pushes it."""
    common = Path(repo.git(root, "rev-parse", "--git-common-dir").strip())
    return (common if common.is_absolute() else Path(root) / common) / "upstream-check.json"


def load(root):
    """Return the stored records; an unreadable or malformed file holds none."""
    try:
        records = json.loads(path(root).read_bytes().decode("utf-8"))["upstreams"]
        return records if isinstance(records, dict) else {}
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def save(root, records):
    repo.atomic_write(path(root), json.dumps(dict(upstreams=records), indent=2) + "\n")


def _external(tracked):
    """Map each external repository URL to the skills it supplies as an upstream, influences or cited files."""
    groups = {}
    for item in tracked:
        repos = [i.repo for i in item.influences] + [c.repo for c in item.cited]
        if item.upstream and not item.upstream.in_repo:
            repos.append(item.upstream.repo)
        for url in sorted(set(repos)):
            groups.setdefault(url, []).append(item)
    return groups


def _fingerprint(url, items):
    scope = []
    for a in items:
        if a.upstream and a.upstream.repo == url:
            scope.append((a.name, "upstream", a.upstream.source, a.upstream.baseline))
        scope.extend((a.name, "influence", i.source, i.pin) for i in a.influences if i.repo == url)
        scope.extend((a.name, "cited", c.path, c.pin) for c in a.cited if c.repo == url)
    return hashlib.sha256(json.dumps(scope).encode()).hexdigest()


def _status(url, items, entry, now):
    skills = [a.name for a in items]
    try:
        checked = datetime.fromisoformat(entry["checked_at"])
        if checked.tzinfo is None or checked > now or not SHA.fullmatch(entry["upstream_sha"]):
            raise ValueError("invalid check record")
        due = now - checked >= FRESH_FOR or entry["scope"] != _fingerprint(url, items)
        return dict(url=url, due=due, checked_at=entry["checked_at"], upstream_sha=entry["upstream_sha"], skills=skills)
    except (ValueError, KeyError, TypeError):
        return dict(url=url, due=True, checked_at=None, upstream_sha=None, skills=skills)
