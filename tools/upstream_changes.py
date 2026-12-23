"""Report what an external upstream changed in the sources skills here draw on. Python 3.9+, standard library only.

A source is an adapted skill's upstream folder, an influence's folder, or a cited file, each
compared from its baseline or pin to the check's target. Each changed source is reported once,
naming the skills that draw on it, with the commits that touched it and a patch per changed file.
The report is printed for review and never committed.
"""

import difflib
from typing import NamedTuple


MAX_PATCH_LINES = 300  # A longer patch is cut off and marked truncated;
MAX_PATCH_BYTES = 30000  # the full change stays in the Upstream cache.


def sources(selected, url):
    """Return [(kind, path, from_sha, skill names)] for each source of `url` the selected docs draw on.

    `kind` is "upstream", "influence" or "cited"; the first two name a folder, the last a file.
    Skills drawing on one source at one commit share an entry.
    """
    grouped = {}
    for item in selected:
        found = []
        if item.upstream and item.upstream.repo == url:
            found.append(("upstream", item.upstream.source, item.upstream.baseline))
        found += [
            ("influence", i.source, i.pin) for i in item.influences if i.repo == url
        ]
        found += [("cited", c.path, c.pin) for c in item.cited if c.repo == url]
        for key in found:
            grouped.setdefault(key, []).append(item.name)
    return [key + (names,) for key, names in sorted(grouped.items())]


def compare(selected, url, target, at, history):
    """Return the change report for the selected docs' sources from `url` at commit `target`.

    `at(commit)` returns the upstream tree at a commit (raising ValueError when unknown).
    `history.commits(base, target, path)` returns [(sha, message)] newest first, and
    `history.new_since_last_check(target)` returns the set of commits since the last recorded
    check, or None when that cannot be established.
    """
    current = at(target)
    new = history.new_since_last_check(target)
    report, messages = [], {}
    for kind, path, base, skills in sources(selected, url):
        try:
            before = at(base)
        except ValueError as error:
            raise ValueError(
                "{} {} of {} is not in the upstream: {}".format(
                    "baseline" if kind == "upstream" else "pin", base, path, error
                )
            ) from error
        files = changed_files(before, current, path, folder=kind != "cited")
        entry = dict(
            kind=kind,
            path=path,
            base=base,
            skills=skills,
            changed=bool(files),
            files=files,
            commits=[],
        )
        if files:
            for sha, message in history.commits(base, target, path):
                messages[sha] = message
                entry["commits"].append(
                    dict(
                        sha=sha,
                        subject=message.split("\n", 1)[0],
                        new=None if new is None else sha in new,
                    )
                )
        report.append(entry)
    return dict(
        changed=any(s["changed"] for s in report), sources=report, messages=messages
    )


class Binary(NamedTuple):
    """A file that is not UTF-8 text, compared by its bytes."""

    content: bytes


def _text(tree, path):
    try:
        return tree.read(path)
    except UnicodeDecodeError as error:
        return Binary(error.object)


def changed_files(before, after, path, folder=True):
    """Return [{path, status, patch, truncated}] for the files at `path` that differ between two trees.

    `status` is added, deleted, modified or renamed (with `from` naming the old path). A binary
    file has no patch. A folder covers every file below it; otherwise `path` is one file.
    """

    def listed(tree):
        if folder:
            return {p for p in tree.paths() if p.startswith(path + "/")}
        return {path} & set(tree.paths())

    old, new = listed(before), listed(after)
    texts = {p: _text(before, p) for p in old}
    changes = []
    added = {p: _text(after, p) for p in sorted(new - old)}
    deleted = sorted(old - new)
    for p in deleted:
        moved = next((q for q, text in added.items() if text == texts[p]), None)
        if moved:
            changes.append(
                dict(
                    path=moved,
                    status="renamed",
                    **{"from": p},
                    patch="",
                    truncated=False,
                )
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


def _change(path, status, before, after):
    if isinstance(before, Binary) or isinstance(after, Binary):
        return dict(path=path, status=status, binary=True, patch=None, truncated=False)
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
    return dict(path=path, status=status, patch=patch, truncated=truncated)
