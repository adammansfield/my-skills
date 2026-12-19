"""Exercise the babysit-pr watcher's pure logic and its cross-platform lock, using only stdlib."""

import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parent.parent / "skills" / "babysit-pr" / "scripts" / "pr_wait.py"
# The script's floor is Python 3.11; the repository's checks run on 3.8 and newer.
SUPPORTED = sys.version_info >= (3, 11)
if SUPPORTED:
    SPEC = importlib.util.spec_from_file_location("pr_wait", SCRIPT)
    pr_wait = importlib.util.module_from_spec(SPEC)
    sys.modules["pr_wait"] = pr_wait  # dataclasses resolve annotations through sys.modules
    SPEC.loader.exec_module(pr_wait)


def pull_request(**changes):
    fields = dict(url="https://github.com/o/r/pull/7", state="OPEN", head="abcdef1234", base="main",
                  base_oid="base123", merge_state="CLEAN", review_decision="", is_draft=False,
                  mine=frozenset({"me"}), comments=[], reviews=[], threads=[])
    fields.update(changes)
    return pr_wait.PullRequest(**fields)


def gate(**changes):
    fields = dict(green=True, fail_lines=[], bots_pending=[], unresolved=[], summary="2 pass")
    fields.update(changes)
    return pr_wait.Gate(**fields)


@unittest.skipUnless(SUPPORTED, "pr_wait.py needs Python 3.11 or newer")
class SplitTargetTest(unittest.TestCase):
    def test_reads_numbers_and_urls(self):
        self.assertEqual(pr_wait.split_target("#12", None), (None, 12))
        self.assertEqual(pr_wait.split_target("12", "o/r"), ("o/r", 12))
        self.assertEqual(pr_wait.split_target("https://github.com/o/r.js/pull/5/files", None), ("o/r.js", 5))
        self.assertEqual(pr_wait.split_target("https://github.com/o/r/pull/5", "x/y"), ("x/y", 5))

    def test_rejects_bad_input(self):
        for raw, repo in [(None, None), ("  ", None), ("abc", None), ("0", None), ("3", "not-a-repo")]:
            with self.subTest(raw=raw, repo=repo), self.assertRaises(ValueError):
                pr_wait.split_target(raw, repo)


@unittest.skipUnless(SUPPORTED, "pr_wait.py needs Python 3.11 or newer")
class DecideTest(unittest.TestCase):
    def test_ready_when_every_condition_holds(self):
        outcome = pr_wait.decide("ready", pull_request(), gate())
        self.assertEqual((outcome.code, outcome.lines), (0, ["ready on abcdef1: 2 pass"]))

    def test_keeps_watching_until_green_and_bots_done(self):
        self.assertIsNone(pr_wait.decide("ready", pull_request(), gate(green=False)))
        self.assertIsNone(pr_wait.decide("ready", pull_request(), gate(bots_pending=["greptile"])))
        self.assertIsNone(pr_wait.decide("any-change", pull_request(merge_state="DIRTY"), gate()))

    def test_green_ignores_review_state(self):
        outcome = pr_wait.decide("green", pull_request(review_decision="CHANGES_REQUESTED"), gate())
        self.assertEqual((outcome.code, outcome.lines), (0, ["green on abcdef1: 2 pass"]))

    def test_failures_and_conflicts_stop_with_code_1(self):
        cases = {
            "conflict": (pull_request(merge_state="DIRTY"), gate(), "merge state is DIRTY"),
            "failed check": (pull_request(), gate(green=False, fail_lines=["check failed: ci x"]), "check failed"),
            "thread": (pull_request(), gate(unresolved=["u1"]), "blocked by 1 unresolved threads"),
            "changes": (pull_request(review_decision="CHANGES_REQUESTED"), gate(), "requests changes"),
            "draft": (pull_request(is_draft=True), gate(), "draft"),
            "behind": (pull_request(merge_state="BEHIND"), gate(), "merge state is BEHIND"),
        }
        for name, (pr, state, expected) in cases.items():
            with self.subTest(name):
                outcome = pr_wait.decide("ready", pr, state)
                self.assertEqual(outcome.code, 1)
                self.assertIn(expected, outcome.lines[0])

    def test_missing_approval_reports_once_per_head_and_keeps_watching(self):
        outcome = pr_wait.decide("ready", pull_request(review_decision="REVIEW_REQUIRED"), gate())
        self.assertIsNone(outcome.code)
        self.assertEqual(outcome.key, "approval:abcdef1234")
        self.assertTrue(outcome.lines[0].startswith("waiting for approval on abcdef1"))


@unittest.skipUnless(SUPPORTED, "pr_wait.py needs Python 3.11 or newer")
class ParseTest(unittest.TestCase):
    def test_missing_and_mistyped_fields_read_as_empty(self):
        payload = {"data": {"viewer": {"login": "me"}, "repository": {"pullRequest": {
            "url": "u", "state": "OPEN", "headRefOid": "h" * 40, "isDraft": "yes", "author": None,
            "comments": {"nodes": [{"id": "c1", "author": {"login": "bot", "__typename": "Bot"}}]},
            "reviewThreads": {"nodes": [{"isResolved": False, "path": "a.py", "line": 3,
                                         "comments": {"nodes": [{"id": "t1", "url": "tu"}]}}]},
        }}}}
        pr = pr_wait.parse_pull_request(payload)
        self.assertFalse(pr.is_draft)
        self.assertEqual(pr.mine, frozenset({"me", "ghost"}))
        self.assertEqual((pr.comments[0].login, pr.comments[0].is_bot, pr.comments[0].body), ("bot", True, ""))
        self.assertEqual(pr.reviews, [])
        self.assertEqual((pr.threads[0].where, pr.threads[0].comments[0].login), ("a.py:3", "ghost"))

    def test_missing_pull_request_is_an_error(self):
        with self.assertRaises(pr_wait.GhError):
            pr_wait.parse_pull_request({"data": {"repository": {"pullRequest": None}}})

    def test_duplicate_checks_keep_the_worst_bucket(self):
        checks = pr_wait.parse_checks('[{"name": "ci", "bucket": "pass"}, {"name": "ci", "bucket": "fail"},'
                                      ' {"name": "lint", "bucket": "pending"}]')
        self.assertEqual({name: c.bucket for name, c in checks.items()}, {"ci": "fail", "lint": "pending"})


@unittest.skipUnless(SUPPORTED, "pr_wait.py needs Python 3.11 or newer")
class CheckStateTest(unittest.TestCase):
    def check(self, name, bucket):
        return pr_wait.Check(name, bucket, "https://ci/" + name, "")

    def test_a_required_check_not_yet_started_is_pending(self):
        state = pr_wait.CheckState({"lint": self.check("lint", "pass")}, {"lint", "test"})
        self.assertFalse(state.gate_done())
        self.assertEqual(state.bucket("test"), "pending")

    def test_without_required_checks_every_ci_check_gates_except_review_bots(self):
        checks = {"ci": self.check("ci", "fail"), "Greptile Review": self.check("Greptile Review", "pending"),
                  "CodeRabbit": self.check("CodeRabbit", "pending")}
        state = pr_wait.CheckState(checks, set())
        self.assertEqual(state.fail_lines(), ["check failed: ci https://ci/ci"])
        self.assertTrue(state.gate_done())
        self.assertFalse(state.all_done())  # Greptile's own check is still pending
        self.assertNotIn("CodeRabbit", state.watched)  # advisory bots are never waited on


@unittest.skipUnless(SUPPORTED, "pr_wait.py needs Python 3.11 or newer")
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
