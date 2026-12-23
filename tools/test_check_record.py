# pyright: standard
"""Exercise Check record rules in-process, with records as plain dicts."""

import importlib.machinery
import importlib.util
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "check_record", Path(__file__).with_name("check_record.py")
)
if SPEC is None or not isinstance(SPEC.loader, importlib.machinery.SourceFileLoader):
    raise ImportError("cannot load check_record.py")
check_record = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check_record)
import catalog  # noqa: E402  (tools/ is on the path, as check_record's own imports need)
from repo import MemoryTree  # noqa: E402

MATT = "https://github.com/mattpocock/skills"
OTHER = "https://github.com/example-org/agent-skills"
SHA = "c" * 40
NOW = datetime(2026, 11, 10, tzinfo=timezone.utc)


def doc(source_link, diff):
    return (
        "# Skill\n\nA skill.\n\n## Invocation\n\nExplicit.\n\n"
        "## Upstream\n\n### Sources\n\n"
        f"[source]({source_link})\n\n### Diff\n\n{diff}\n"
    )


def external(repo=MATT, baseline="a" * 40):
    return doc(
        repo + "/blob/main/skills/example/SKILL.md",
        f"[baseline]({repo}/commit/{baseline})",
    )


def influenced(repo=OTHER, pin="d" * 40, base=None):
    text = base or "# Skill\n\nA skill.\n\n## Invocation\n\nExplicit.\n"
    return (
        text
        + "\n## Influences\n\n"
        + f"- [loop]({repo}/blob/{pin}/skills/loop/SKILL.md): the loop.\n"
    )


def in_repo(source):
    return doc(f"../../skills/{source}/SKILL.md", "Compared with the working tree.")


class CheckRecord(unittest.TestCase):
    def setUp(self):
        self.docs = {"widget": external()}

    def adapted(self):
        return catalog.read(
            MemoryTree({f"docs/skills/{n}.md": t for n, t in self.docs.items()})
        ).tracked()

    def status(self, records, now=NOW):
        return check_record.status(self.adapted(), records, now)

    def record(self, records=None, url=MATT, now=NOW):
        return check_record.record(self.adapted(), records or {}, url, SHA, now)

    def test_without_a_record_the_check_is_due(self):
        status = self.status({})
        self.assertTrue(status["due"])
        self.assertEqual(
            status["upstreams"],
            [
                {
                    "url": MATT,
                    "due": True,
                    "checked_at": None,
                    "upstream_sha": None,
                    "skills": ["widget"],
                    "due_entries": [],
                    "reason": "no check recorded",
                }
            ],
        )
        self.assertEqual(status["skills"], ["widget"])

    def test_a_check_is_fresh_for_thirty_days(self):
        records = self.record()
        self.assertEqual(records[MATT]["checked_at"], NOW.isoformat())
        self.assertFalse(
            self.status(records, NOW + timedelta(days=29, hours=23))["due"]
        )
        old = self.status(records, NOW + timedelta(days=30))["upstreams"][0]
        self.assertEqual(
            (old["due"], old["reason"]), (True, "last checked 30 or more days ago")
        )

    def test_a_new_baseline_makes_only_that_entry_due(self):
        self.docs["council"] = influenced(MATT)
        records = self.record()
        self.docs["widget"] = external(baseline="b" * 40)
        upstream = self.status(records)["upstreams"][0]
        self.assertEqual(
            (upstream["due"], upstream["reason"]),
            (True, "entries changed since the last check"),
        )
        self.assertEqual(
            upstream["due_entries"],
            [
                {
                    "skill": "widget",
                    "kind": "upstream",
                    "source": "skills/example",
                    "reason": "baseline or pin changed since the check",
                }
            ],
        )

    def test_moving_baselines_and_pins_to_the_checked_commit_stays_fresh(self):
        self.docs["council"] = influenced(MATT)
        records = self.record()
        self.docs = {
            "widget": external(baseline=SHA),
            "council": influenced(MATT, pin=SHA),
        }
        self.assertFalse(self.status(records)["due"])

    def test_a_new_influence_is_due_even_when_pinned_to_the_checked_commit(self):
        records = self.record()
        self.docs["council"] = influenced(MATT, pin=SHA)
        self.assertEqual(
            self.status(records)["upstreams"][0]["due_entries"],
            [
                {
                    "skill": "council",
                    "kind": "influence",
                    "source": "skills/loop",
                    "reason": "not checked before",
                }
            ],
        )

    def test_records_in_the_older_format_are_ignored(self):
        records = self.record()
        old = dict(records[MATT], scope="hash")
        del old["entries"]
        self.assertTrue(self.status({MATT: old})["due"])

    def test_future_or_malformed_records_are_due(self):
        good = self.record()[MATT]
        for bad in [
            dict(good, checked_at=(NOW + timedelta(days=1)).isoformat()),
            dict(good, checked_at="2026-11-10T00:00:00"),
            dict(good, upstream_sha="short"),
            dict(good, checked_at="yesterday"),
            {k: v for k, v in good.items() if k != "entries"},
            dict(good, entries=[["too", "short"]]),
            "not a record",
        ]:
            with self.subTest(record=bad):
                self.assertTrue(self.status({MATT: bad})["due"])

    def test_each_upstream_has_its_own_record(self):
        self.docs["other-upstream"] = external(OTHER)
        records = self.record()
        status = self.status(records)
        self.assertTrue(status["due"])
        self.assertEqual(
            {u["url"]: u["due"] for u in status["upstreams"]},
            {MATT: False, OTHER: True},
        )
        self.assertFalse(self.status(self.record(records, OTHER))["due"])

    def test_in_repo_adaptations_are_listed_but_never_due(self):
        self.docs["variant"] = in_repo("widget")
        status = self.status(self.record())
        self.assertFalse(status["due"])
        self.assertEqual(status["in_repo"], ["variant"])
        self.assertEqual(status["skills"], ["variant", "widget"])

    def test_without_external_upstreams_nothing_is_due_or_recordable(self):
        self.docs = {"variant": in_repo("widget")}
        self.assertFalse(self.status({})["due"])
        with self.assertRaisesRegex(ValueError, "no skills are adapted"):
            self.record()

    def test_an_influence_makes_its_repository_due_and_recordable(self):
        self.docs["council"] = influenced()
        status = self.status(self.record())
        self.assertEqual(
            {u["url"]: (u["due"], u["skills"]) for u in status["upstreams"]},
            {MATT: (False, ["widget"]), OTHER: (True, ["council"])},
        )
        self.assertEqual(status["skills"], ["council", "widget"])
        self.assertFalse(self.status(self.record(self.record(), OTHER))["due"])

    def test_a_cited_file_makes_its_repository_due_and_its_pin_part_of_the_scope(self):
        cite = (
            "# Skill\n\nA skill after the [plan]({}/blob/{}/skills/loop/plan.md).\n\n"
            "## Invocation\n\nExplicit.\n"
        )
        self.docs = {"planner": cite.format(OTHER, "d" * 40)}
        self.assertEqual(
            [(u["url"], u["skills"]) for u in self.status({})["upstreams"]],
            [(OTHER, ["planner"])],
        )
        records = self.record(url=OTHER)
        self.assertFalse(self.status(records)["due"])
        self.docs = {"planner": cite.format(OTHER, "e" * 40)}
        self.assertTrue(self.status(records)["due"])

    def test_a_new_pin_invalidates_a_fresh_record(self):
        self.docs = {"council": influenced()}
        records = self.record(url=OTHER)
        self.docs["council"] = influenced(pin="e" * 40)
        self.assertTrue(self.status(records)["due"])

    def test_an_adaptation_with_influences_counts_once_per_repository(self):
        self.docs["widget"] = influenced(OTHER, base=external())
        status = self.status({})
        self.assertEqual(
            {u["url"]: u["skills"] for u in status["upstreams"]},
            {MATT: ["widget"], OTHER: ["widget"]},
        )

    def test_records_need_a_full_sha(self):
        with self.assertRaisesRegex(ValueError, "full upstream commit SHA"):
            check_record.record(self.adapted(), {}, MATT, "abc123", NOW)

    def test_recording_keeps_other_upstreams(self):
        records = self.record({OTHER: "kept"})
        self.assertEqual(records[OTHER], "kept")


if __name__ == "__main__":
    unittest.main()
