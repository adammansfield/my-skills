# pyright: standard
"""Exercise the metadata guardrail and its staged-file behavior using only stdlib."""

from __future__ import annotations

import importlib.machinery
import importlib.util
import io
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).with_name("check_skills.py")
SPEC = importlib.util.spec_from_file_location("check_skills", SCRIPT)
if SPEC is None or not isinstance(SPEC.loader, importlib.machinery.SourceFileLoader):
    raise ImportError("cannot load check_skills.py")
checker = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(checker)
snapshots = checker.upstream_snapshots

SKILL = """---
name: example
description: Use when the user requests "example".
---

Example instructions.
"""
UI = """interface:
  display_name: "Example"
  short_description: "An example skill for metadata validation"
policy:
  allow_implicit_invocation: true
"""
DOC = """# Example

An example skill.

## Invocation

Use the example trigger.
"""
README = "| Build | `example` | An example skill. | |\n"
README_ADAPTED = "| Build | `example` | An example skill. | [`example`][e] |\n\n[e]: https://github.com/mattpocock/skills/blob/main/example/SKILL.md\n"
UPSTREAM = """
## Upstream

### Sources

[example](https://github.com/mattpocock/skills/blob/main/example/SKILL.md).

### Diff

[baseline](https://github.com/mattpocock/skills/commit/{})
""".format("a" * 40)


IN_REPO = """
## Upstream

### Sources

[{0}](../../skills/{0}/SKILL.md).

### Diff

Compared with the working tree.
"""


class Unreadable(snapshots.repo.MemoryTree):
    """A tree in which one file is not valid UTF-8."""

    def __init__(self, files, unreadable):
        super().__init__(files)
        self.unreadable = unreadable

    def read(self, path):
        if path == self.unreadable:
            raise UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid start byte")
        return super().read(path)


CLAUDE_LINK = ".claude/skills: must be a symlink to ../.agents/skills"


class MetadataChecks(unittest.TestCase):
    def setUp(self):
        self.files = {
            "skills/example/SKILL.md": SKILL,
            "skills/example/agents/openai.yaml": UI,
            "docs/skills/example.md": DOC,
            "README.md": README,
        }
        self.links = {}

    def check(self):
        return checker.check(snapshots.repo.MemoryTree(self.files, self.links))

    def edit(self, path, old, new):
        self.files[path] = self.files[path].replace(old, new)

    def internal_skill(self):
        self.files.update(
            {
                ".agents/skills/example/SKILL.md": SKILL,
                ".agents/skills/example/agents/openai.yaml": UI,
            }
        )
        self.links[".claude/skills"] = "../.agents/skills"

    def test_valid_model_callable_skill(self):
        self.assertEqual(self.check(), [])

    def test_original_and_upstream_docs_are_valid(self):
        for text, readme in [(DOC, README), (DOC + UPSTREAM, README_ADAPTED)]:
            with self.subTest(text=text):
                self.files["docs/skills/example.md"] = text
                self.files["README.md"] = readme
                self.assertEqual(self.check(), [])

    def add_in_repo_adaptation(self, name, source):
        self.files.update(
            {
                f"skills/{name}/SKILL.md": SKILL.replace("example", name),
                f"skills/{name}/agents/openai.yaml": UI,
                f"docs/skills/{name}.md": DOC + IN_REPO.format(source),
            }
        )
        self.files["README.md"] += f"| Build | `{name}` | Adapted. | `{source}` |\n"

    def refresh_in_repo_snapshots(self):
        tree = snapshots.repo.MemoryTree(self.files)
        names = [
            d.name
            for d in snapshots.catalog.read(tree).adaptations()
            if d.upstream.in_repo
        ]
        pending, _ = snapshots.refresh(
            tree, None, names
        )  # In-repo sources need no upstream.
        self.files.update(pending)

    def test_in_repo_snapshots_must_match_their_sources(self):
        self.add_in_repo_adaptation("variant", "example")
        self.assertIn(
            "docs/skills/variant.md: stale in-repo Diff snapshot", self.check()[0]
        )
        self.refresh_in_repo_snapshots()
        self.assertEqual(self.check(), [])
        self.edit(
            "skills/example/SKILL.md", "Example instructions.", "Changed instructions."
        )
        self.assertIn(
            "docs/skills/variant.md: stale in-repo Diff snapshot", self.check()[0]
        )

    def test_in_repo_cycles_are_reported(self):
        self.add_in_repo_adaptation("variant", "variant")
        self.assertEqual(len(self.check()), 1)
        self.assertIn(
            "docs/skills/variant.md: in-repo adaptation cycle", self.check()[0]
        )

    def test_broken_doc_does_not_hide_other_stale_in_repo_snapshots(self):
        self.add_in_repo_adaptation("variant", "example")
        self.files["docs/skills/example.md"] = (
            DOC + "\n## Upstream\n\n### Notes\n\nUntracked.\n"
        )
        errors = self.check()
        self.assertEqual(len(errors), 2, errors)
        self.assertIn("docs/skills/example.md:", errors[0])
        self.assertIn("docs/skills/variant.md: stale in-repo Diff snapshot", errors[1])

    def test_in_repo_adaptation_missing_a_local_file_names_its_doc(self):
        self.add_in_repo_adaptation("variant", "example")
        self.refresh_in_repo_snapshots()
        del self.files["skills/variant/agents/openai.yaml"]
        errors = self.check()
        self.assertTrue(errors)
        self.assertFalse([e for e in errors if e.startswith("docs/skills:")], errors)
        self.assertIn(
            "docs/skills/variant.md: missing local file "
            "skills/variant/agents/openai.yaml",
            errors,
        )

    def test_unreadable_files_are_reported_not_raised(self):
        self.internal_skill()
        for path in (
            "README.md",
            ".agents/skills/example/SKILL.md",
            "skills/example/SKILL.md",
            "docs/skills/example.md",
        ):
            with self.subTest(path=path):
                tree = Unreadable(self.files, path)
                tree.links = self.links
                errors = checker.check(tree)
                self.assertTrue(
                    [e for e in errors if e.startswith(path + ": ") and "utf-8" in e],
                    errors,
                )

    def test_internal_skill_without_frontmatter_is_reported_once(self):
        self.internal_skill()
        self.files[".agents/skills/example/SKILL.md"] = "No frontmatter.\n"
        self.assertEqual(
            self.check(),
            [".agents/skills/example/SKILL.md: missing YAML frontmatter delimiters"],
        )

    def test_doc_contract_errors_name_the_doc(self):
        # The full contract is covered by test_intent_docs; this checks the checker
        # reports it.
        self.files["docs/skills/example.md"] = (
            DOC + "\n## Upstream\n\n### Notes\n\nUntracked.\n"
        )
        errors = self.check()
        self.assertIn("docs/skills/example.md:", errors[0])
        self.assertIn("### Sources", errors[0])

    def test_each_skill_has_one_intent_doc(self):
        del self.files["docs/skills/example.md"]
        self.assertIn(
            "skills/example/SKILL.md: missing intent doc docs/skills/example.md",
            self.check()[0],
        )
        self.files["docs/skills/example.md"] = DOC
        self.files["docs/skills/stray.md"] = DOC
        self.assertIn(
            "docs/skills/stray.md: no skill at skills/stray/SKILL.md", self.check()[0]
        )

    def test_each_skill_has_a_readme_row(self):
        for readme in [
            "| Build | `other` | Another skill. | |\n",
            "- `example`: a bullet, not a row.\n",
            "| `example` | No stage column. | |\n",
            "| Build | `other` | Calls `example`. | `example` |\n",
        ]:
            with self.subTest(readme=readme):
                self.files["README.md"] = readme
                self.assertIn(
                    "skills/example/SKILL.md: README.md must list `example` in the "
                    "Skill column of a table row",
                    self.check()[0],
                )

    def test_readme_rows_follow_stage_order_then_name(self):
        for name in ("other", "third"):
            self.files.update(
                {
                    f"skills/{name}/SKILL.md": SKILL.replace("example", name),
                    f"skills/{name}/agents/openai.yaml": UI,
                    f"docs/skills/{name}.md": DOC,
                }
            )
        header = (
            "| Stage | Skill | Description | Builds on |\n| --- | --- | --- | --- |\n"
        )
        self.files["README.md"] = (
            header
            + "| Design | `third` | Three. | |\n"
            + "| Build | `example` | One. | |\n"
            + "| Build | `other` | Two. | |\n"
        )
        self.assertEqual(self.check(), [])
        self.files["README.md"] = (
            header
            + "| Integrate | `third` | Three. | |\n"
            + "| Wrap up | `example` | One. | |\n"
            + "| End to end | `other` | Two. | |\n"
        )
        self.assertEqual(self.check(), [])
        cases = {
            (
                "| Design | `third` | Three. | |\n"
                "| Build | `other` | Two. | |\n"
                "| Build | `example` | One. | |\n"
            ): "README.md: `example` must come before `other` in stage Build",
            (
                "| Build | `example` | One. | |\n"
                "| Design | `third` | Three. | |\n"
                "| Build | `other` | Two. | |\n"
            ): "README.md: stage Design row `third` must come before stage Build",
            (
                "| Integrate | `example` | One. | |\n"
                "| End to end | `third` | Three. | |\n"
                "| Integrate | `other` | Two. | |\n"
            ): (
                "README.md: stage Integrate row `other` must come before stage "
                "End to end"
            ),
            (
                "| Design | `third` | Three. | |\n"
                "| Build | `example` | One. | |\n"
                "| Planning | `other` | Two. | |\n"
            ): (
                "README.md: `other` has stage 'Planning'; use one of: Understand, "
                "Design, Build, Review, Integrate, Wrap up, End to end, Support"
            ),
        }
        for rows, error in cases.items():
            with self.subTest(rows=rows):
                self.files["README.md"] = header + rows
                self.assertEqual(self.check(), [error])

    def test_linked_skill_must_point_at_its_skill_file(self):
        url = "https://github.com/owner/repo/blob/main/skills/example/SKILL.md"
        wrong = (
            "README.md: `example` must link "
            "https://github.com/OWNER/REPO/blob/BRANCH/skills/example/SKILL.md in the "
            "Skill column"
        )
        cases = [
            (f"| Build | [`example`]({url}) | One. | |\n", []),
            (
                f"| Build | [`example`][example] | One. | |\n\n[example]: {url}\n",
                [],
            ),
            (
                "| Build | [`example`]({}) | One. | |\n".format(
                    url.replace("example", "other")
                ),
                [wrong],
            ),
            ("| Build | [`example`](../skills/example/SKILL.md) | One. | |\n", [wrong]),
            ("| Build | [`example`][example] | One. | |\n", [wrong]),
        ]
        for readme, errors in cases:
            with self.subTest(readme=readme):
                self.files["README.md"] = readme
                self.assertEqual(self.check(), errors)

    def test_readme_rows_must_name_skills(self):
        self.files["README.md"] = README + "| Build | `gone` | Removed. | |\n"
        self.assertEqual(
            self.check(),
            ["README.md: `gone` has a table row but no skill at skills/gone/SKILL.md"],
        )

    def test_builds_on_must_match_the_intent_doc(self):
        upstream = "https://github.com/mattpocock/skills/blob/main/example/SKILL.md"
        other = "https://github.com/mattpocock/skills/blob/main/other/SKILL.md"
        missing = (
            f"README.md: `example` must link only its upstream {upstream}, unmarked, "
            "in Builds on"
        )
        cases = [
            (DOC, "| Build | `example` | One. | |\n", []),
            (
                DOC,
                "| Build | `example` | One. | `other` |\n",
                [
                    (
                        "README.md: `example` has no upstream or influences, so leave "
                        "Builds on empty"
                    )
                ],
            ),
            (
                DOC + UPSTREAM,
                f"| Build | `example` | One. | Matt's [`example`]({upstream}) |\n",
                [],
            ),
            (
                DOC + UPSTREAM,
                (
                    "| Build | `example` | One. | Matt's [`example`][e] |\n\n"
                    f"[e]: {upstream}\n"
                ),
                [],
            ),
            (DOC + UPSTREAM, "| Build | `example` | One. | |\n", [missing]),
            (
                DOC + UPSTREAM,
                f"| Build | `example` | One. | Matt's [`other`]({other}) |\n",
                [missing],
            ),
            (
                DOC + UPSTREAM,
                f"| Build | `example` | One. | [a]({upstream}), [b]({other}) |\n",
                [missing],
            ),
            (
                DOC + UPSTREAM,
                (
                    f"| Build | `example` | One. | Matt's [`example`]({upstream}) "
                    "(influence) |\n"
                ),
                [missing],
            ),
        ]
        for doc, readme, errors in cases:
            with self.subTest(readme=readme):
                self.files["docs/skills/example.md"] = doc
                self.files["README.md"] = readme
                self.assertEqual(self.check(), errors)

    def test_builds_on_names_the_first_influence(self):
        first = "https://github.com/t3dotgg/tstack/blob/main/skills/loop/SKILL.md"
        second = "https://github.com/mattpocock/skills/blob/main/skills/grill/SKILL.md"
        influences = (
            "\n## Influences\n\n"
            "- [loop](https://github.com/t3dotgg/tstack/blob/{0}/skills/loop/"
            "SKILL.md): the round limit.\n"
            "- [grill](https://github.com/mattpocock/skills/blob/{0}/skills/grill/"
            "SKILL.md): the questions.\n"
        ).format("b" * 40)
        missing = (
            "README.md: `example` must link only its first influence "
            "https://github.com/t3dotgg/tstack/blob/main/skills/loop/SKILL.md, "
            "marked (influence), in Builds on"
        )
        cases = [
            (
                (
                    f"| Build | `example` | One. | Theo's [`loop`]({first}) "
                    "(influence) |\n"
                ),
                [],
            ),
            (
                (
                    "| Build | `example` | One. | Theo's [`loop`][l] (influence) |\n\n"
                    f"[l]: {first}\n"
                ),
                [],
            ),
            (
                f"| Build | `example` | One. | Theo's [`loop`]({first}) |\n",
                [missing],
            ),
            ("| Build | `example` | One. | |\n", [missing]),
            (
                (
                    f"| Build | `example` | One. | Matt's [`grill`]({second}) "
                    "(influence) |\n"
                ),
                [missing],
            ),
            (
                (
                    f"| Build | `example` | One. | [a]({first}), [b]({second}) "
                    "(influence) |\n"
                ),
                [missing],
            ),
        ]
        self.files["docs/skills/example.md"] = DOC + influences
        for readme, errors in cases:
            with self.subTest(readme=readme):
                self.files["README.md"] = readme
                self.assertEqual(self.check(), errors)

    def test_in_repo_builds_on_names_the_source_skill(self):
        self.add_in_repo_adaptation("variant", "example")
        self.refresh_in_repo_snapshots()
        self.edit("README.md", "| `example` |\n", "| |\n")
        self.assertEqual(
            self.check(), ["README.md: `variant` must give `example` as Builds on"]
        )

    def test_quoted_description_must_match_skill(self):
        quoted = DOC.replace(
            "Use the example trigger.",
            'Use the description `Use when the user requests "example".`',
        )
        self.files["docs/skills/example.md"] = quoted
        self.assertEqual(self.check(), [])
        self.files["docs/skills/example.md"] = quoted.replace("requests", "asks for")
        self.assertIn(
            "docs/skills/example.md: ## Invocation quotes a description that differs "
            "from skills/example/SKILL.md",
            self.check()[0],
        )
        self.files["docs/skills/example.md"] = DOC.replace(
            "Use the example trigger.", "Keep the short description `brief`."
        )
        self.assertEqual(self.check(), [])

    def test_nested_skill_files_are_reported_not_dropped(self):
        self.files["skills/extra/example/SKILL.md"] = "broken"
        self.assertIn(
            "skills/extra/example/SKILL.md: skills must be at skills/NAME/SKILL.md",
            self.check()[0],
        )

    def test_only_misplaced_skills_are_reported_as_misplaced(self):
        self.files = {"skills/extra/example/SKILL.md": SKILL}
        self.assertEqual(
            self.check(),
            ["skills/extra/example/SKILL.md: skills must be at skills/NAME/SKILL.md"],
        )
        self.assertEqual(
            checker.check(snapshots.repo.MemoryTree({"README.md": README})),
            ["no skills found"],
        )

    def test_explicit_only_requires_matching_host_policies(self):
        self.edit(
            "skills/example/SKILL.md",
            "name: example",
            "name: example\ndisable-model-invocation: true",
        )
        self.assertIn("opposite", self.check()[0])
        self.edit("skills/example/agents/openai.yaml", "true", "false")
        self.assertEqual(self.check(), [])

    def test_name_must_match_directory(self):
        self.edit("skills/example/SKILL.md", "name: example", "name: wrong-name")
        self.assertIn("name must match", self.check()[0])

    def test_quoted_boolean_is_not_boolean(self):
        self.edit("skills/example/agents/openai.yaml", "true", '"true"')
        self.assertIn("opposite", self.check()[0])

    def test_missing_ui_is_reported(self):
        del self.files["skills/example/agents/openai.yaml"]
        self.assertTrue(self.check())

    def test_short_description_length_is_checked(self):
        self.edit(
            "skills/example/agents/openai.yaml",
            "An example skill for metadata validation",
            "Too short",
        )
        # The en dash matches the checker's message.
        self.assertIn("25–64", self.check()[0])  # noqa: RUF001

    def test_duplicate_metadata_is_rejected(self):
        self.files["skills/example/agents/openai.yaml"] += (
            "policy:\n  allow_implicit_invocation: false\n"
        )
        self.assertIn("duplicate key", self.check()[0])

    def test_repository_maintenance_skills_are_checked(self):
        self.internal_skill()
        self.edit(".agents/skills/example/agents/openai.yaml", "true", "false")
        self.assertIn("opposite", self.check()[0])

    def test_internal_skills_reach_claude_through_the_link(self):
        self.internal_skill()
        self.assertEqual(self.check(), [])

    def test_internal_skills_require_the_claude_link(self):
        self.internal_skill()
        for target in (None, "../.agents/skills/example", ".agents/skills"):
            with self.subTest(target=target):
                self.links = {} if target is None else {".claude/skills": target}
                errors = self.check()
                self.assertEqual(len(errors), 1, errors)
                self.assertTrue(errors[0].startswith(CLAUDE_LINK), errors)

    def test_claude_link_is_optional_without_internal_skills(self):
        self.assertEqual(self.check(), [])

    def test_claude_skills_folder_is_rejected(self):
        for internal in (False, True):
            with self.subTest(internal=internal):
                self.setUp()
                if internal:
                    self.internal_skill()
                self.links = {}
                self.files[".claude/skills/example/SKILL.md"] = SKILL
                errors = self.check()
                self.assertEqual(len(errors), 1, errors)
                self.assertTrue(errors[0].startswith(CLAUDE_LINK), errors)


class Hook(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.skill = self.root / "skills/example/SKILL.md"
        (self.skill.parent / "agents").mkdir(parents=True)
        self.skill.write_text(SKILL, encoding="utf-8")
        (self.skill.parent / "agents/openai.yaml").write_text(UI, encoding="utf-8")
        (self.root / "docs/skills").mkdir(parents=True)
        (self.root / "docs/skills/example.md").write_text(DOC, encoding="utf-8")
        (self.root / "README.md").write_text(README, encoding="utf-8")
        self.git("init", "-q")

    def git(self, *args):
        return subprocess.check_output(
            ["git", "-C", str(self.root), *args],  # noqa: S607 - Git from PATH, as in repo
            stderr=subprocess.STDOUT,
        )

    def test_hook_blocks_invalid_commit(self):
        # A real commit exercises interpreter selection and nonzero propagation.
        tools = self.root / "tools"
        tools.mkdir()
        for module in SCRIPT.parent.glob("*.py"):
            if not module.name.startswith("test_"):
                (tools / module.name).write_bytes(module.read_bytes())
        test = tools / "test_gate.py"
        test.write_text(
            "import unittest\n\nclass Gate(unittest.TestCase):\n"
            "    def test_gate(self):\n        self.fail('test gate failed')\n"
        )
        hook = self.root / ".githooks/pre-commit"
        hook.parent.mkdir()
        hook.write_bytes(
            (Path(__file__).resolve().parents[1] / ".githooks/pre-commit").read_bytes()
        )
        hook.chmod(0o755)
        self.git("config", "core.hooksPath", ".githooks")
        self.git("config", "user.name", "Metadata Test")
        self.git("config", "user.email", "test@example.invalid")
        self.skill.write_text(SKILL.replace("name: example", "name: wrong-name"))
        self.git("add", ".")
        with self.assertRaises(subprocess.CalledProcessError) as failed:
            self.git("commit", "-qm", "Should be blocked")
        self.assertIn(b"name must match", failed.exception.output)
        self.skill.write_text(SKILL)
        self.git("add", ".")
        with self.assertRaises(subprocess.CalledProcessError) as failed:
            self.git("commit", "-qm", "Should fail tests")
        self.assertIn(b"test gate failed", failed.exception.output)
        test.write_text(
            test.read_text().replace(
                "self.fail('test gate failed')", "self.assertTrue(True)"
            )
        )
        self.git("add", ".")
        self.git("commit", "-qm", "Valid metadata")

        # Unstaged tooling edits do not trigger tests for a skill-only commit.
        test.write_text(
            test.read_text().replace(
                "self.assertTrue(True)", "self.fail('test gate failed')"
            )
        )
        self.skill.write_text(
            SKILL.replace("Example instructions.", "Updated example instructions.")
        )
        self.git("add", "skills/example/SKILL.md")
        output = self.git("commit", "-qm", "Skill-only change")
        self.assertIn(b"Python tests skipped", output)
        self.git("add", "tools/test_gate.py")
        with self.assertRaises(subprocess.CalledProcessError) as failed:
            self.git("commit", "-qm", "Staged failing test")
        self.assertIn(b"test gate failed", failed.exception.output)

    def test_hook_tests_do_not_inherit_the_commits_git_environment(self):
        # `git commit -a` points hooks at a temporary index; tests that run Git must not
        # write into it.
        tools = self.root / "tools"
        tools.mkdir()
        for module in SCRIPT.parent.glob("*.py"):
            if not module.name.startswith("test_"):
                (tools / module.name).write_bytes(module.read_bytes())
        (tools / "test_env.py").write_text(
            "import os\nimport unittest\n\nclass Env(unittest.TestCase):\n"
            "    def test_no_git_environment(self):\n"
            "        self.assertEqual(\n"
            "            [k for k in os.environ if k.startswith('GIT_')], []\n"
            "        )\n"
        )
        hook = self.root / ".githooks/pre-commit"
        hook.parent.mkdir()
        hook.write_bytes(
            (Path(__file__).resolve().parents[1] / ".githooks/pre-commit").read_bytes()
        )
        hook.chmod(0o755)
        self.git("config", "core.hooksPath", ".githooks")
        self.git("config", "user.name", "Metadata Test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("add", ".")
        self.git("commit", "-qm", "Initial")
        (tools / "test_env.py").write_text((tools / "test_env.py").read_text() + "\n")
        self.git("commit", "-aqm", "Commit all")

    def test_staged_mode_checks_the_index_not_working_files(self):
        script = SCRIPT

        def run(*args):
            return subprocess.run(
                [sys.executable, str(script), *args],
                cwd=self.root,
                capture_output=True,
                text=True,
                check=False,
            )

        self.skill.write_text(SKILL.replace("name: example", "name: wrong-name"))
        self.git("add", ".")
        self.skill.write_text(SKILL)
        self.assertEqual(run().returncode, 0)
        staged = run("--staged")
        self.assertEqual(staged.returncode, 1)
        self.assertIn("name must match", staged.stderr)

    def test_staged_hook_changes_deletions_and_moves_run_the_whole_python_suite(self):
        tool = self.root / "tools/example.py"
        hook = self.root / ".githooks/pre-commit"
        for path in (tool, hook):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("example\n")
        (self.root / "tools/test_example.py").write_text("import example\n")
        self.git("add", ".")
        self.assertIsNone(checker.staged_python_tests(self.root))
        self.git(
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.invalid",
            "-c",
            "core.hooksPath=/dev/null",
            "commit",
            "-qm",
            "Fixture",
        )
        self.assertEqual(checker.staged_python_tests(self.root), [])
        tool.write_text("changed = 1\n")
        self.git("add", "tools/example.py")
        self.assertEqual(checker.staged_python_tests(self.root), ["test_example"])
        self.git("mv", "tools/example.py", "example.py")
        self.assertIsNone(checker.staged_python_tests(self.root))
        self.git("mv", "example.py", "tools/example.py")
        self.git("reset", "-q")
        self.assertEqual(checker.staged_python_tests(self.root), [])
        hook.unlink()
        self.git("add", "-u")
        self.assertIsNone(checker.staged_python_tests(self.root))

    def write_python(self, files):
        for path, source in files.items():
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.root / path).write_text(source)

    def python_tests_for(self, *staged):
        with mock.patch.object(checker, "git_list", return_value=list(staged)):
            return checker.staged_python_tests(self.root)

    def test_a_staged_module_runs_the_tests_of_everything_that_imports_it(self):
        self.write_python(
            {
                "tools/base.py": "X = 1\n",
                "tools/middle.py": "import base\n",
                "tools/top.py": "from middle import thing\n",
                "tools/other.py": "import json\n",
                "tools/test_base.py": "import base\n",
                "tools/test_top.py": "import top\n",
                "tools/test_other.py": "import other\n",
                # Imports anywhere count, such as under TYPE_CHECKING.
                "tools/test_typed.py": "if False:\n    import middle\n",
            }
        )
        self.assertEqual(self.python_tests_for(), [])
        self.assertEqual(self.python_tests_for("README.md", "package.json"), [])
        self.assertEqual(
            self.python_tests_for("tools/base.py"),
            ["test_base", "test_top", "test_typed"],
        )
        self.assertEqual(self.python_tests_for("tools/other.py"), ["test_other"])

    def test_tests_named_for_a_module_or_its_skill_run_for_it(self):
        self.write_python(
            {
                "tools/catalog.py": "X = 1\n",
                "tools/test_catalog.py": "SCRIPT = 'catalog.py'\n",
                "skills/babysit-pr/scripts/pr_wait.py": "import catalog\n",
                "tools/test_pr_wait.py": "SCRIPT = 'pr_wait.py'\n",
                ".agents/skills/report-skill-usage/scripts/skill_usage.py": "X = 1\n",
                ".agents/skills/evaluate-skill/scripts/evidence.py": (
                    "import skill_usage\n"
                ),
                ".agents/skills/evaluate-skill/scripts/freeze.py": "X = 1\n",
                "tools/test_skill_usage.py": "X = 1\n",
                "tools/test_evaluate_skill.py": "from test_skill_usage import X\n",
            }
        )
        self.assertEqual(
            self.python_tests_for("skills/babysit-pr/scripts/pr_wait.py"),
            ["test_pr_wait"],
        )
        self.assertEqual(
            self.python_tests_for("tools/catalog.py"), ["test_catalog", "test_pr_wait"]
        )
        self.assertEqual(
            self.python_tests_for(".agents/skills/evaluate-skill/scripts/freeze.py"),
            ["test_evaluate_skill"],
        )
        self.assertEqual(
            self.python_tests_for(
                ".agents/skills/report-skill-usage/scripts/skill_usage.py"
            ),
            ["test_evaluate_skill", "test_skill_usage"],
        )
        self.assertEqual(
            self.python_tests_for("tools/test_skill_usage.py"),
            ["test_evaluate_skill", "test_skill_usage"],
        )

    def test_staged_changes_the_graph_cannot_trace_run_the_whole_python_suite(self):
        self.write_python(
            {
                "tools/tested.py": "X = 1\n",
                "tools/test_tested.py": "import tested\n",
                "tools/untested.py": "X = 1\n",
                "tools/notes.json": "{}\n",
                "docs/example.py": "X = 1\n",
            }
        )
        for staged in (
            "tools/untested.py",
            "tools/notes.json",
            "tools/deleted.py",
            "docs/example.py",
            ".githooks/pre-commit",
        ):
            with self.subTest(staged=staged):
                self.assertIsNone(self.python_tests_for("tools/tested.py", staged))
        for broken in ("def broken(:\n", "from . import tested\n"):
            with self.subTest(broken=broken):
                (self.root / "tools/untested.py").write_text(broken)
                self.assertIsNone(self.python_tests_for("tools/tested.py"))

    def test_staged_script_tests_are_those_of_the_skills_whose_typescript_changed(self):
        for skill in ("example", "other"):
            (self.root / "skills" / skill / "scripts").mkdir(
                parents=True, exist_ok=True
            )
            (self.root / "skills" / skill / "scripts/run.mts").write_text(
                "export {};\n"
            )
            (self.root / "skills" / skill / "scripts/run.test.mts").write_text(
                "export {};\n"
            )
        self.git("add", ".")
        self.git(
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.invalid",
            "-c",
            "core.hooksPath=/dev/null",
            "commit",
            "-qm",
            "Fixture",
        )
        self.assertEqual(checker.staged_script_tests(self.root), [])

        # A deletion counts, and only the skill it is in runs its tests.
        (self.root / "skills/example/scripts/run.mts").unlink()
        self.git("add", "-u")
        self.assertEqual(
            checker.staged_script_tests(self.root),
            ["skills/example/scripts/run.test.mts"],
        )

        # TypeScript outside a skill may be shared, so every skill runs its tests; so
        # does one directly under skills/, which is in no skill.
        everything = [
            "skills/example/scripts/run.test.mts",
            "skills/other/scripts/run.test.mts",
        ]
        (self.root / "skills/top.mts").write_text("export {};\n")
        self.git("add", ".")
        self.assertEqual(checker.staged_script_tests(self.root), everything)
        self.git("rm", "-q", "--cached", "skills/top.mts")
        (self.root / "tools/shared.mts").parent.mkdir(exist_ok=True)
        (self.root / "tools/shared.mts").write_text("export {};\n")
        self.git("add", "tools/shared.mts")
        self.assertEqual(checker.staged_script_tests(self.root), everything)

    def test_staged_typescript_check_follows_scripts_and_their_checker_files(self):
        def changed(*paths):
            with mock.patch.object(checker, "git_list", return_value=list(paths)):
                return checker.staged_typescript_check_changed(self.root)

        self.assertFalse(changed())
        self.assertFalse(changed("skills/example/SKILL.md", "tools/check_skills.py"))
        for path in (
            "skills/example/scripts/run.mts",
            ".agents/skills/x/scripts/y.mts",
            "tools/shared.mts",
            "package.json",
            "package-lock.json",
            "tsconfig.check.json",
        ):
            self.assertTrue(changed("README.md", path), path)
        self.assertFalse(changed("skills/example/package.json"))

    def write_package(self, *installed):
        (self.root / "package.json").write_text(
            '{"scripts": {"check": "tsc -p tsconfig.check.json"}}\n'
        )
        for name in installed:
            (self.root / "node_modules" / name).mkdir(parents=True)
            (self.root / "node_modules" / name / "package.json").write_text("{}\n")

    def run_typescript_check(self, which: str | None = "npm", status=0):
        calls = []

        def run(args, **kwargs):
            calls.append((args, kwargs.get("cwd")))
            return subprocess.CompletedProcess(args, status)

        stderr = io.StringIO()
        with (
            mock.patch.object(checker.shutil, "which", return_value=which),
            mock.patch.object(checker.subprocess, "run", side_effect=run),
            mock.patch("sys.stderr", stderr),
            mock.patch("sys.stdout", io.StringIO()),
        ):
            result = checker.run_typescript_check(self.root, {})
        return result, calls, stderr.getvalue()

    def test_typescript_check_runs_the_check_script_and_returns_its_status(self):
        self.write_package("typescript", "@types/node")
        self.assertEqual(
            self.run_typescript_check(status=2)[:2],
            (2, [(["npm", "run", "check"], self.root)]),
        )
        self.assertEqual(self.run_typescript_check(status=0)[0], 0)

    def test_typescript_check_without_its_pinned_checkers_fails_and_names_npm_ci(self):
        # Without the local install, npm would fall back to any tsc on PATH.
        for installed in ((), ("typescript",), ("@types/node",)):
            with self.subTest(installed=installed):
                shutil.rmtree(self.root / "node_modules", ignore_errors=True)
                self.write_package(*installed)
                status, calls, stderr = self.run_typescript_check()
                self.assertEqual((status, calls), (1, []))
                self.assertIn("npm ci", stderr)

    def test_typescript_check_without_npm_fails_and_names_npm(self):
        self.write_package("typescript", "@types/node")
        status, calls, stderr = self.run_typescript_check(which=None)
        self.assertEqual((status, calls), (1, []))
        self.assertIn("npm", stderr)

    def test_hook_runs_the_typescript_check_only_for_staged_changes_and_tests_always(
        self,
    ):
        def main(argv, changed, status=0):
            runs = []

            def run(root, env):
                runs.append(root)
                return status

            with (
                mock.patch.object(sys, "argv", ["check_skills.py", *argv]),
                mock.patch.object(checker, "toplevel", return_value=self.root),
                mock.patch.object(checker, "check", return_value=[]),
                mock.patch.object(checker, "staged_python_tests", return_value=[]),
                mock.patch.object(checker, "staged_script_tests", return_value=[]),
                mock.patch.object(checker, "script_tests", return_value=[]),
                mock.patch.object(
                    checker.subprocess,
                    "run",
                    return_value=subprocess.CompletedProcess([], 0),
                ),
                mock.patch.object(
                    checker, "staged_typescript_check_changed", return_value=changed
                ),
                mock.patch.object(checker, "run_typescript_check", side_effect=run),
                mock.patch.object(
                    checker, "staged_python_check_changed", return_value=False
                ),
                mock.patch.object(checker, "run_python_checks", return_value=0),
                mock.patch("sys.stdout", io.StringIO()) as stdout,
            ):
                return checker.main(), len(runs), stdout.getvalue()

        hook = ["--staged", "--tests-if-tools-changed"]
        self.assertEqual(main(hook, changed=False)[:2], (0, 0))
        self.assertIn("TypeScript check skipped", main(hook, changed=False)[2])
        self.assertEqual(main(hook, changed=True, status=2)[:2], (1, 1))
        self.assertEqual(main(["--tests"], changed=False, status=2)[:2], (1, 1))
        self.assertEqual(main([], changed=True)[:2], (0, 0))

    def test_typescript_check_is_skipped_in_a_tree_without_package_json(self):
        self.assertEqual(self.run_typescript_check()[:2], (0, []))

    def test_staged_python_checks_follow_python_and_their_checker_files(self):
        def changed(*paths):
            with mock.patch.object(checker, "git_list", return_value=list(paths)):
                return checker.staged_python_check_changed(self.root)

        self.assertFalse(changed())
        self.assertFalse(changed("skills/example/SKILL.md", "skills/x/scripts/a.mts"))
        for path in (
            "tools/repo.py",
            ".agents/skills/x/scripts/y.py",
            "skills/x/scripts/z.py",
            "ruff.toml",
            "pyrightconfig.json",
            "tools/pyrightconfig.internal-skills.json",
            "package.json",
            "package-lock.json",
        ):
            self.assertTrue(changed("README.md", path), path)

    def write_python_checkers(self, *, ruff_version="0.17.8", pyright=True):
        pin = f'required-version = "=={ruff_version}"\n' if ruff_version else ""
        (self.root / "ruff.toml").write_text(pin + 'target-version = "py39"\n')
        (self.root / "pyrightconfig.json").write_text("{}\n")
        (self.root / "tools").mkdir(exist_ok=True)
        (self.root / "tools/pyrightconfig.internal-skills.json").write_text("{}\n")
        if pyright:
            (self.root / "node_modules/pyright").mkdir(parents=True)
            (self.root / "node_modules/pyright/index.js").write_text("\n")

    def run_python_checks(self, missing=(), failing=()):
        calls = []

        def run(args, **kwargs):
            calls.append(args)
            return subprocess.CompletedProcess(args, 1 if len(calls) in failing else 0)

        stderr = io.StringIO()
        with (
            mock.patch.object(
                checker.shutil,
                "which",
                side_effect=lambda name: None if name in missing else name,
            ),
            mock.patch.object(checker.subprocess, "run", side_effect=run),
            mock.patch("sys.stderr", stderr),
            mock.patch("sys.stdout", io.StringIO()),
        ):
            status = checker.run_python_checks(self.root, {})
        return status, calls, stderr.getvalue()

    def test_python_checks_run_pinned_ruff_and_pyright_for_every_platform(self):
        self.write_python_checkers()
        status, calls, _ = self.run_python_checks()
        pyright = ["node", str(self.root / "node_modules/pyright/index.js"), "-p"]
        internal = "tools/pyrightconfig.internal-skills.json"
        expected = [
            ["uvx", "ruff@0.17.8", "format", "--check", "."],
            ["uvx", "ruff@0.17.8", "check", "."],
            [*pyright, "pyrightconfig.json", "--pythonplatform", "Linux"],
            [*pyright, "pyrightconfig.json", "--pythonplatform", "Windows"],
            [*pyright, "pyrightconfig.json", "--pythonplatform", "Darwin"],
            [*pyright, internal, "--pythonplatform", "Linux"],
            [*pyright, internal, "--pythonplatform", "Windows"],
            [*pyright, internal, "--pythonplatform", "Darwin"],
        ]
        self.assertEqual((status, calls), (0, expected))

    def test_python_checks_fail_when_any_check_fails_but_run_every_check(self):
        self.write_python_checkers()
        status, calls, _ = self.run_python_checks(failing={2})
        self.assertEqual((status, len(calls)), (1, 8))

    def test_python_checks_without_their_tools_fail_and_say_what_to_install(self):
        cases = [
            ({}, ("uvx",), "uv"),
            ({}, ("node",), "Node"),
            ({"pyright": False}, (), "npm ci"),
            ({"ruff_version": ""}, (), "required-version"),
        ]
        for setup, missing, named in cases:
            with self.subTest(named=named):
                shutil.rmtree(self.root / "node_modules", ignore_errors=True)
                self.write_python_checkers(**setup)
                status, calls, stderr = self.run_python_checks(missing=missing)
                self.assertEqual((status, calls), (1, []))
                self.assertIn(named, stderr)

    def test_python_checks_are_skipped_in_a_tree_without_ruff_toml(self):
        self.assertEqual(self.run_python_checks()[:2], (0, []))

    def test_hook_runs_python_checks_only_for_staged_changes_and_tests_always(self):
        def main(argv, changed, status=0):
            runs = []

            def run(root, env):
                runs.append(root)
                return status

            with (
                mock.patch.object(sys, "argv", ["check_skills.py", *argv]),
                mock.patch.object(checker, "toplevel", return_value=self.root),
                mock.patch.object(checker, "check", return_value=[]),
                mock.patch.object(checker, "staged_python_tests", return_value=[]),
                mock.patch.object(checker, "staged_script_tests", return_value=[]),
                mock.patch.object(checker, "script_tests", return_value=[]),
                mock.patch.object(
                    checker.subprocess,
                    "run",
                    return_value=subprocess.CompletedProcess([], 0),
                ),
                mock.patch.object(
                    checker, "staged_typescript_check_changed", return_value=False
                ),
                mock.patch.object(checker, "run_typescript_check", return_value=0),
                mock.patch.object(
                    checker, "staged_python_check_changed", return_value=changed
                ),
                mock.patch.object(checker, "run_python_checks", side_effect=run),
                mock.patch("sys.stdout", io.StringIO()) as stdout,
            ):
                return checker.main(), len(runs), stdout.getvalue()

        hook = ["--staged", "--tests-if-tools-changed"]
        self.assertEqual(main(hook, changed=False)[:2], (0, 0))
        self.assertIn("Python checks skipped", main(hook, changed=False)[2])
        self.assertEqual(main(hook, changed=True, status=1)[:2], (1, 1))
        self.assertEqual(main(["--tests"], changed=False, status=1)[:2], (1, 1))
        self.assertEqual(main([], changed=True)[:2], (0, 0))

    def test_hook_runs_only_the_selected_python_tests_and_tests_runs_them_all(self):
        def main(argv, selected, status=0):
            calls = []

            def run(args, **kwargs):
                calls.append((args[1:], Path(kwargs["cwd"])))
                return subprocess.CompletedProcess(args, status)

            with (
                mock.patch.object(sys, "argv", ["check_skills.py", *argv]),
                mock.patch.object(checker, "toplevel", return_value=self.root),
                mock.patch.object(checker, "check", return_value=[]),
                mock.patch.object(
                    checker, "staged_python_tests", return_value=selected
                ),
                mock.patch.object(checker, "staged_script_tests", return_value=[]),
                mock.patch.object(checker, "script_tests", return_value=[]),
                mock.patch.object(checker.subprocess, "run", side_effect=run),
                mock.patch.object(checker, "run_typescript_check", return_value=0),
                mock.patch.object(checker, "run_python_checks", return_value=0),
                mock.patch.object(
                    checker, "staged_typescript_check_changed", return_value=False
                ),
                mock.patch.object(
                    checker, "staged_python_check_changed", return_value=False
                ),
                mock.patch("sys.stdout", io.StringIO()) as stdout,
            ):
                return checker.main(), calls, stdout.getvalue()

        hook = ["--staged", "--tests-if-tools-changed"]
        whole = (
            ["-m", "unittest", "discover", "-s", "tools", "-p", "test_*.py"],
            self.root,
        )
        some = (["-m", "unittest", "test_a", "test_b"], self.root / "tools")
        self.assertEqual(main(hook, ["test_a", "test_b"], status=1)[:2], (1, [some]))
        self.assertIn("test_a, test_b", main(hook, ["test_a", "test_b"])[2])
        self.assertEqual(main(hook, None)[:2], (0, [whole]))
        self.assertEqual(main(hook, [])[:2], (0, []))
        self.assertIn("Python tests skipped", main(hook, [])[2])
        self.assertEqual(main(["--tests"], [])[:2], (0, [whole]))

    def test_script_tests_without_node_fail_and_name_node(self):
        (self.root / "skills/example/scripts").mkdir()
        (self.root / "skills/example/scripts/example.test.mts").write_text(
            "export {};\n"
        )
        stderr = io.StringIO()
        with (
            mock.patch.object(checker.shutil, "which", return_value=None),
            mock.patch("sys.stderr", stderr),
        ):
            self.assertEqual(
                checker.run_script_tests(
                    self.root, {}, checker.script_tests(self.root)
                ),
                1,
            )
        self.assertIn("Node 22.18 or newer", stderr.getvalue())
        self.assertIn("skills/example/scripts/example.test.mts", stderr.getvalue())

    def test_failed_script_tests_name_a_node_too_old_to_run_them(self):
        tests = ["skills/example/scripts/example.test.mts"]

        def run_on(version, test_status):
            calls = []

            def run(args, **kwargs):
                calls.append(args[1])
                if args[1] == "--version":
                    return subprocess.CompletedProcess(
                        args, 0, stdout=version + "\n", stderr=""
                    )
                return subprocess.CompletedProcess(args, test_status)

            stderr = io.StringIO()
            with (
                mock.patch.object(checker.shutil, "which", return_value="node"),
                mock.patch.object(checker.subprocess, "run", side_effect=run),
                mock.patch("sys.stderr", stderr),
            ):
                status = checker.run_script_tests(self.root, {}, tests)
            return status, calls, stderr.getvalue()

        status, calls, stderr = run_on("v22.17.0", 1)
        self.assertEqual(status, 1)
        self.assertIn(
            "Node 22.18 or newer must be on PATH to run "
            "skills/example/scripts/example.test.mts",
            stderr,
        )
        self.assertIn("v22.17.0", stderr)
        status, calls, stderr = run_on("v22.18.0", 1)
        self.assertEqual((status, stderr), (1, ""))
        status, calls, stderr = run_on("v20.0.0", 0)
        self.assertEqual((status, calls, stderr), (0, ["--test"], ""))

    @unittest.skipUnless(shutil.which("node"), "needs Node on PATH")
    def test_hook_runs_skill_script_tests_when_a_script_is_staged(self):
        tools = self.root / "tools"
        tools.mkdir()
        for module in SCRIPT.parent.glob("*.py"):
            if not module.name.startswith("test_"):
                (tools / module.name).write_bytes(module.read_bytes())
        (tools / "test_pass.py").write_text(
            "import unittest\n\nclass Pass(unittest.TestCase):\n"
            "    def test_pass(self):\n        pass\n"
        )
        hook = self.root / ".githooks/pre-commit"
        hook.parent.mkdir()
        hook.write_bytes(
            (Path(__file__).resolve().parents[1] / ".githooks/pre-commit").read_bytes()
        )
        hook.chmod(0o755)
        self.git("config", "core.hooksPath", ".githooks")
        self.git("config", "user.name", "Metadata Test")
        self.git("config", "user.email", "test@example.invalid")
        test = self.root / "skills/example/scripts/gate.test.mts"
        test.parent.mkdir()
        failing = (
            'import { it } from "node:test";\n'
            'it("gate", () => { throw new Error("script gate failed"); });\n'
        )
        test.write_text(failing)
        self.git("add", ".")
        with self.assertRaises(subprocess.CalledProcessError) as failed:
            self.git("commit", "-qm", "Should fail script tests")
        self.assertIn(b"script gate failed", failed.exception.output)
        test.write_text(failing.replace('throw new Error("script gate failed");', ""))
        self.git("add", ".")
        self.git("commit", "-qm", "Passing script tests")

        # Unstaged script edits do not trigger script tests for a skill-only commit.
        test.write_text(failing)
        self.skill.write_text(
            SKILL.replace("Example instructions.", "Updated example instructions.")
        )
        self.git("add", "skills/example/SKILL.md")
        output = self.git("commit", "-qm", "Skill-only change")
        self.assertIn(b"Script tests skipped", output)


if __name__ == "__main__":
    unittest.main()
