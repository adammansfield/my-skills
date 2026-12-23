"""Parse and validate intent docs (docs/skills/*.md).
Python 3.9+, standard library only.

An intent doc has one `# Skill Name` title, a description, one `## Invocation`
section, and, for an adapted skill, one `## Upstream` section whose `### Sources`
names one upstream SKILL.md. An external upstream is a GitHub repository, and its
`### Diff` names one baseline commit in that repository. An in-repo upstream is a
skill in this repository, linked as `../../skills/NAME/SKILL.md`, and its `### Diff`
compares against the current files instead of a commit.

An optional `## Influences` section lists external skills the skill borrowed ideas
from, each linked as a GitHub SKILL.md pinned to a full commit SHA. Influences have no
Diff. Every external SKILL.md link in a doc's prose must be its upstream or a listed
influence. Any other GitHub file linked in prose at a full commit SHA is a cited file:
checks compare it from that pin, and syncs move the pin.
"""

# Annotations here stay evaluated, without `from __future__ import annotations`: tests
# load this module by path without registering it in sys.modules, and dataclasses then
# fail on string annotations. So Optional stays instead of `X | None`.
# ruff: noqa: FA100

import re
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Optional

GITHUB = r"https://github\.com/[A-Za-z0-9-]+/[A-Za-z0-9._-]+"
EXTERNAL = re.compile(r"(" + GITHUB + r")/blob/[^/\s)]+/([^\s)]+/SKILL\.md)")
PINNED = re.compile(r"(" + GITHUB + r")/blob/([^/\s)]+)/([^\s)]+/SKILL\.md)")
IN_REPO = re.compile(r"\]\(\.\./\.\./(skills/[^/\s)]+)/SKILL\.md\)")
CITED = re.compile(r"(" + GITHUB + r")/blob/([0-9a-f]{40})/([^\s)#]+)")


@dataclass(frozen=True)
class Section:
    level: int
    title: str
    start: int
    body_start: int
    end: int


@dataclass(frozen=True)
class Upstream:
    """An adapted skill's source.

    `repo` and `baseline` are None for an in-repo upstream.
    """

    repo: Optional[str]
    source: str
    baseline: Optional[str]
    diff: Section

    @property
    def in_repo(self) -> bool:
        """Whether the upstream is another skill in this repository rather than an
        external repository."""
        return self.repo is None

    @property
    def skill(self) -> str:
        """The upstream skill's name: the last part of its source path."""
        return PurePosixPath(self.source).name


@dataclass(frozen=True)
class Influence:
    """An external skill the skill borrowed ideas from, pinned to the last reviewed
    commit."""

    repo: str
    source: str
    pin: str


@dataclass(frozen=True)
class Cited:
    """An upstream file other than a SKILL.md that the doc links at the commit last
    reviewed."""

    repo: str
    path: str
    pin: str


@dataclass(frozen=True)
class IntentDoc:
    text: str
    sections: tuple[Section, ...]
    upstream: Optional[Upstream]
    influences: tuple[Influence, ...] = ()
    cited: tuple[Cited, ...] = ()

    def body(self, title: str, level: int = 2) -> str:
        section = _one(self.sections, level, title)
        return self.text[section.body_start : section.end]


def parse(text: str) -> IntentDoc:
    """Return an IntentDoc, or raise ValueError naming the first contract violation."""
    sections = _sections(text)
    titles = [s for s in sections if s.level == 1]
    if len(titles) != 1 or text[: titles[0].start].strip():
        raise ValueError("start with exactly one # Skill Name heading")
    following = sections[1].start if len(sections) > 1 else len(text)
    if not text[titles[0].body_start : following].strip():
        raise ValueError("include a description between the title and first section")
    _one(sections, 2, "Invocation")
    upstream = None
    if any((s.level, s.title) == (2, "Upstream") for s in sections):
        upstream = _upstream(text, sections, _one(sections, 2, "Upstream"))
    influences: tuple[Influence, ...] = ()
    if any((s.level, s.title) == (2, "Influences") for s in sections):
        influences = _influences(text, _one(sections, 2, "Influences"), upstream)
    declared = {(i.repo, i.source) for i in influences}
    if upstream and upstream.repo is not None:  # An external upstream.
        declared.add((upstream.repo, upstream.source))
    for repo, path in EXTERNAL.findall(_prose(text)):
        if (repo, str(PurePosixPath(path).parent)) not in declared:
            raise ValueError(
                "declare each linked external skill as the upstream or an influence: "
                f"{path} in {repo}"
            )
    return IntentDoc(text, sections, upstream, influences, _cited(text))


def declares_sources(text: str) -> bool:
    """Return whether the text has a `## Upstream` or `## Influences` heading outside
    fenced blocks, without validating it."""
    return any(
        s.level == 2 and s.title in ("Upstream", "Influences") for s in _sections(text)
    )


def with_diff(
    doc: IntentDoc, target: Optional[str], patches: Iterable[tuple[str, str]]
) -> str:
    """Return the doc's text with its Diff section rebuilt.

    `target` is the upstream commit for an external upstream and None for an in-repo
    upstream. `patches` is a sequence of (filename, unified diff) pairs.
    """
    upstream = doc.upstream
    if upstream is None:
        raise ValueError("only a doc with an upstream has a Diff section")
    if not upstream.in_repo:
        if target is None:
            raise ValueError("an external upstream needs a target commit")
        compared = (
            f"Compared with [upstream commit `{target[:12]}`]"
            f"({upstream.repo}/commit/{target})."
        )
        refreshed = "is refreshed during syncing"
    else:
        compared = (
            f"Compared with the working-tree [`{upstream.skill}`]"
            f"(../../skills/{upstream.skill}/SKILL.md) files."
        )
        refreshed = "is kept current by the pre-commit check"
    content = (
        f"### Diff\n\n{compared} Minus lines are upstream; plus lines are local. "
        "The sections above define "
        "intended behavior; this snapshot records the implementation and "
        f"{refreshed}.\n"
    )
    for filename, delta in patches:
        fence = "`" * max(
            4, max((len(run) + 1 for run in re.findall(r"`+", delta)), default=4)
        )
        content += f"\n#### {filename}\n\n{fence}diff\n{delta}{fence}\n"
    diff = upstream.diff
    if diff.end < len(doc.text):
        content += "\n"
    newline = "\r\n" if "\r\n" in doc.text else "\n"
    return (
        doc.text[: diff.start] + content.replace("\n", newline) + doc.text[diff.end :]
    )


def with_pins(doc: IntentDoc, repo: str, target: str) -> str:
    """Return the doc's text with each influence and cited file from `repo` pinned to
    the commit `target`, wherever its prose links them at a commit."""
    pinned = {i.source + "/SKILL.md" for i in doc.influences if i.repo == repo}
    pinned |= {c.path for c in doc.cited if c.repo == repo}
    pattern = re.compile("(" + re.escape(repo) + r"/blob/)[0-9a-f]{40}/([^\s)#]+)")
    text = doc.text
    for line, offset in _prose_lines(doc.text):
        for match in pattern.finditer(line):
            if (
                match.group(2) in pinned
            ):  # Same-length SHAs keep every later offset valid.
                start = offset + match.end(1)
                text = text[:start] + target + text[start + len(target) :]
    return text


def _cited(text: str) -> tuple[Cited, ...]:
    cited: dict[tuple[str, str], str] = {}
    for repo, pin, path in CITED.findall(_prose(text)):
        if PurePosixPath(path).name == "SKILL.md":
            continue  # Skills are the upstream or influences.
        if path.startswith("/") or ".." in PurePosixPath(path).parts:
            raise ValueError("invalid cited file path: " + path)
        if cited.setdefault((repo, path), pin) != pin:
            raise ValueError(f"cite each upstream file at one pin: {path} in {repo}")
    return tuple(Cited(repo, path, pin) for (repo, path), pin in sorted(cited.items()))


def _influences(
    text: str, section: Section, upstream: Optional[Upstream]
) -> tuple[Influence, ...]:
    body = _prose(text[section.body_start : section.end])
    if IN_REPO.search(body):
        raise ValueError(
            "list only external skills as influences; link in-repo skills in prose"
        )
    influences: list[Influence] = []
    for repo, ref, path in PINNED.findall(body):
        if not re.fullmatch(r"[0-9a-f]{40}", ref):
            raise ValueError(f"pin each influence to a full commit SHA: {repo}/{path}")
        source = PurePosixPath(path).parent
        if source.is_absolute() or ".." in source.parts:
            raise ValueError("invalid influence source path: " + path)
        influence = Influence(repo, str(source), ref)
        if any((i.repo, i.source) == (repo, influence.source) for i in influences):
            raise ValueError(f"duplicate influence: {repo}/{path}")
        if upstream and (upstream.repo, upstream.source) == (repo, influence.source):
            raise ValueError(f"an influence is already the upstream: {repo}/{path}")
        influences.append(influence)
    if not influences:
        raise ValueError("list at least one influence under ## Influences")
    return tuple(influences)


def _upstream(text: str, sections: Sequence[Section], upstream: Section) -> Upstream:
    children = [s for s in sections if upstream.start < s.start < upstream.end]
    if not children or children[0].level != 3:
        raise ValueError("organize ## Upstream with ### subsections")
    sources = _one(children, 3, "Sources")
    diff = _one(children, 3, "Diff")
    body = text[sources.body_start : sources.end]
    external, local = EXTERNAL.findall(body), IN_REPO.findall(body)
    if len(external) + len(local) != 1:
        raise ValueError("Sources must contain one unambiguous upstream SKILL.md link")
    if local:
        return Upstream(None, local[0], None, diff)
    repo, path = external[0]
    source = PurePosixPath(path).parent
    if source.is_absolute() or ".." in source.parts:
        raise ValueError("invalid upstream source path")
    attribution = _prose(text[diff.body_start : diff.end])
    baselines = set(
        re.findall(re.escape(repo) + r"/commit/([0-9a-f]{40})(?![0-9a-f])", attribution)
    )
    if len(baselines) != 1:
        raise ValueError("Diff must identify one full upstream baseline SHA")
    return Upstream(repo, str(source), baselines.pop(), diff)


def _one(sections: Iterable[Section], level: int, title: str) -> Section:
    matches = [s for s in sections if (s.level, s.title) == (level, title)]
    if len(matches) != 1:
        message = "expected exactly one {} {} section".format("#" * level, title)
        raise ValueError(message)
    return matches[0]


def _sections(text: str) -> tuple[Section, ...]:
    headings: list[tuple[int, str, int, int]] = []
    for line, offset in _prose_lines(text):
        match = re.match(r"^ {0,3}(#{1,6}) +(.+?)\s*#*\s*$", line)
        if match:
            headings.append((len(match[1]), match[2], offset, offset + len(line)))
    return tuple(
        Section(
            level,
            title,
            start,
            body_start,
            next((h[2] for h in headings if h[2] > start and h[0] <= level), len(text)),
        )
        for level, title, start, body_start in headings
    )


def _prose(text: str) -> str:
    return "".join(line for line, _ in _prose_lines(text))


def _prose_lines(text: str) -> Iterator[tuple[str, int]]:
    """Yield lines outside fenced blocks, retaining original offsets."""
    fence, offset = None, 0
    for line in text.splitlines(keepends=True):
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line.rstrip("\r\n"))
        if fence:
            if (
                marker
                and marker[1][0] == fence[0]
                and len(marker[1]) >= len(fence)
                and not marker[2].strip()
            ):
                fence = None
        elif marker:
            fence = marker[1]
        else:
            yield line, offset
        offset += len(line)
