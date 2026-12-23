# pyright: standard
"""Exercise the babysit-pr watcher's pure logic and its cross-platform lock, using only
stdlib."""

from __future__ import annotations

import contextlib
import importlib.machinery
import importlib.util
import io
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

SCRIPT = (
    Path(__file__).resolve().parent.parent
    / "skills"
    / "babysit-pr"
    / "scripts"
    / "pr_wait.py"
)
SPEC = importlib.util.spec_from_file_location("pr_wait", SCRIPT)
if SPEC is None or not isinstance(SPEC.loader, importlib.machinery.SourceFileLoader):
    raise ImportError("cannot load pr_wait.py")
pr_wait = importlib.util.module_from_spec(SPEC)
sys.modules["pr_wait"] = pr_wait  # dataclasses resolve annotations through sys.modules
SPEC.loader.exec_module(pr_wait)


def pull_request(**changes):
    fields = {
        "url": "https://github.com/o/r/pull/7",
        "state": "OPEN",
        "head": "abcdef1234",
        "base": "main",
        "base_oid": "base123",
        "merge_state": "CLEAN",
        "review_decision": "",
        "is_draft": False,
        "mine": frozenset({"me"}),
        "comments": [],
        "reviews": [],
        "threads": [],
    }
    fields.update(changes)
    return pr_wait.PullRequest(**fields)


def gate(**changes):
    fields = {
        "green": True,
        "fail_lines": [],
        "bots_pending": [],
        "unresolved": [],
        "summary": "2 pass",
    }
    fields.update(changes)
    return pr_wait.Gate(**fields)


class SplitTargetTest(unittest.TestCase):
    def test_reads_numbers_and_urls(self):
        self.assertEqual(pr_wait.split_target("#12", None), (None, 12))
        self.assertEqual(pr_wait.split_target("12", "o/r"), ("o/r", 12))
        self.assertEqual(
            pr_wait.split_target("https://github.com/o/r.js/pull/5/files", None),
            ("o/r.js", 5),
        )
        self.assertEqual(
            pr_wait.split_target("https://github.com/o/r/pull/5", "x/y"), ("x/y", 5)
        )

    def test_rejects_bad_input(self):
        for raw, repo in [
            (None, None),
            ("  ", None),
            ("abc", None),
            ("0", None),
            ("3", "not-a-repo"),
        ]:
            with self.subTest(raw=raw, repo=repo), self.assertRaises(ValueError):
                pr_wait.split_target(raw, repo)


class DecideTest(unittest.TestCase):
    def test_ready_when_every_condition_holds(self):
        outcome = pr_wait.decide("ready", pull_request(), gate())
        self.assertEqual(
            (outcome.code, outcome.lines), (0, ["ready on abcdef1: 2 pass"])
        )

    def test_keeps_watching_until_green_and_bots_done(self):
        self.assertIsNone(pr_wait.decide("ready", pull_request(), gate(green=False)))
        self.assertIsNone(
            pr_wait.decide("ready", pull_request(), gate(bots_pending=["greptile"]))
        )
        self.assertIsNone(
            pr_wait.decide("any-change", pull_request(merge_state="DIRTY"), gate())
        )

    def test_green_ignores_review_state(self):
        outcome = pr_wait.decide(
            "green", pull_request(review_decision="CHANGES_REQUESTED"), gate()
        )
        self.assertEqual(
            (outcome.code, outcome.lines), (0, ["green on abcdef1: 2 pass"])
        )

    def test_failures_and_conflicts_stop_with_code_1(self):
        cases = {
            "conflict": (
                pull_request(merge_state="DIRTY"),
                gate(),
                "merge state is DIRTY",
            ),
            "failed check": (
                pull_request(),
                gate(green=False, fail_lines=["check failed: ci x"]),
                "check failed",
            ),
            "thread": (
                pull_request(),
                gate(unresolved=["u1"]),
                "blocked by 1 unresolved threads",
            ),
            "changes": (
                pull_request(review_decision="CHANGES_REQUESTED"),
                gate(),
                "changes requested",
            ),
            "draft": (pull_request(is_draft=True), gate(), "draft"),
            "behind": (
                pull_request(merge_state="BEHIND"),
                gate(),
                "merge state is BEHIND",
            ),
        }
        for name, (pr, state, expected) in cases.items():
            with self.subTest(name):
                outcome = pr_wait.decide("ready", pr, state)
                self.assertEqual(outcome.code, 1)
                self.assertIn(expected, outcome.lines[0])

    def test_missing_approval_reports_once_per_head_and_keeps_watching(self):
        # GitHub reports BLOCKED while a required approval is missing.
        pr = pull_request(review_decision="REVIEW_REQUIRED", merge_state="BLOCKED")
        outcome = pr_wait.decide("ready", pr, gate())
        self.assertIsNone(outcome.code)
        self.assertEqual(outcome.key, "approval:abcdef1234")
        self.assertTrue(outcome.lines[0].startswith("waiting for approval on abcdef1"))

    def test_a_branch_rule_blocking_the_merge_is_blocked_once_it_persists(self):
        blocked = pull_request(merge_state="BLOCKED")
        grace = pr_wait.decide(
            "ready", blocked, gate(blocked_polls=pr_wait.BLOCKED_POLLS - 1)
        )
        self.assertEqual(grace, pr_wait.BLOCKED_GRACE)
        outcome = pr_wait.decide(
            "ready", blocked, gate(blocked_polls=pr_wait.BLOCKED_POLLS)
        )
        self.assertEqual(outcome.code, 1)
        self.assertIn("a branch rule blocks merging", outcome.lines[0])
        outcome = pr_wait.decide(
            "ready", blocked, gate(blocked_polls=3, required_known=False)
        )
        self.assertIn("no required checks were readable", outcome.lines[0])

    def test_an_unknown_merge_state_keeps_watching(self):
        self.assertIsNone(
            pr_wait.decide("ready", pull_request(merge_state="UNKNOWN"), gate())
        )

    def test_requested_changes_name_the_reviewers_and_mark_bots(self):
        reviews = [
            pr_wait.Note(
                "r1", "u1", "", "ana", is_bot=False, state="CHANGES_REQUESTED"
            ),
            pr_wait.Note("r2", "u2", "", "ana", is_bot=False, state="APPROVED"),
            pr_wait.Note(
                "r3", "u3", "", "bob", is_bot=False, state="CHANGES_REQUESTED"
            ),
            pr_wait.Note(
                "r4", "u4", "", "lint-bot", is_bot=True, state="CHANGES_REQUESTED"
            ),
        ]
        pr = pull_request(review_decision="CHANGES_REQUESTED", reviews=reviews)
        outcome = pr_wait.decide("ready", pr, gate())
        self.assertEqual(
            outcome.lines,
            ["blocked on abcdef1: changes requested by bob, lint-bot (bot)"],
        )


class ParseTest(unittest.TestCase):
    def test_missing_and_mistyped_fields_read_as_empty(self):
        payload = {
            "data": {
                "viewer": {"login": "me"},
                "repository": {
                    "pullRequest": {
                        "url": "u",
                        "state": "OPEN",
                        "headRefOid": "h" * 40,
                        "isDraft": "yes",
                        "author": None,
                        "comments": {
                            "nodes": [
                                {
                                    "id": "c1",
                                    "author": {"login": "bot", "__typename": "Bot"},
                                }
                            ]
                        },
                        "reviewThreads": {
                            "nodes": [
                                {
                                    "isResolved": False,
                                    "path": "a.py",
                                    "line": 3,
                                    "comments": {"nodes": [{"id": "t1", "url": "tu"}]},
                                }
                            ]
                        },
                    }
                },
            }
        }
        pr = pr_wait.parse_pull_request(payload)
        self.assertFalse(pr.is_draft)
        self.assertEqual(pr.mine, frozenset({"me", "ghost"}))
        self.assertEqual(
            (pr.comments[0].login, pr.comments[0].is_bot, pr.comments[0].body),
            ("bot", True, ""),
        )
        self.assertEqual(pr.reviews, [])
        self.assertEqual(
            (pr.threads[0].where, pr.threads[0].comments[0].login), ("a.py:3", "ghost")
        )

    def test_missing_pull_request_is_an_error(self):
        with self.assertRaises(pr_wait.GhError):
            pr_wait.parse_pull_request({"data": {"repository": {"pullRequest": None}}})

    def test_duplicate_checks_keep_the_worst_bucket(self):
        checks = pr_wait.parse_checks(
            '[{"name": "ci", "bucket": "pass"}, {"name": "ci", "bucket": "fail"},'
            ' {"name": "lint", "bucket": "pending"}]'
        )
        self.assertEqual(
            {name: c.bucket for name, c in checks.items()},
            {"ci": "fail", "lint": "pending"},
        )


class CheckStateTest(unittest.TestCase):
    def check(self, name, bucket):
        return pr_wait.Check(name, bucket, "https://ci/" + name, "")

    def test_a_required_check_not_yet_started_is_pending(self):
        state = pr_wait.CheckState(
            {"lint": self.check("lint", "pass")}, {"lint", "test"}
        )
        self.assertFalse(state.gate_done())
        self.assertEqual(state.bucket("test"), "pending")

    def test_without_required_checks_every_ci_check_gates_except_review_bots(self):
        checks = {
            "ci": self.check("ci", "fail"),
            "Greptile Review": self.check("Greptile Review", "pending"),
            "CodeRabbit": self.check("CodeRabbit", "pending"),
        }
        state = pr_wait.CheckState(checks, set())
        self.assertEqual(state.fail_lines(), ["check failed: ci https://ci/ci"])
        self.assertTrue(state.gate_done())
        self.assertFalse(state.all_done())  # Greptile's own check is still pending
        self.assertNotIn(
            "CodeRabbit", state.watched
        )  # advisory bots are never waited on

    def test_no_ci_checks_are_done_only_once_settled(self):
        self.assertFalse(pr_wait.CheckState({}, set()).gate_done())
        self.assertTrue(pr_wait.CheckState({}, set(), settled=True).gate_done())
        self.assertFalse(
            pr_wait.CheckState({}, {"test"}, settled=True).gate_done()
        )  # required, not started


class FakeGh:
    """Answers the gh calls a watcher makes from canned PR data."""

    def __init__(self, checks, reviews=()):
        self.checks = checks
        self.reviews = list(reviews)
        self.merge_state = "CLEAN"
        self.review_decision: str | None = None

    def run(self, args, allow=(0,)):
        if args[:2] == ["api", "graphql"]:
            pr = {
                "url": "https://github.com/o/r/pull/7",
                "state": "OPEN",
                "headRefOid": "h" * 40,
                "baseRefName": "main",
                "mergeStateStatus": self.merge_state,
                "reviewDecision": self.review_decision,
                "isDraft": False,
                "author": {"login": "me"},
                "baseRef": {"target": {"oid": "b" * 40}},
                "comments": {"nodes": []},
                "reviews": {"nodes": self.reviews},
                "reviewThreads": {"nodes": []},
            }
            payload = {
                "data": {"viewer": {"login": "me"}, "repository": {"pullRequest": pr}}
            }
            return pr_wait.subprocess.CompletedProcess(
                args, 0, pr_wait.json.dumps(payload), ""
            )
        if args[:2] == ["pr", "checks"]:
            if not self.checks:
                return pr_wait.subprocess.CompletedProcess(
                    args, 1, "", "no checks reported on the 'x' branch"
                )
            return pr_wait.subprocess.CompletedProcess(
                args, 0, pr_wait.json.dumps(self.checks), ""
            )
        if args[0] == "api" and "/compare/" in args[1]:
            return pr_wait.subprocess.CompletedProcess(args, 0, "0", "")
        raise pr_wait.GhError("HTTP 404", transient=False)  # no branch protection

    def lines(self, args):
        return [line for line in self.run(args).stdout.splitlines() if line]


class WatcherTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        environ = {"LOCALAPPDATA": self.tmp.name, "XDG_STATE_HOME": self.tmp.name}
        patcher = unittest.mock.patch.dict(pr_wait.os.environ, environ)
        patcher.start()
        self.addCleanup(patcher.stop)

    def watch(self, gh, polls, seconds_per_poll=20, before_poll=None, **options):
        """Poll up to `polls` times, calling before_poll(count) first if given;
        return (exit code or None, poll count, printed lines)."""
        watcher = pr_wait.Watcher(gh, "o/r", 7, "ready", 5, **options)
        ticks = iter(range(0, 10_000, seconds_per_poll))
        watcher.clock = lambda: float(next(ticks))
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            for count in range(1, polls + 1):
                if before_poll:
                    before_poll(count)
                try:
                    watcher.poll()
                except SystemExit as stop:
                    return stop.code, count, out.getvalue().splitlines()
                watcher.save()
                watcher.baseline = False
        return None, polls, out.getvalue().splitlines()

    def test_ready_needs_two_identical_polls(self):
        code, count, lines = self.watch(
            FakeGh([{"name": "ci", "bucket": "pass"}]), polls=3
        )
        self.assertEqual((code, count), (0, 2))
        self.assertTrue(lines[-1].startswith("#7 ready on hhhhhhh"))

    def test_a_named_bot_is_waited_for_before_it_posts(self):
        gh = FakeGh([{"name": "ci", "bucket": "pass"}])
        self.assertEqual(self.watch(gh, polls=3, bots=["copilot"])[0], None)
        gh.reviews.append(
            {
                "id": "r1",
                "url": "u",
                "state": "COMMENTED",
                "body": "ok",
                "commit": {"oid": "h" * 40},
                "author": {
                    "login": "copilot-pull-request-reviewer",
                    "__typename": "Bot",
                },
            }
        )
        code, _, lines = self.watch(gh, polls=3, bots=["copilot"])
        self.assertEqual(code, 0)
        self.assertIn("copilot done", lines[-1])

    def test_naming_an_advisory_bot_makes_it_gate(self):
        gh = FakeGh([{"name": "ci", "bucket": "pass"}])
        self.assertEqual(self.watch(gh, polls=3, bots=["coderabbit"])[0], None)

    def test_a_bot_named_by_its_full_login_or_part_of_it_is_the_known_bot(self):
        self.assertEqual(pr_wait.known_bot(" CodeRabbitAI "), "coderabbit")
        self.assertEqual(pr_wait.known_bot("rabbit"), "coderabbit")
        self.assertEqual(pr_wait.known_bot("copilot"), "copilot")
        gh = FakeGh([{"name": "ci", "bucket": "pass"}])
        gh.reviews.append(
            {
                "id": "r1",
                "url": "u",
                "state": "COMMENTED",
                "body": "ok",
                "commit": {"oid": "h" * 40},
                "author": {"login": "coderabbitai", "__typename": "Bot"},
            }
        )
        code, _, lines = self.watch(gh, polls=3, bots=["coderabbitai"])
        self.assertEqual(code, 0)
        self.assertIn("coderabbit done", lines[-1])

    def test_blocked_grace_counts_only_polls_that_are_otherwise_ready(self):
        # GitHub reports BLOCKED throughout a wait for approval, then may keep
        # reporting it briefly after the approval lands.
        gh = FakeGh([{"name": "ci", "bucket": "pass"}])
        gh.merge_state = "BLOCKED"

        def approve_after(polls, clear_at=None):
            def before_poll(count):
                gh.review_decision = "APPROVED" if count > polls else "REVIEW_REQUIRED"
                if count == clear_at:
                    gh.merge_state = "CLEAN"

            return before_poll

        code, count, _ = self.watch(gh, polls=12, before_poll=approve_after(5))
        self.assertEqual((code, count), (1, 5 + pr_wait.BLOCKED_POLLS))
        code, count, _ = self.watch(
            gh, polls=12, before_poll=approve_after(5, clear_at=7)
        )
        self.assertEqual((code, count), (0, 7))

    def test_a_named_bot_never_takes_over_a_ci_check_or_a_human(self):
        gh = FakeGh(
            [
                {"name": "ci", "bucket": "pass"},
                {"name": "copilot-setup-steps", "bucket": "fail"},
            ]
        )
        code, _, lines = self.watch(gh, polls=3, bots=["copilot"])
        self.assertEqual(code, 1)
        self.assertTrue(lines[-1].startswith("#7 check failed: copilot-setup-steps"))
        gh.checks[1]["bucket"] = "pass"  # a finished CI job is not the bot's review
        self.assertEqual(self.watch(gh, polls=3, bots=["copilot"])[0], None)
        watcher = pr_wait.Watcher(gh, "o/r", 7, "ready", 5, bots=["copilot"])
        human = pr_wait.Note("c1", "u", "", "copilot-fan", is_bot=False)
        self.assertIsNone(watcher.bot_of(human))
        self.assertEqual(
            watcher.bot_of(
                pr_wait.Note("c2", "u", "", "copilot-reviewer", is_bot=True)
            ),
            "copilot",
        )

    def test_a_person_is_never_taken_for_a_known_bot(self):
        watcher = pr_wait.Watcher(FakeGh([]), "o/r", 7, "ready", 5)
        self.assertIsNone(
            watcher.bot_of(pr_wait.Note("c1", "u", "", "greptile-fan", is_bot=False))
        )
        self.assertEqual(
            watcher.bot_of(pr_wait.Note("c2", "u", "", "greptile-apps", is_bot=True)),
            "greptile",
        )
        gh = FakeGh([{"name": "ci", "bucket": "pass"}])
        self.assertEqual(self.watch(gh, polls=3)[0], 0)
        gh.reviews.append(
            {
                "id": "r1",
                "url": "u",
                "state": "COMMENTED",
                "body": "I am not a bot",
                "commit": {"oid": "h" * 40},
                "author": {"login": "greptile-fan", "__typename": "User"},
            }
        )
        code, _, lines = self.watch(gh, polls=3)
        self.assertEqual(code, 0)
        self.assertFalse(any("greptile done" in line for line in lines), lines)

    def test_no_checks_for_a_minute_asks_whether_the_repository_runs_ci(self):
        code, count, lines = self.watch(FakeGh([]), polls=12, seconds_per_poll=25)
        self.assertEqual(
            (code, count), (1, 4)
        )  # first seen at 0s, a minute passed at 75s
        self.assertEqual(
            lines[-1],
            "#7 no CI checks registered on hhhhhhh after 60s;"
            " if the repository runs no CI on this change, rerun with --no-ci",
        )
        self.assertEqual(
            self.watch(FakeGh([]), polls=4, seconds_per_poll=5)[0], None
        )  # fast polls wait longer

    def test_checks_that_register_late_reset_the_minute(self):
        gh = FakeGh([])

        def register_at_poll_3(count):
            if count == 3:
                gh.checks = [{"name": "ci", "bucket": "pending"}]

        code, _, _ = self.watch(
            gh, polls=8, seconds_per_poll=25, before_poll=register_at_poll_3
        )
        self.assertIsNone(code)

    def test_no_ci_makes_a_head_without_checks_green_at_once(self):
        code, count, lines = self.watch(FakeGh([]), polls=3, no_ci=True)
        self.assertEqual((code, count), (0, 2))
        self.assertTrue(lines[-1].startswith("#7 ready on hhhhhhh"))
        failing = FakeGh(
            [{"name": "ci", "bucket": "fail"}]
        )  # checks that do run still gate
        self.assertEqual(self.watch(failing, polls=3, no_ci=True)[0], 1)

    def once(self, gh, until="ready", **options):
        """Run --once; return (exit code, printed lines)."""
        watcher = pr_wait.Watcher(gh, "o/r", 7, until, 5, once=True, **options)
        out = io.StringIO()
        with (
            unittest.mock.patch.object(pr_wait.time, "sleep"),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            try:
                watcher.run_once()
            except SystemExit as stop:
                return stop.code, out.getvalue().splitlines()
        self.fail("run_once returned")
        return None

    def test_once_reports_ready_or_what_the_pr_still_waits_for(self):
        self.assertEqual(self.once(FakeGh([{"name": "ci", "bucket": "pass"}]))[0], 0)
        code, lines = self.once(FakeGh([{"name": "ci", "bucket": "pending"}]))
        self.assertEqual(code, 3)
        self.assertTrue(lines[-1].startswith("#7 waiting on hhhhhhh:"), lines)
        approval = FakeGh([{"name": "ci", "bucket": "pass"}])
        approval.review_decision, approval.merge_state = "REVIEW_REQUIRED", "BLOCKED"
        code, lines = self.once(approval)
        self.assertEqual((code, len(lines)), (3, 1))
        self.assertTrue(
            lines[0].startswith("#7 waiting for approval on hhhhhhh:"), lines
        )
        self.assertEqual(self.once(FakeGh([{"name": "ci", "bucket": "fail"}]))[0], 1)

    def test_once_without_checks_suggests_no_ci_and_honors_it(self):
        code, lines = self.once(FakeGh([]))
        self.assertEqual(code, 3)
        self.assertIn("rerun with --no-ci", lines[-1])
        self.assertEqual(self.once(FakeGh([]), no_ci=True)[0], 0)
        code, lines = self.once(FakeGh([]), until="any-change")  # any-change ignores CI
        self.assertEqual(code, 3)
        self.assertNotIn("--no-ci", lines[-1])

    def test_once_asks_to_run_again_after_an_outage_but_stops_on_other_errors(self):
        class FailingGh(FakeGh):
            def __init__(self, error):
                super().__init__([{"name": "ci", "bucket": "pass"}])
                self.error = error

            def run(self, args, allow=(0,)):
                if args[:2] == ["api", "graphql"]:
                    raise self.error
                return super().run(args, allow)

        code, lines = self.once(FailingGh(pr_wait.GhError("HTTP 502", transient=True)))
        self.assertEqual(code, 3)
        self.assertEqual(
            lines[-1], "#7 could not reach GitHub: HTTP 502; run --once again shortly"
        )
        code, lines = self.once(FailingGh(pr_wait.GhError("HTTP 404", transient=False)))
        self.assertEqual((code, lines[-1]), (1, "#7 pr_wait stopped: HTTP 404"))

    def test_once_reaches_the_branch_rule_verdict_itself(self):
        # No later wake comes for a PR that a branch rule holds.
        gh = FakeGh([{"name": "ci", "bucket": "pass"}])
        gh.review_decision, gh.merge_state = "APPROVED", "BLOCKED"
        code, lines = self.once(gh)
        self.assertEqual(code, 1)
        self.assertIn("a branch rule blocks merging", lines[-1])

    def test_once_reports_what_arrived_since_the_last_run_however_long_ago(self):
        gh = FakeGh([{"name": "ci", "bucket": "pending"}])
        self.assertEqual(self.once(gh)[0], 3)  # the first run records a baseline
        gh.reviews.append(
            {
                "id": "r1",
                "url": "u",
                "state": "COMMENTED",
                "body": "Please rename foo",
                "commit": {"oid": "h" * 40},
                "author": {"login": "alice", "__typename": "User"},
            }
        )
        path = pr_wait.state_file("o/r", 7, "json")
        stale = path.stat().st_mtime - pr_wait.STALE_STATE_SECONDS - 3600
        pr_wait.os.utime(path, (stale, stale))
        code, lines = self.once(gh)
        self.assertEqual(code, 3)
        self.assertTrue(
            any("alice" in line and "Please rename foo" in line for line in lines),
            lines,
        )

    def test_a_malformed_state_file_starts_fresh_without_crashing(self):
        path = pr_wait.state_file("o/r", 7, "json")
        path.parent.mkdir(parents=True)
        path.write_text('{"reported": 5, "summaries": [1]}', encoding="utf-8")
        watcher = pr_wait.Watcher(FakeGh([]), "o/r", 7, "ready", 5)
        self.assertEqual((watcher.reported, watcher.summaries), (set(), {}))


class LockTest(unittest.TestCase):
    def test_a_second_lock_on_the_same_file_fails_until_the_first_is_released(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "nested" / "o__r__7.lock"
            first = pr_wait.try_lock(path)
            self.assertIsNotNone(first)
            self.assertIsNone(pr_wait.try_lock(path))
            first.close()
            again = pr_wait.try_lock(path)
            self.assertIsNotNone(again)
            again.close()

    def test_state_files_keep_dots_in_repo_names(self):
        self.assertEqual(pr_wait.state_file("o/r.js", 7, "pid").name, "o__r.js__7.pid")


if __name__ == "__main__":
    unittest.main()
