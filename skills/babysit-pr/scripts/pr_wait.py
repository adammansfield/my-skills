#!/usr/bin/env python3
# pyright: strict
"""pr_wait: watch one GitHub pull request and print one line per real event.

  pr_wait.py <pr> [--repo owner/name] [--until green|ready|any-change]
             [--interval 20] [--bot NAME ...] [--no-ci] [--once]

<pr> is a PR number or PR URL. Without --repo, the repo comes from the URL or
from the current checkout. Stdout carries only events, one line each, so a
monitor wakes the agent once per real event. Progress and errors that do not
end the run go to stderr.

--until
  green       required checks passed on the current head (every CI check when
              the base branch requires none; with no CI check at all, only
              with --no-ci)
  ready       green, every expected review bot finished on the current head, no
              review thread is unresolved, no review requests changes, the PR
              is not a draft, the branch is not behind its base, GitHub allows
              the merge, and every required approval is present (default)
  any-change  stop after the first poll that prints an event

--bot NAME names a review bot the repository runs, by part of its login; repeat
it for each. Greptile and Macroscope are expected once they post on the PR; a
named bot is expected from the start. A name that contains a known bot's name,
or is part of one, means that bot (coderabbitai names CodeRabbit). A review or
comment counts as a bot's only when GitHub marks its author as a bot, and a
named bot that is not a known one is never matched by check names. Naming
CodeRabbit makes it gate instead of being advisory.

--no-ci says the repository runs no CI on this change, so a head with no CI
check is green. Without it, a head that shows no CI check for a minute stops
the watch with exit 1, because checks register some seconds after a push and
silence alone cannot tell "no CI" from "not yet".

--once polls twice, --interval apart, and exits, for a harness that wakes the
agent on PR activity itself. Two polls are the least that show a set of checks
has settled; an otherwise-ready head that GitHub reports BLOCKED is polled until
the BLOCKED grace runs out, since no later wake would judge it. It prints the
events since the previous run, however long ago (the first run records a
baseline and prints none), then exits 0 or 1 as below, or 3 with a last line
saying what the PR is still waiting for.

When only a required approval is missing, `ready` prints one
"waiting for approval" line per head and keeps watching for the review.

Exit codes
  0  the --until condition is met, or the PR merged
  1  the condition cannot be met without action: a required check failed, the
     branch conflicts with its base, the PR closed, or `ready` is blocked by
     unresolved threads, requested changes, a draft, a BEHIND branch or a
     branch rule (BLOCKED for three polls in a row that are otherwise ready),
     no CI check registered for a minute without --no-ci, or GitHub stayed
     unreachable
  2  bad arguments, unknown PR, gh missing, Python older than 3.9, or another
     pr_wait already watches this PR
  3  with --once, the condition is not met yet and nothing ends the watch, or
     GitHub could not be reached; the event lines printed before the last line,
     and a last line asking to rerun with --no-ci or to run again, may still
     need action

Events
  - a required check failed (name and link)
  - all checks finished on the head (one summary line)
  - a new comment, review, thread, or thread reply from someone other than the
    PR author or the gh user
  - an expected review bot or CodeRabbit finished on the head, or a gating bot's
    summary changed after that
  - the base branch moved and the new commits touch files in this PR
  - merge state became BEHIND or DIRTY
  - the PR merged or closed

Unless named with --bot, CodeRabbit is advisory: pr_wait reports it but never
waits for it. Comment
edits are never events, and top-level comments from CI and deploy bots
(github-actions, Vercel) are skipped, because checks already carry that news.

State lives in the user's local state directory (%LOCALAPPDATA%\\pr_wait on
Windows, $XDG_STATE_HOME/pr_wait or ~/.local/state/pr_wait elsewhere), apart
from upstream pr-wait's, whose state format differs. A lock
makes a second watcher for the same PR exit at once. A state file lets a
restarted watcher report what arrived while no watcher ran. The first run for a
PR records what already exists and reports only what comes after; so does a run
whose state is over six hours old, except with --once.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, NoReturn, TextIO, cast

if TYPE_CHECKING:
    from collections.abc import Sequence

if sys.platform == "win32":
    import msvcrt
else:
    import fcntl

# The checks target 3.9, but a launcher can pick an older interpreter, which
# would fail on the generic aliases below with a traceback a monitor never shows.
if sys.version_info < (3, 9):  # noqa: UP036
    print("pr_wait: needs Python 3.9 or newer", flush=True)
    sys.exit(2)

GATING_BOTS = ("greptile", "macroscope")
ADVISORY_BOTS = ("coderabbit",)
# CI and deploy bots report through checks. Their PR comments are status reports.
STATUS_BOTS = ("github-actions", "vercel", "netlify", "railway", "cloudflare")
# A state file older than this describes an old session. Start a fresh baseline
# instead of replaying hours of comments as new events.
STALE_STATE_SECONDS = 6 * 3600
MAX_FAILED_POLLS = 10
# Checks register a few seconds after a push, so a head with no CI check may
# just be early. After this long with none, stop and let the agent decide
# whether the repository runs CI on the change; --no-ci says it does not.
NO_CHECKS_SECONDS = 60
# GitHub can report BLOCKED for a poll or two while a late check or a fresh
# approval registers. Only this many BLOCKED polls in a row on one head count.
BLOCKED_POLLS = 3
GH_TIMEOUT_SECONDS = 120
TRANSIENT = re.compile(
    r"HTTP (5\d\d|429)|rate limit|timed? ?out|connection (reset|refused)|EOF|"
    r"temporar|could not resolve host|TLS handshake|Something went wrong",
    re.IGNORECASE,
)
FAILED = ("fail", "cancel")
# gh pr checks buckets, worst first. Duplicate names (push and pull_request runs
# of one job) collapse to the worst bucket.
RANK = {"fail": 4, "cancel": 3, "pending": 2, "pass": 1, "skipping": 0}
SNIPPET_LIMIT = 100
BASE_FILES_SHOWN = 5
REVIEW_WORDS = {
    "APPROVED": "approved",
    "CHANGES_REQUESTED": "changes requested",
    "REVIEW_REQUIRED": "approval required",
}

QUERY = """
query($owner: String!, $name: String!, $number: Int!) {
  viewer { login }
  repository(owner: $owner, name: $name) {
    pullRequest(number: $number) {
      url state headRefOid baseRefName mergeStateStatus reviewDecision isDraft
      author { login }
      baseRef { target { oid } }
      comments(last: 100) { nodes { id url body author { login __typename } } }
      reviews(last: 100) {
        nodes { id url state body commit { oid } author { login __typename } }
      }
      reviewThreads(last: 100) {
        nodes {
          isResolved path line
          comments(first: 100) { nodes { id url body author { login __typename } } }
        }
      }
    }
  }
}
"""

JsonObject = dict[str, object]


class GhError(Exception):
    def __init__(self, message: str, *, transient: bool) -> None:
        super().__init__(message)
        self.transient = transient


# Parsed JSON is untyped. These narrow it, treating a missing or mistyped value
# as empty, since GitHub omits fields it cannot resolve.
def as_object(value: object) -> JsonObject:
    # JSON object keys are always strings, so the cast after isinstance is exact.
    return cast("JsonObject", value) if isinstance(value, dict) else {}


def as_list(value: object) -> list[object]:
    # Any list's items are objects, so the cast after isinstance is exact.
    return cast("list[object]", value) if isinstance(value, list) else []


def as_objects(value: object) -> list[JsonObject]:
    return [as_object(item) for item in as_list(value)]


def as_text(value: object) -> str:
    return value if isinstance(value, str) else ""


def nodes(parent: JsonObject, key: str) -> list[JsonObject]:
    return as_objects(as_object(parent.get(key)).get("nodes"))


def log(message: str) -> None:
    print(f"pr_wait: {message}", file=sys.stderr, flush=True)


def fail(message: str, code: int = 2) -> NoReturn:
    # Fatal messages go to stdout so a monitor shows the agent why it stopped.
    print(f"pr_wait: {message}", flush=True)
    sys.exit(code)


def state_dir() -> Path:
    if sys.platform == "win32":
        local = os.environ.get("LOCALAPPDATA")
        return (Path(local) if local else Path.home() / "AppData" / "Local") / "pr_wait"
    xdg = os.environ.get("XDG_STATE_HOME")
    return (Path(xdg) if xdg else Path.home() / ".local" / "state") / "pr_wait"


def state_file(repo: str, pr: int, extension: str) -> Path:
    return state_dir() / f"{repo.replace('/', '__')}__{pr}.{extension}"


class Gh:
    """Runs gh, retrying transient failures (HTTP 5xx or 429, network) with backoff."""

    def __init__(self) -> None:
        path = shutil.which("gh")
        if path is None:
            fail(
                "gh is not installed or not on PATH; install GitHub CLI from https://cli.github.com"
            )
        self.path = path

    def run(
        self, args: list[str], allow: tuple[int, ...] = (0,)
    ) -> subprocess.CompletedProcess[str]:
        delay = 2
        attempts = 5
        for attempt in range(attempts):
            try:
                proc = subprocess.run(
                    [self.path, *args],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    timeout=GH_TIMEOUT_SECONDS,
                    check=False,
                )
            except subprocess.TimeoutExpired:
                message, transient = f"gh timed out after {GH_TIMEOUT_SECONDS}s", True
            else:
                transient = proc.returncode != 0 and bool(TRANSIENT.search(proc.stderr))
                if not transient and proc.returncode in allow:
                    return proc
                lines = proc.stderr.strip().splitlines()
                message = lines[-1] if lines else f"gh exited {proc.returncode}"
            if not transient or attempt == attempts - 1:
                raise GhError(message, transient=transient)
            log(f"gh {' '.join(args[:2])}: {message}; retry in {delay}s")
            time.sleep(delay)
            delay *= 2
        raise AssertionError("unreachable")

    def lines(self, args: list[str]) -> list[str]:
        return [line for line in self.run(args).stdout.splitlines() if line]


def bot_name(
    text: str, bots: Sequence[str] = GATING_BOTS + ADVISORY_BOTS
) -> str | None:
    """Which review bot a login or check name belongs to, if any."""
    lowered = text.lower()
    return next((bot for bot in bots if bot in lowered), None)


def known_bot(name: str) -> str:
    """A bot named with --bot, as the known bot it names (coderabbitai and
    rabbit both name coderabbit), so its notes are matched under that name."""
    lowered = name.strip().lower()
    known = GATING_BOTS + ADVISORY_BOTS
    return next((bot for bot in known if bot in lowered or lowered in bot), lowered)


def plain(body: str) -> str:
    body = re.sub(r"<!--.*?-->", " ", body, flags=re.DOTALL)
    return html.unescape(re.sub(r"<[^>]+>", " ", body))


def snippet(body: str, limit: int = SNIPPET_LIMIT) -> str:
    text = re.sub(r"\s+", " ", plain(body)).strip()
    return text if len(text) <= limit else text[: limit - 3] + "..."


def verdict(body: str) -> str:
    """The verdict line of a bot summary (Macroscope, Greptile), if it has one."""
    for line in plain(body).splitlines():
        if re.search(r"verdict|confidence score", line, re.IGNORECASE):
            return snippet(line.replace("*", ""), 80)
    return ""


def digest(body: str) -> str:
    return hashlib.sha256(re.sub(r"\s+", " ", plain(body)).encode()).hexdigest()[:12]


def split_target(raw: str | None, repo: str | None) -> tuple[str | None, int]:
    """The repo (if known) and PR number named by a PR number or URL."""
    if raw is None or not raw.strip():
        msg = (
            "missing PR number. Did a variable expand to nothing? "
            "Usage: pr_wait.py <pr> [--repo owner/name]"
        )
        raise ValueError(msg)
    url = re.fullmatch(
        r"https?://github\.com/([^/\s]+/[^/\s]+)/pull/(\d+)(?:[/?#]\S*)?", raw.strip()
    )
    number = re.fullmatch(r"#?(\d+)", raw.strip())
    if url:
        repo = repo or url.group(1)
        pr = int(url.group(2))
    elif number:
        pr = int(number.group(1))
    else:
        raise ValueError(f"'{raw}' is not a PR number or PR URL")
    if pr <= 0:
        raise ValueError(f"'{raw}' is not a valid PR number")
    if repo is not None and not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
        raise ValueError(f"'{repo}' is not owner/name")
    return repo, pr


def resolve_target(gh: Gh, raw: str | None, repo: str | None) -> tuple[str, int]:
    try:
        named, pr = split_target(raw, repo)
    except ValueError as error:
        fail(str(error))
    if named is None:
        try:
            named = gh.run(
                ["repo", "view", "--json", "nameWithOwner", "--jq", ".nameWithOwner"]
            ).stdout.strip()
        except GhError as error:
            fail(f"no --repo given and no GitHub repo here ({error})")
    try:
        gh.run(["pr", "view", str(pr), "-R", named, "--json", "number"])
    except GhError as error:
        if not error.transient:  # a transient failure is retried by the poll loop
            fail(f"cannot read {named}#{pr}: {error}")
    return named, pr


def try_lock(path: Path) -> TextIO | None:
    """Lock path for the life of the returned handle; None if another holds it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = path.open("a+", encoding="utf-8")
    try:
        if sys.platform == "win32":
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        handle.close()
        return None
    return handle


def lock(repo: str, pr: int) -> TextIO:
    """Hold a per-PR lock for the life of the process. The OS drops it on exit."""
    pid_path = state_file(repo, pr, "pid")
    handle = try_lock(state_file(repo, pr, "lock"))
    if handle is None:
        try:
            pid = pid_path.read_text(encoding="utf-8").strip() or "unknown"
        except OSError:
            pid = "unknown"
        fail(
            f"pid {pid} already watches {repo}#{pr}, so this watcher exits to avoid "
            "duplicate events. If no events reach you from it, "
            f"stop process {pid} and start again."
        )
    pid_path.write_text(str(os.getpid()), encoding="utf-8")
    return handle


@dataclass(frozen=True)
class Note:
    """A comment, review or review-thread comment."""

    node_id: str
    url: str
    body: str
    login: str
    is_bot: bool
    state: str = ""
    commit: str = ""


@dataclass(frozen=True)
class Thread:
    resolved: bool
    where: str
    comments: list[Note]


@dataclass(frozen=True)
class Check:
    name: str
    bucket: str
    link: str
    description: str


@dataclass(frozen=True)
class PullRequest:
    url: str
    state: str
    head: str
    base: str
    base_oid: str
    merge_state: str
    review_decision: str
    is_draft: bool
    mine: frozenset[str]
    comments: list[Note]
    reviews: list[Note]
    threads: list[Thread]


def parse_note(node: JsonObject) -> Note:
    author = as_object(node.get("author"))
    return Note(
        node_id=as_text(node.get("id")),
        url=as_text(node.get("url")),
        body=as_text(node.get("body")),
        login=as_text(author.get("login")) or "ghost",
        is_bot=author.get("__typename") == "Bot",
        state=as_text(node.get("state")),
        commit=as_text(as_object(node.get("commit")).get("oid")),
    )


def parse_thread(node: JsonObject) -> Thread:
    path, line = as_text(node.get("path")), node.get("line")
    where = f"{path}:{line}" if isinstance(line, int) else path
    return Thread(
        node.get("isResolved") is True,
        where,
        [parse_note(c) for c in nodes(node, "comments")],
    )


def parse_pull_request(payload: object) -> PullRequest:
    data = as_object(as_object(payload).get("data"))
    pr = as_object(as_object(data.get("repository")).get("pullRequest"))
    if not pr:
        raise GhError("GitHub returned no pull request", transient=False)
    viewer = as_text(as_object(data.get("viewer")).get("login"))
    author = as_text(as_object(pr.get("author")).get("login")) or "ghost"
    return PullRequest(
        url=as_text(pr.get("url")),
        state=as_text(pr.get("state")),
        head=as_text(pr.get("headRefOid")),
        base=as_text(pr.get("baseRefName")),
        base_oid=as_text(
            as_object(as_object(pr.get("baseRef")).get("target")).get("oid")
        ),
        merge_state=as_text(pr.get("mergeStateStatus")),
        review_decision=as_text(pr.get("reviewDecision")),
        is_draft=pr.get("isDraft") is True,
        mine=frozenset({author, viewer}),
        comments=[parse_note(c) for c in nodes(pr, "comments")],
        reviews=[parse_note(r) for r in nodes(pr, "reviews")],
        threads=[parse_thread(t) for t in nodes(pr, "reviewThreads")],
    )


def parse_checks(stdout: str) -> dict[str, Check]:
    checks: dict[str, Check] = {}
    for row in as_objects(json.loads(stdout)):
        check = Check(
            as_text(row.get("name")),
            as_text(row.get("bucket")),
            as_text(row.get("link")),
            as_text(row.get("description")),
        )
        current = checks.get(check.name)
        if current is None or RANK.get(check.bucket, 2) > RANK.get(current.bucket, 2):
            checks[check.name] = check
    return checks


@dataclass(frozen=True)
class Gate:
    """What the poll learned about readiness on the current head."""

    green: bool
    fail_lines: list[str]
    bots_pending: list[str]
    unresolved: list[str]
    summary: str
    # Consecutive polls of this head, this one included, that were otherwise
    # ready while GitHub reported BLOCKED.
    blocked_polls: int = 0
    required_known: bool = True  # whether any required check could be read


@dataclass(frozen=True)
class Outcome:
    """Stop with code after printing lines, or with code None report and keep going."""

    code: int | None
    lines: list[str] = field(default_factory=list[str])
    key: str = ""


# Otherwise ready, but BLOCKED for fewer than BLOCKED_POLLS polls: keep waiting.
BLOCKED_GRACE = Outcome(None, key="blocked-grace")


def no_checks_line(head: str, seconds: int) -> str:
    return (
        f"no CI checks registered on {head[:7]} after {seconds}s;"
        " if the repository runs no CI on this change, rerun with --no-ci"
    )


def dirty_line(base: str) -> str:
    return f"merge state is DIRTY: the branch conflicts with {base}, rebase it"


def behind_line(base: str) -> str:
    return f"merge state is BEHIND: update the branch from {base} before merging"


def decide(until: str, pr: PullRequest, gate: Gate) -> Outcome | None:
    """Whether this poll ends the watch, or reports waiting for approval."""
    if until == "any-change":
        return None
    if pr.merge_state == "DIRTY":
        return Outcome(1, [dirty_line(pr.base)])
    if gate.fail_lines:
        return Outcome(1, gate.fail_lines)
    if gate.green and until == "green":
        return Outcome(0, [f"green on {pr.head[:7]}: {gate.summary}"])
    if gate.green and not gate.bots_pending:
        return ready_outcome(pr, gate)
    return None


def change_requesters(pr: PullRequest) -> list[str]:
    """Reviewers whose latest decisive review requests changes, bots marked."""
    latest: dict[str, Note] = {}
    for review in pr.reviews:
        if review.state in ("APPROVED", "CHANGES_REQUESTED", "DISMISSED"):
            latest[review.login] = review
    return sorted(
        f"{r.login} (bot)" if r.is_bot else r.login
        for r in latest.values()
        if r.state == "CHANGES_REQUESTED"
    )


def ready_outcome(pr: PullRequest, gate: Gate) -> Outcome | None:
    """Ready, blocked or waiting for approval; None while GitHub is still deciding,
    and BLOCKED_GRACE while a BLOCKED state may still clear."""
    short = pr.head[:7]
    requesters = ", ".join(change_requesters(pr)) or "a reviewer"
    blockers = [
        (
            bool(gate.unresolved),
            f"blocked by {len(gate.unresolved)} unresolved threads on {short}: "
            + " ".join(gate.unresolved),
        ),
        (
            pr.review_decision == "CHANGES_REQUESTED",
            f"blocked on {short}: changes requested by {requesters}",
        ),
        (
            pr.is_draft,
            f"blocked on {short}: the PR is a draft; mark it ready for review",
        ),
        (pr.merge_state == "BEHIND", behind_line(pr.base)),
    ]
    for blocked, line in blockers:
        if blocked:
            return Outcome(1, [line])
    if pr.merge_state == "UNKNOWN":  # GitHub computes it shortly after a push
        return None
    if pr.review_decision == "REVIEW_REQUIRED":
        line = f"waiting for approval on {short}: {gate.summary}"
        return Outcome(None, [line], key=f"approval:{pr.head}")
    if pr.merge_state == "BLOCKED" and gate.blocked_polls < BLOCKED_POLLS:
        return BLOCKED_GRACE
    if pr.merge_state == "BLOCKED":
        rule = "a branch rule blocks merging; check the repository's merge requirements"
        if not gate.required_known:
            rule += " (no required checks were readable, so one may still be pending)"
        return Outcome(1, [f"blocked on {short}: {rule}"])
    return Outcome(0, [f"ready on {short}: {gate.summary}"])


class CheckState:
    """The checks on the head, judged against the required set.

    With no required checks configured, every CI check gates except the known
    review bots' own checks; a bot named with --bot owns no checks, so a CI job
    whose name contains it still gates. A required check that has not started
    yet is pending. With no CI check at all, the gate is done only when the
    caller said the repository runs no CI on the change (`settled`).
    """

    def __init__(
        self, checks: dict[str, Check], required: set[str], *, settled: bool = False
    ) -> None:
        self.checks = checks
        self.required = required
        self.settled = settled
        self.gate = required or {name for name in checks if not bot_name(name)}
        self.watched = {
            name: c for name, c in checks.items() if bot_name(name) not in ADVISORY_BOTS
        }

    def no_ci(self) -> bool:
        return not self.gate

    def bucket(self, name: str) -> str:
        check = self.checks.get(name)
        return check.bucket if check else "pending"

    def fail_lines(self) -> list[str]:
        label = "required check" if self.required else "check"
        return [
            f"{label} failed: {name} {self.checks[name].link}"
            for name in sorted(self.gate)
            if self.bucket(name) in FAILED
        ]

    def gate_done(self) -> bool:
        if not self.gate:
            return self.settled
        return all(self.bucket(n) != "pending" for n in self.gate)

    def all_done(self) -> bool:
        pending = any(c.bucket == "pending" for c in self.watched.values())
        return self.gate_done() and not pending

    def snapshot(self) -> list[tuple[str, str]]:
        return sorted((name, c.bucket) for name, c in self.watched.items())


def summarize(
    pr: PullRequest,
    checks: CheckState,
    bot_status: dict[str, str],
    unresolved: list[str],
) -> str:
    counts: dict[str, int] = {}
    for c in checks.watched.values():
        counts[c.bucket] = counts.get(c.bucket, 0) + 1
    failed = sorted(name for name, c in checks.watched.items() if c.bucket in FAILED)
    required = checks.required
    green = sum(checks.bucket(n) in ("pass", "skipping") for n in required)
    bots = list(bot_status.values())
    review = REVIEW_WORDS.get(pr.review_decision, "no review required")
    parts = [
        ", ".join(f"{n} {b}" for b, n in sorted(counts.items()))
        + (f" ({', '.join(failed)})" if failed else ""),
        f"required {green}/{len(required)} green" if required else "",
        ", ".join(bots) or "no review bots yet",
        f"{len(unresolved)} unresolved threads",
        review,
        f"merge state {pr.merge_state}",
    ]
    return "; ".join(p for p in parts if p)


class Watcher:
    def __init__(  # noqa: PLR0913 - each argument is one command-line option
        self,
        gh: Gh,
        repo: str,
        pr: int,
        until: str,
        interval: int,
        *,
        bots: Sequence[str] = (),
        no_ci: bool = False,
        once: bool = False,
    ) -> None:
        self.gh, self.repo, self.pr = gh, repo, pr
        self.until, self.interval = until, interval
        self.no_ci, self.once = no_ci, once
        self.owner, self.name = repo.split("/")
        # Review bots named on the command line are waited for even before they
        # post, and naming an advisory bot makes it gate.
        self.named = tuple(dict.fromkeys(known_bot(b) for b in bots if b.strip()))
        self.advisory = tuple(b for b in ADVISORY_BOTS if b not in self.named)
        self.bots = tuple(dict.fromkeys(GATING_BOTS + self.named)) + self.advisory
        self.clock = time.monotonic
        self.empty_since: float | None = None
        self.empty_head = ""
        self.blocked_polls = 0
        self.blocked_head = ""
        self.status = ""
        self.path = state_file(repo, pr, "json")
        state = self.load()
        # First run for this PR: record what exists and report nothing.
        self.baseline = state is None
        state = state or {}
        self.reported: set[str] = {
            as_text(key) for key in as_list(state.get("reported"))
        }
        summaries = as_object(state.get("summaries"))
        self.summaries: dict[str, str] = {
            key: as_text(value) for key, value in summaries.items()
        }
        self.base_oid = as_text(state.get("base_oid"))
        self.merge_state = as_text(state.get("merge_state"))
        self.printed: set[str] = set()
        self.events = 0
        self.required: set[str] | None = None
        self.prev_snapshot: list[tuple[str, str]] | None = None
        self.pr_files: dict[str, set[str]] = {}

    def load(self) -> JsonObject | None:
        try:
            # A --once run follows a wake that may come hours after the last one.
            age = time.time() - self.path.stat().st_mtime
            if not self.once and age > STALE_STATE_SECONDS:
                return None
            state: object = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        return as_object(state) or None

    def save(self) -> None:
        state = {
            "reported": sorted(self.reported),
            "summaries": self.summaries,
            "base_oid": self.base_oid,
            "merge_state": self.merge_state,
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(state), encoding="utf-8")
        tmp.replace(self.path)

    def say(self, line: str) -> None:
        if line not in self.printed:
            self.printed.add(line)
            print(f"#{self.pr} {line}", flush=True)

    def emit(self, key: str, line: str) -> None:
        """Print an event once per PR, across restarts."""
        if key in self.reported:
            return
        self.reported.add(key)
        if not self.baseline:
            self.events += 1
            self.say(line)

    def finish(self, code: int, lines: Sequence[str] = ()) -> NoReturn:
        for line in lines:
            self.say(line)
        self.save()
        sys.exit(code)

    def required_checks(self, base: str) -> set[str]:
        """Required check names for the base branch, from rulesets and classic branch
        protection. Knowing them up front means a required check that has not started
        yet counts as pending, instead of green by omission."""
        sources = (
            (
                f"repos/{self.repo}/rules/branches/{base}",
                (
                    '.[] | select(.type == "required_status_checks")'
                    " | .parameters.required_status_checks[].context"
                ),
            ),
            (
                f"repos/{self.repo}/branches/{base}/protection/required_status_checks",
                ".contexts[]?, .checks[]?.context",
            ),
        )
        names: set[str] = set()
        for path, jq in sources:
            try:
                names.update(self.gh.lines(["api", path, "--jq", jq]))
            # Each call is a network round trip; the handler's cost is noise.
            except GhError as error:  # noqa: PERF203
                # 404 means no protection, which is normal.
                if "HTTP 404" not in str(error):
                    log(f"could not read required checks from {path}: {error}")
        return names

    def fetch_pr(self) -> PullRequest:
        proc = self.gh.run([
            "api", "graphql", "-f", f"query={QUERY}", "-f", f"owner={self.owner}",
            "-f", f"name={self.name}", "-F", f"number={self.pr}",
        ])  # fmt: skip
        try:
            return parse_pull_request(json.loads(proc.stdout))
        except ValueError as error:
            raise GhError(
                f"unreadable GraphQL reply: {error}", transient=True
            ) from error

    def fetch_checks(self) -> dict[str, Check]:
        # gh pr checks exits 8 while checks are pending and 1 when one failed.
        # Those are states, not errors: read the JSON and ignore the exit code.
        args = [
            "pr",
            "checks",
            str(self.pr),
            "-R",
            self.repo,
            "--json",
            "name,bucket,link,description",
        ]
        proc = self.gh.run(args, allow=(0, 1, 8))
        if not proc.stdout.strip():
            if "no checks reported" in proc.stderr:
                return {}
            raise GhError(
                proc.stderr.strip() or f"gh pr checks exited {proc.returncode}",
                transient=False,
            )
        try:
            return parse_checks(proc.stdout)
        except ValueError as error:
            raise GhError(
                f"unreadable checks reply: {error}", transient=True
            ) from error

    def base_overlap(self, head: str, old: str, new: str) -> list[str]:
        """Files this PR touches that the new base commits also touch."""
        try:
            if head not in self.pr_files:
                self.pr_files[head] = set(
                    self.gh.lines(
                        ["pr", "diff", str(self.pr), "-R", self.repo, "--name-only"]
                    )
                )
            moved = self.gh.lines(
                [
                    "api",
                    f"repos/{self.repo}/compare/{old}...{new}",
                    "--jq",
                    ".files[].filename",
                ]
            )
        except GhError as error:
            log(f"could not compare base commits: {error}")
            return []
        return sorted(self.pr_files[head].intersection(moved))

    def behind(self, pr: PullRequest) -> str:
        """How far the head is behind its base, for the green and ready lines."""
        if not pr.base_oid:
            return ""
        try:
            args = [
                "api",
                f"repos/{self.repo}/compare/{pr.base_oid}...{pr.head}",
                "--jq",
                ".behind_by",
            ]
            count = self.gh.run(args).stdout.strip()
        except GhError:
            return ""
        return f"; {count} commit{'' if count == '1' else 's'} behind {pr.base}"

    def bot_of(self, note: Note) -> str | None:
        """The review bot that wrote a note, matched by login, known bots first.
        Only an author GitHub marks as a bot counts, so a person whose login
        contains a bot's name is never taken for it."""
        if not note.is_bot:
            return None
        return bot_name(note.login) or bot_name(note.login, self.named)

    def report_talk(self, pr: PullRequest) -> list[str]:
        """Emit new comments, reviews and thread comments; return unresolved threads."""
        for comment in pr.comments:
            status_bot = comment.is_bot and any(
                bot in comment.login for bot in STATUS_BOTS
            )
            if comment.login in pr.mine or self.bot_of(comment) or status_bot:
                continue
            said = f"{snippet(comment.body)} {comment.url}"
            self.emit(f"c:{comment.node_id}", f"comment from {comment.login}: {said}")
        for review in pr.reviews:
            if review.login in pr.mine or review.is_bot:
                continue
            if review.state in ("APPROVED", "CHANGES_REQUESTED") or review.body.strip():
                state = review.state.lower().replace("_", " ")
                said = f"{snippet(review.body)} {review.url}"
                line = f"review from {review.login} ({state}): {said}"
                self.emit(f"c:{review.node_id}", line)
        unresolved: list[str] = []
        for thread in pr.threads:
            if not thread.resolved and thread.comments:
                unresolved.append(thread.comments[0].url)
            for index, comment in enumerate(thread.comments):
                if comment.login in pr.mine:
                    continue
                kind = "new thread" if index == 0 else "thread reply"
                said = f"{snippet(comment.body)} {comment.url}"
                line = f"{kind} from {comment.login} on {thread.where}: {said}"
                self.emit(f"c:{comment.node_id}", line)
        return unresolved

    def report_bots(
        self, pr: PullRequest, checks: dict[str, Check]
    ) -> tuple[list[str], dict[str, str]]:
        """Emit review bots finishing on the head.

        Return the gating bots still pending and a status per bot expected. A bot
        with checks is done when they finish. Otherwise it is done once it reviews
        the head commit or its summary names the head. A bot is expected once it
        has posted on the PR, or from the start when named with --bot.
        """
        short = pr.head[:7]
        pending: list[str] = []
        status: dict[str, str] = {}
        for bot in self.bots:
            own_checks = {
                name: c for name, c in checks.items() if bot_name(name) == bot
            }
            summaries = [c for c in pr.comments if self.bot_of(c) == bot]
            own_reviews = [r for r in pr.reviews if self.bot_of(r) == bot]
            if own_checks:
                done = all(c.bucket != "pending" for c in own_checks.values())
            else:
                done = any(r.commit == pr.head for r in own_reviews) or any(
                    short in s.body for s in summaries
                )
            seen = bool(own_checks or summaries or own_reviews)
            expected = seen or bot in self.named
            advisory = bot in self.advisory
            if advisory and own_checks:
                first = next(iter(own_checks.values()))
                status[bot] = f"{bot} {first.description or first.bucket} (advisory)"
            elif expected:
                tag = " (advisory)" if advisory else ""
                status[bot] = f"{bot} {'done' if done else 'pending'}{tag}"
            if expected and not done and not advisory:
                pending.append(bot)
            key = f"bot:{bot}:{pr.head}"
            was_done = key in self.reported
            if done and seen:
                failed = [name for name, c in own_checks.items() if c.bucket in FAILED]
                found = next((v for v in (verdict(s.body) for s in summaries) if v), "")
                detail = "; ".join(
                    filter(
                        None, [found, f"failed: {', '.join(failed)}" if failed else ""]
                    )
                )
                tag = " (advisory, not waited on)" if advisory else ""
                self.emit(
                    key,
                    f"{bot} finished on {short}{': ' + detail if detail else ''}{tag}",
                )
            if not advisory:
                self.report_summary_changes(bot, short, summaries, was_done=was_done)
        return pending, status

    def report_summary_changes(
        self, bot: str, short: str, summaries: list[Note], *, was_done: bool
    ) -> None:
        for s in summaries:
            new, old = digest(s.body), self.summaries.get(s.node_id)
            self.summaries[s.node_id] = new
            if was_done and old and old != new:
                text = verdict(s.body) or snippet(s.body)
                self.emit(
                    f"summary:{s.node_id}:{new}",
                    f"{bot} summary changed on {short}: {text} {s.url}",
                )

    def report_base(self, pr: PullRequest) -> None:
        old_base = self.base_oid
        if pr.base_oid and old_base and pr.base_oid != old_base and not self.baseline:
            touched = self.base_overlap(pr.head, old_base, pr.base_oid)
            if touched:
                extra = len(touched) - BASE_FILES_SHOWN
                more = f" and {extra} more" if extra > 0 else ""
                shown = ", ".join(touched[:BASE_FILES_SHOWN])
                moved = f"{pr.base} moved to {pr.base_oid[:7]}"
                line = f"{moved} and touches files in this PR: {shown}{more}"
                self.emit(f"base:{pr.base_oid}", line)
        if pr.base_oid:
            self.base_oid = pr.base_oid
        if pr.merge_state != "UNKNOWN":
            if (
                pr.merge_state in ("BEHIND", "DIRTY")
                and self.merge_state != pr.merge_state
            ):
                line = (
                    dirty_line(pr.base)
                    if pr.merge_state == "DIRTY"
                    else behind_line(pr.base)
                )
                self.emit(f"merge:{pr.merge_state}:{pr.head}:{pr.base_oid}", line)
            self.merge_state = pr.merge_state

    def poll(self) -> None:
        pr = self.fetch_pr()
        if pr.state == "MERGED":
            self.finish(0, [f"merged: {pr.url}"])
        if pr.state == "CLOSED":
            self.finish(1, [f"closed without merging: {pr.url}"])
        if self.required is None:
            self.required = self.required_checks(pr.base)
            names = ", ".join(sorted(self.required)) or "none set, so every check gates"
            log(f"watching {self.repo}#{self.pr} until {self.until}; required: {names}")
        self.events = 0
        checks = self.check_state(pr, self.required)
        for line in checks.fail_lines():
            self.emit(f"fail:{pr.head}:{line}", line)
        # Checks appear a few seconds after a push. Two identical polls in a row
        # guard against calling a half-registered set of checks finished.
        snapshot = checks.snapshot()
        stable = snapshot == self.prev_snapshot
        self.prev_snapshot = snapshot

        unresolved = self.report_talk(pr)
        bots_pending, bot_status = self.report_bots(pr, checks.checks)
        self.report_base(pr)
        summary = summarize(pr, checks, bot_status, unresolved)
        gate = Gate(
            green=checks.gate_done() and stable and not checks.fail_lines(),
            fail_lines=checks.fail_lines(),
            bots_pending=bots_pending,
            unresolved=unresolved,
            summary=summary,
            blocked_polls=self.blocked_streak(pr),
            required_known=bool(self.required),
        )
        outcome = self.judge(pr, gate)
        checks_key = f"checks:{pr.head}"
        if outcome is not None and outcome.code == 0:
            # A green or ready line carries the same summary as the checks line.
            self.reported.add(checks_key)
            self.finish(0, [line + self.behind(pr) for line in outcome.lines])
        if outcome is not None and outcome.code is not None:
            self.finish(outcome.code, outcome.lines)
        if outcome is not None:
            self.emit(outcome.key, outcome.lines[0])
        if checks.all_done() and (stable or self.baseline):
            self.emit(checks_key, f"checks finished on {pr.head[:7]}: {summary}")
        self.status = self.waiting_line(pr, checks, outcome, summary)
        if self.until == "any-change" and self.events:
            self.finish(0)

    def waiting_line(
        self, pr: PullRequest, checks: CheckState, outcome: Outcome | None, summary: str
    ) -> str:
        """What a poll that ends nothing is waiting for, for --once to report."""
        if outcome is not None:
            return outcome.lines[0]
        if checks.no_ci() and not self.no_ci and self.until != "any-change":
            return (
                f"no CI checks registered on {pr.head[:7]} yet;"
                " if the repository runs no CI on this change, rerun with --no-ci"
            )
        return f"waiting on {pr.head[:7]}: {summary}"

    def run_once(self) -> NoReturn:
        """Poll twice, the least that shows a set of checks has settled, and exit
        with the result, or 3 with what the PR is still waiting for. While an
        otherwise-ready head is BLOCKED, keep polling until the grace runs out:
        no later wake is coming to judge it."""
        polls = 0
        while True:
            if polls:
                time.sleep(self.interval)
            try:
                self.poll()
            except GhError as error:
                if not error.transient:
                    self.finish(1, [f"pr_wait stopped: {error}"])
                # An outage is not the PR needing action; the agent runs again.
                line = f"could not reach GitHub: {error}; run --once again shortly"
                self.finish(3, [line])
            self.save()
            self.baseline = False
            polls += 1
            if polls >= 2 and not self.blocked_polls:
                self.finish(3, [self.status])

    def check_state(self, pr: PullRequest, required: set[str]) -> CheckState:
        """Fetch the checks. A head that shows no CI check for NO_CHECKS_SECONDS
        stops the watch unless --no-ci said the repository runs none on it."""
        fetched = self.fetch_checks()
        now = self.clock()
        if not CheckState(fetched, required).no_ci():
            self.empty_since = None
        elif self.empty_since is None or self.empty_head != pr.head:
            self.empty_since = now
        self.empty_head = pr.head
        waited = self.empty_since is not None and (
            now - self.empty_since >= NO_CHECKS_SECONDS
        )
        if waited and not self.no_ci and self.until != "any-change":
            self.finish(1, [no_checks_line(pr.head, NO_CHECKS_SECONDS)])
        return CheckState(fetched, required, settled=self.no_ci)

    def judge(self, pr: PullRequest, gate: Gate) -> Outcome | None:
        """Decide this poll. Only polls that stopped at BLOCKED extend the streak,
        so a long wait for CI or an approval, which GitHub also reports as
        BLOCKED, does not use up the grace polls."""
        outcome = decide(self.until, pr, gate)
        self.blocked_polls = gate.blocked_polls if outcome == BLOCKED_GRACE else 0
        return None if outcome == BLOCKED_GRACE else outcome

    def blocked_streak(self, pr: PullRequest) -> int:
        """This poll's place in a run of otherwise-ready BLOCKED polls of one head."""
        if pr.merge_state != "BLOCKED" or self.blocked_head != pr.head:
            self.blocked_polls = 0
        self.blocked_head = pr.head
        return self.blocked_polls + 1 if pr.merge_state == "BLOCKED" else 0

    def run(self) -> NoReturn:
        failures = 0
        while True:
            try:
                self.poll()
                failures = 0
            except GhError as error:
                if not error.transient:
                    self.finish(1, [f"pr_wait stopped: {error}"])
                failures += 1
                log(f"poll failed ({failures}/{MAX_FAILED_POLLS}): {error}")
                if failures >= MAX_FAILED_POLLS:
                    gone = f"GitHub unreachable for {failures} polls"
                    self.finish(1, [f"pr_wait stopped: {gone}: {error}"])
            else:
                self.save()
                if self.baseline:
                    log(f"baseline recorded for {self.repo}#{self.pr}")
                self.baseline = False
            time.sleep(self.interval)


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="pr_wait.py", description="Watch a GitHub PR and print one line per event."
    )
    parser.add_argument("pr", nargs="?", help="PR number or URL")
    parser.add_argument(
        "--repo", help="owner/name (default: from the URL or the current checkout)"
    )
    parser.add_argument(
        "--until", choices=("green", "ready", "any-change"), default="ready"
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=20,
        help="seconds between polls (default 20, min 5)",
    )
    parser.add_argument(
        "--bot",
        action="append",
        default=[],
        help="a review bot the repository runs, by login or check name; repeatable."
        " `ready` waits for it even before it posts",
    )
    parser.add_argument(
        "--no-ci",
        action="store_true",
        help="the repository runs no CI on this change, so a head with no checks is"
        " green; without it, no checks for a minute stops the watch with exit 1",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="poll at least twice, --interval apart, and exit: 0 and 1 as usual, or 3"
        " with what the PR is still waiting for; for harnesses that wake the agent",
    )
    args = parser.parse_args()
    gh = Gh()
    repo, pr = resolve_target(
        gh, cast("str | None", args.pr), cast("str | None", args.repo)
    )
    _lock = lock(repo, pr)
    until, interval = cast("str", args.until), max(cast("int", args.interval), 5)
    bots, no_ci = cast("list[str]", args.bot), cast("bool", args.no_ci)
    once = cast("bool", args.once)
    watcher = Watcher(gh, repo, pr, until, interval, bots=bots, no_ci=no_ci, once=once)
    if once:
        watcher.run_once()
    watcher.run()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
