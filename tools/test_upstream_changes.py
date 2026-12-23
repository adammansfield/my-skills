# pyright: standard
"""Exercise the upstream change report in-process, with upstream commits as in-memory
trees."""

import importlib.machinery
import importlib.util
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "upstream_changes", Path(__file__).with_name("upstream_changes.py")
)
if SPEC is None or not isinstance(SPEC.loader, importlib.machinery.SourceFileLoader):
    raise ImportError("cannot load upstream_changes.py")
changes = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(changes)
import catalog  # noqa: E402  (tools/ is on the path, as the module's callers need)
from repo import MemoryTree  # noqa: E402

MATT = "https://github.com/mattpocock/skills"
OTHER = "https://github.com/example-org/agent-skills"
BASE, MIDDLE, TARGET = "1" * 40, "2" * 40, "3" * 40
SOURCE, LOOP, PLAYBOOK = (
    "skills/example",
    "skills/loop",
    "skills/example/playbooks/plan.md",
)


def doc(upstream=None, influences=(), cited=()):
    text = "# Skill\n\nA skill.\n\n## Invocation\n\nExplicit.\n"
    for path, pin in cited:
        text += f"\nSee the [playbook]({MATT}/blob/{pin}/{path}).\n"
    if upstream:
        text += (
            "\n## Upstream\n\n### Sources\n\n"
            f"[source]({MATT}/blob/main/{SOURCE}/SKILL.md)\n\n### Diff\n\n"
            f"[baseline]({MATT}/commit/{upstream})\n"
        )
    if influences:
        text += "\n## Influences\n\n" + "".join(
            f"- [loop]({repo}/blob/{pin}/{LOOP}/SKILL.md): the loop.\n"
            for repo, pin in influences
        )
    return text


class History:
    """Upstream history as a list of (sha, message, touched paths), oldest first."""

    def __init__(self, log, last_check=None):
        self.log, self.last_check = log, last_check

    def commits(self, base, target, path):
        shas = [sha for sha, _, _ in self.log]
        between = self.log[shas.index(base) + 1 : shas.index(target) + 1]
        return [
            (sha, message)
            for sha, message, touched in reversed(between)
            if any(t == path or t.startswith(path + "/") for t in touched)
        ]

    def new_since_last_check(self, target):
        if self.last_check is None:
            return None
        shas = [sha for sha, _, _ in self.log]
        return set(shas[shas.index(self.last_check) + 1 : shas.index(target) + 1])


class Report(unittest.TestCase):
    def setUp(self):
        self.trees = {
            BASE: {
                SOURCE + "/SKILL.md": "Steps.\n",
                SOURCE + "/scripts/run.py": "run()\n",
                PLAYBOOK: "Plan.\n",
                LOOP + "/SKILL.md": "Loop.\n",
                "README.md": "Readme.\n",
            },
        }
        self.trees[MIDDLE] = dict(self.trees[BASE], **{"README.md": "Readme v2.\n"})
        self.trees[TARGET] = dict(
            self.trees[MIDDLE], **{SOURCE + "/scripts/run.py": "run(twice=True)\n"}
        )
        self.history = History(
            [
                (BASE, "Start", ["README.md"]),
                (MIDDLE, "Docs\n\nOnly the readme.", ["README.md"]),
                (
                    TARGET,
                    "Run twice\n\nThe script missed retries.",
                    [SOURCE + "/scripts/run.py"],
                ),
            ],
            last_check=MIDDLE,
        )
        self.docs = {"widget": doc(upstream=BASE)}

    def report(self, url=MATT, target=TARGET):
        selected = catalog.read(
            MemoryTree({f"docs/skills/{n}.md": t for n, t in self.docs.items()})
        ).tracked()
        return changes.compare(
            selected,
            url,
            target,
            lambda commit: MemoryTree(self.trees[commit]),
            self.history,
        )

    def test_a_change_anywhere_in_the_upstream_folder_is_reported_with_its_commits(
        self,
    ):
        report = self.report()
        self.assertTrue(report["changed"])
        [source] = report["sources"]
        self.assertEqual(
            (source["kind"], source["path"], source["base"], source["skills"]),
            ("upstream", SOURCE, BASE, ["widget"]),
        )
        self.assertEqual(
            [(f["path"], f["status"]) for f in source["files"]],
            [(SOURCE + "/scripts/run.py", "modified")],
        )
        self.assertIn("-run()\n+run(twice=True)\n", source["files"][0]["patch"])
        self.assertEqual(
            source["commits"], [{"sha": TARGET, "subject": "Run twice", "new": True}]
        )
        self.assertEqual(
            report["messages"], {TARGET: "Run twice\n\nThe script missed retries."}
        )

    def test_a_newer_target_that_touches_nothing_drawn_on_is_no_change(self):
        report = self.report(target=MIDDLE)
        self.assertFalse(report["changed"])
        self.assertEqual(report["sources"][0]["commits"], [])
        self.assertEqual(report["messages"], {})

    def test_commits_before_the_last_check_are_marked_seen_and_unknown_without_a_check(
        self,
    ):
        self.history.last_check = TARGET
        self.assertEqual(self.report()["sources"][0]["commits"][0]["new"], False)
        self.history.last_check = None
        self.assertIsNone(self.report()["sources"][0]["commits"][0]["new"])

    def test_skills_drawing_on_one_source_at_one_commit_share_an_entry(self):
        self.docs = {
            "council": doc(influences=[(MATT, BASE)]),
            "review": doc(influences=[(MATT, BASE)]),
            "older": doc(influences=[(MATT, MIDDLE)]),
            "elsewhere": doc(influences=[(OTHER, BASE)]),
        }
        self.trees[TARGET][LOOP + "/SKILL.md"] = "Loop with a limit.\n"
        self.history.log[-1][2].append(LOOP + "/SKILL.md")
        report = self.report()
        self.assertEqual(
            [(s["kind"], s["base"], s["skills"]) for s in report["sources"]],
            [
                ("influence", BASE, ["council", "review"]),
                ("influence", MIDDLE, ["older"]),
            ],
        )

    def test_a_cited_file_is_compared_on_its_own(self):
        self.docs = {"planner": doc(cited=[(PLAYBOOK, BASE)])}
        self.assertFalse(self.report()["changed"])
        self.trees[TARGET][PLAYBOOK] = "Plan, then act.\n"
        self.history.log[-1][2].append(PLAYBOOK)
        [source] = self.report()["sources"]
        self.assertEqual(
            (source["kind"], source["path"], source["changed"]),
            ("cited", PLAYBOOK, True),
        )
        self.assertEqual([f["path"] for f in source["files"]], [PLAYBOOK])

    def test_added_deleted_renamed_and_binary_files_are_named(self):
        target = self.trees[TARGET]
        del target[SOURCE + "/scripts/run.py"]
        target[SOURCE + "/scripts/start.py"] = "run()\n"
        target[SOURCE + "/references/new.md"] = "New.\n"
        del target[PLAYBOOK]

        class Binary(MemoryTree):
            def read(self, path):
                if path.endswith(".png"):
                    raise UnicodeDecodeError(
                        "utf-8", self.files[path].encode(), 0, 1, "invalid start byte"
                    )
                return super().read(path)

        self.trees[BASE][SOURCE + "/logo.png"], target[SOURCE + "/logo.png"] = (
            "old",
            "new",
        )
        files = changes.changed_files(Binary(self.trees[BASE]), Binary(target), SOURCE)
        self.assertEqual(
            [(f["path"], f["status"], f.get("from")) for f in files],
            [
                (SOURCE + "/logo.png", "modified", None),
                (SOURCE + "/playbooks/plan.md", "deleted", None),
                (SOURCE + "/references/new.md", "added", None),
                (SOURCE + "/scripts/start.py", "renamed", SOURCE + "/scripts/run.py"),
            ],
        )
        self.assertIsNone(files[0]["patch"])
        self.assertTrue(files[0]["binary"])

    def test_long_patches_are_cut_off_and_marked(self):
        self.trees[TARGET][SOURCE + "/SKILL.md"] = "".join(
            f"Line {n}.\n" for n in range(1000)
        )
        self.history.log[-1][2].append(SOURCE + "/SKILL.md")
        files = self.report()["sources"][0]["files"]
        long = next(f for f in files if f["path"] == SOURCE + "/SKILL.md")
        self.assertTrue(long["truncated"])
        self.assertEqual(long["patch"].count("\n"), changes.MAX_PATCH_LINES)
        wide = changes._change(
            "wide.md", "added", None, "x" * (changes.MAX_PATCH_BYTES * 2) + "\n"
        )
        self.assertTrue(wide["truncated"])
        self.assertLessEqual(len(wide["patch"].encode()), changes.MAX_PATCH_BYTES)

    def test_a_missing_pin_names_the_source(self):
        self.docs = {"council": doc(influences=[(MATT, "a" * 40)])}
        with self.assertRaisesRegex(ValueError, "pin a{40} of skills/loop"):
            changes.compare(
                catalog.read(
                    MemoryTree({"docs/skills/council.md": self.docs["council"]})
                ).tracked(),
                MATT,
                TARGET,
                self.at,
                self.history,
            )

    def at(self, commit):
        if commit not in self.trees:
            raise ValueError("unknown commit " + commit)
        return MemoryTree(self.trees[commit])


if __name__ == "__main__":
    unittest.main()
