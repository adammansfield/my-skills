"""Report what an external upstream changed in the sources skills here draw on.
Python 3.9+, standard library only.

A source is an adapted skill's upstream folder, an influence's folder, or a cited file,
each compared from its baseline or pin to the check's target. Each changed source is
reported once, naming the skills that draw on it, with the commits that touched it and a
patch per changed file. The report is printed for review and never committed.
"""

from __future__ import annotations

import difflib
from typing import TYPE_CHECKING, NamedTuple, Protocol, TypedDict

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable

    from catalog import Doc
    from repo import Tree

MAX_PATCH_LINES = 300  # A longer patch is cut off and marked truncated;
MAX_PATCH_BYTES = 30000  # the full change stays in the Upstream cache.


class History(Protocol):
    """The commit history `compare` reads, such as upstream_cache.History."""

    def commits(self, base: str, target: str, path: str) -> list[tuple[str, str]]: ...

    def new_since_last_check(self, target: str) -> set[str] | None: ...


class _ChangeFields(TypedDict):
    path: str
    status: str
    patch: str | None
    truncated: bool


# "from" is a keyword, so this part needs the functional syntax.
_Renamed = TypedDict("_Renamed", {"from": str}, total=False)


class Change(_ChangeFields, _Renamed, total=False):
    """One changed file: renamed ones name their old path in "from", and binary ones
    have no patch."""

    binary: bool


class Commit(TypedDict):
    sha: str
    subject: str
    new: bool | None


class Source(TypedDict):
    kind: str
    path: str
    base: str
    skills: list[str]
    changed: bool
    files: list[Change]
    commits: list[Commit]


class Report(TypedDict):
    changed: bool
    sources: list[Source]
    messages: dict[str, str]


def sources(selected: Iterable[Doc], url: str) -> list[tuple[str, str, str, list[str]]]:
    """Return [(kind, path, from_sha, skill names)] for each source of `url` the
    selected docs draw on.

    `kind` is "upstream", "influence" or "cited"; the first two name a folder, the last
    a file. Skills drawing on one source at one commit share an entry.
    """
    grouped: dict[tuple[str, str, str], list[str]] = {}
    for item in selected:
        found: list[tuple[str, str, str]] = []
        upstream = item.upstream
        # An external upstream always has a baseline.
        if upstream and upstream.repo == url and upstream.baseline is not None:
            found.append(("upstream", upstream.source, upstream.baseline))
        found += [
            ("influence", i.source, i.pin) for i in item.influences if i.repo == url
        ]
        found += [("cited", c.path, c.pin) for c in item.cited if c.repo == url]
        for key in found:
            grouped.setdefault(key, []).append(item.name)
    return [(*key, names) for key, names in sorted(grouped.items())]


def compare(
    selected: Iterable[Doc],
    url: str,
    target: str,
    at: Callable[[str], Tree],
    history: History,
) -> Report:
    """Return the change report for the selected docs' sources from `url` at commit
    `target`.

    `at(commit)` returns the upstream tree at a commit (raising ValueError when
    unknown). `history.commits(base, target, path)` returns [(sha, message)] newest
    first, and `history.new_since_last_check(target)` returns the set of commits since
    the last recorded check, or None when that cannot be established.
    """
    current = at(target)
    new = history.new_since_last_check(target)
    report: list[Source] = []
    messages: dict[str, str] = {}
    for kind, path, base, skills in sources(selected, url):
        try:
            before = at(base)
        except ValueError as error:
            role = "baseline" if kind == "upstream" else "pin"
            raise ValueError(
                f"{role} {base} of {path} is not in the upstream: {error}"
            ) from error
        files = changed_files(before, current, path, folder=kind != "cited")
        entry: Source = {
            "kind": kind,
            "path": path,
            "base": base,
            "skills": skills,
            "changed": bool(files),
            "files": files,
            "commits": [],
        }
        if files:
            for sha, message in history.commits(base, target, path):
                messages[sha] = message
                entry["commits"].append(
                    {
                        "sha": sha,
                        "subject": message.split("\n", 1)[0],
                        "new": None if new is None else sha in new,
                    }
                )
        report.append(entry)
    return {
        "changed": any(s["changed"] for s in report),
        "sources": report,
        "messages": messages,
    }


class Binary(NamedTuple):
    """A file that is not UTF-8 text, compared by its bytes."""

    content: bytes


def _text(tree: Tree, path: str) -> str | Binary:
    try:
        return tree.read(path)
    except UnicodeDecodeError as error:
        return Binary(error.object)


def changed_files(
    before: Tree, after: Tree, path: str, *, folder: bool = True
) -> list[Change]:
    """Return [{path, status, patch, truncated}] for the files at `path` that differ
    between two trees.

    `status` is added, deleted, modified or renamed (with `from` naming the old path). A
    binary file has no patch. A folder covers every file below it; otherwise `path` is
    one file.
    """

    def listed(tree: Tree) -> set[str]:
        if folder:
            return {p for p in tree.paths() if p.startswith(path + "/")}
        return {path} & set(tree.paths())

    old, new = listed(before), listed(after)
    texts = {p: _text(before, p) for p in old}
    changes: list[Change] = []
    added = {p: _text(after, p) for p in sorted(new - old)}
    deleted = sorted(old - new)
    for p in deleted:
        moved = next((q for q, text in added.items() if text == texts[p]), None)
        if moved:
            changes.append(
                {
                    "path": moved,
                    "status": "renamed",
                    "from": p,
                    "patch": "",
                    "truncated": False,
                }
            )
            del added[moved]
        else:
            changes.append(_change(p, "deleted", texts[p], None))
    for p, text in added.items():
        changes.append(_change(p, "added", None, text))
    for p in sorted(old & new):
        text = _text(after, p)
        if text != texts[p]:
            changes.append(_change(p, "modified", texts[p], text))
    return sorted(changes, key=lambda change: change["path"])


def _change(
    path: str, status: str, before: str | Binary | None, after: str | Binary | None
) -> Change:
    if isinstance(before, Binary) or isinstance(after, Binary):
        return {
            "path": path,
            "status": status,
            "binary": True,
            "patch": None,
            "truncated": False,
        }
    lines = list(
        difflib.unified_diff(
            (before or "").replace("\r\n", "\n").splitlines(keepends=True),
            (after or "").replace("\r\n", "\n").splitlines(keepends=True),
            fromfile="a/" + path,
            tofile="b/" + path,
        )
    )
    lines = [
        line if line.endswith("\n") else line + "\n\\ No newline at end of file\n"
        for line in lines
    ]
    patch, truncated = "".join(lines[:MAX_PATCH_LINES]), len(lines) > MAX_PATCH_LINES
    if len(patch.encode("utf-8")) > MAX_PATCH_BYTES:
        patch, truncated = (
            patch.encode("utf-8")[:MAX_PATCH_BYTES].decode("utf-8", errors="ignore"),
            True,
        )
    return {"path": path, "status": status, "patch": patch, "truncated": truncated}
