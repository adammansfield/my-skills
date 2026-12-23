# pyright: standard
"""Exercise the intent-doc contract through its parse interface."""

import importlib.machinery
import importlib.util
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "intent_docs", Path(__file__).with_name("intent_docs.py")
)
if SPEC is None or not isinstance(SPEC.loader, importlib.machinery.SourceFileLoader):
    raise ImportError("cannot load intent_docs.py")
intent_docs = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(intent_docs)

BASELINE = "a" * 40
DOC = """# Example

An example skill.

## Invocation

Use the example trigger.
"""
UPSTREAM = """
## Upstream

### Sources

[example](https://github.com/mattpocock/skills/blob/main/skills/example/SKILL.md).

### Desired differences

Free-form notes.

### Diff

Compared with [upstream commit](https://github.com/mattpocock/skills/commit/{}).

````diff
+ https://github.com/mattpocock/skills/commit/{}
````
""".format(BASELINE, "b" * 40)


IN_REPO = """
## Upstream

### Sources

[widget](../../skills/widget/SKILL.md).

### Diff

Compared with the working-tree files.
"""


TSTACK = "https://github.com/t3dotgg/tstack"
PIN = "d" * 40
INFLUENCES = f"""
## Influences

- [loop]({TSTACK}/blob/{PIN}/skills/loop/SKILL.md): the round limit.
"""


class Parse(unittest.TestCase):
    def test_original_doc_has_no_upstream(self):
        self.assertIsNone(intent_docs.parse(DOC).upstream)

    def test_upstream_doc_exposes_source_and_baseline(self):
        upstream = intent_docs.parse(DOC + UPSTREAM).upstream
        self.assertEqual(upstream.source, "skills/example")
        self.assertEqual(upstream.baseline, BASELINE)
        self.assertEqual(upstream.repo, "https://github.com/mattpocock/skills")

    def test_any_github_repository_can_be_an_upstream(self):
        other = (DOC + UPSTREAM).replace(
            "mattpocock/skills", "example-org/agent-skills"
        )
        upstream = intent_docs.parse(other).upstream
        self.assertEqual(upstream.repo, "https://github.com/example-org/agent-skills")
        self.assertEqual(upstream.source, "skills/example")
        self.assertEqual(upstream.baseline, BASELINE)

    def test_in_repo_upstream_has_no_repository_or_baseline(self):
        upstream = intent_docs.parse(DOC + IN_REPO).upstream
        self.assertIsNone(upstream.repo)
        self.assertIsNone(upstream.baseline)
        self.assertEqual(upstream.source, "skills/widget")

    def test_influences_expose_repository_source_and_pin(self):
        doc = intent_docs.parse(DOC + INFLUENCES)
        self.assertIsNone(doc.upstream)
        self.assertEqual(
            doc.influences, (intent_docs.Influence(TSTACK, "skills/loop", PIN),)
        )

    def test_adapted_doc_can_list_influences(self):
        doc = intent_docs.parse(DOC + UPSTREAM + INFLUENCES)
        self.assertEqual(doc.upstream.source, "skills/example")
        self.assertEqual([i.source for i in doc.influences], ["skills/loop"])

    def test_declared_skills_may_be_cited_unpinned_in_prose(self):
        cite = (
            "\nSee [loop]({0}/blob/main/skills/loop/SKILL.md) and "
            "[example]({1}/blob/main/skills/example/SKILL.md).\n"
        )
        doc = intent_docs.parse(
            DOC
            + cite.format(TSTACK, "https://github.com/mattpocock/skills")
            + UPSTREAM
            + INFLUENCES
        )
        self.assertEqual(len(doc.influences), 1)

    def test_pinned_links_to_other_upstream_files_are_cited_files(self):
        playbook = (
            "\nSee the [plan]({}/blob/{}/skills/loop/playbooks/plan.md#steps) and "
            "[notes]({}/blob/main/NOTES.md).\n"
        )
        fenced = f"\n```\n[x]({TSTACK}/blob/{PIN}/skills/loop/fenced.md)\n```\n"
        doc = intent_docs.parse(DOC + playbook.format(TSTACK, PIN, TSTACK) * 2 + fenced)
        self.assertEqual(
            doc.cited,
            (intent_docs.Cited(TSTACK, "skills/loop/playbooks/plan.md", PIN),),
        )
        self.assertEqual(intent_docs.parse(DOC + INFLUENCES).cited, ())

    def test_invocation_body_is_exposed(self):
        self.assertEqual(
            intent_docs.parse(DOC).body("Invocation").strip(),
            "Use the example trigger.",
        )

    def test_contract_violations(self):
        for text, message in [
            (DOC.replace("# Example", "## Example"), "# Skill Name"),
            (DOC + "\n# Second title\n", "# Skill Name"),
            ("Preamble.\n\n" + DOC, "# Skill Name"),
            (DOC.replace("An example skill.", ""), "description"),
            (DOC.replace("## Invocation", "## Usage"), "## Invocation"),
            (DOC + "\n## Invocation\n", "## Invocation"),
            (
                DOC + UPSTREAM.replace("## Upstream\n", ""),
                "as the upstream or an influence",
            ),
            (DOC + "\n## Upstream\n\nNo subsections.\n", "### subsections"),
            (DOC + UPSTREAM.replace("### Sources", "#### Sources"), "### subsections"),
            (DOC + UPSTREAM + "\n## Upstream\n", "exactly one ## Upstream"),
            (DOC + "\n## Upstream\n\n## Other\n\n### Sources\n", "### subsections"),
            (DOC + "\n## Upstream\n\n### Notes\n\nUntracked.\n", "### Sources"),
            (DOC + UPSTREAM.replace("### Diff", "### Snapshot"), "### Diff"),
            (
                DOC
                + UPSTREAM.replace(
                    "blob/main/skills/example", "tree/main/skills/example"
                ),
                "unambiguous",
            ),
            (
                DOC
                + UPSTREAM.replace(
                    "### Desired differences",
                    "[b](https://github.com/mattpocock/skills/blob/main/b/SKILL.md)\n\n"
                    "### Desired differences",
                ),
                "unambiguous",
            ),
            (
                DOC
                + UPSTREAM.replace("blob/main/skills/example", "blob/main/../example"),
                "invalid upstream source path",
            ),
            (DOC + UPSTREAM.replace(BASELINE, "a" * 12), "baseline SHA"),
            (
                DOC + UPSTREAM.replace("mattpocock/skills/commit", "other/repo/commit"),
                "baseline SHA",
            ),
            (
                DOC
                + UPSTREAM.replace(
                    "### Desired differences",
                    "[b](../../skills/b/SKILL.md)\n\n### Desired differences",
                ),
                "unambiguous",
            ),
            (
                DOC + IN_REPO.replace("../../skills/widget", "../../skills/a/b"),
                "unambiguous",
            ),
            (
                DOC
                + UPSTREAM.replace("## Upstream\n", "").replace(
                    "mattpocock/skills", "other/repo"
                ),
                "as the upstream or an influence",
            ),
            (
                DOC
                + "\nSee [b](https://github.com/other/repo/blob/main/b/SKILL.md).\n"
                + INFLUENCES,
                "as the upstream or an influence",
            ),
            (DOC + INFLUENCES.replace(PIN, "main"), "pin each influence"),
            (DOC + INFLUENCES.replace(PIN, "d" * 12), "pin each influence"),
            (DOC + "\n## Influences\n\nNone yet.\n", "list at least one influence"),
            (
                DOC + INFLUENCES + INFLUENCES.replace("## Influences\n", ""),
                "duplicate influence",
            ),
            (DOC + INFLUENCES + "\n## Influences\n", "exactly one ## Influences"),
            (
                DOC
                + INFLUENCES.replace(
                    TSTACK + "/blob/" + PIN + "/skills/loop", "../../skills/loop"
                ),
                "list only external skills",
            ),
            (
                DOC + INFLUENCES.replace("skills/loop", "../loop"),
                "invalid influence source path",
            ),
            (
                DOC
                + UPSTREAM
                + INFLUENCES.replace(
                    TSTACK, "https://github.com/mattpocock/skills"
                ).replace("skills/loop", "skills/example"),
                "already the upstream",
            ),
            (
                DOC
                + "\n[a]({0}/blob/{1}/plan.md) [b]({0}/blob/{2}/plan.md)\n".format(
                    TSTACK, PIN, "e" * 40
                ),
                "cite each upstream file at one pin",
            ),
            (
                DOC + f"\n[a]({TSTACK}/blob/{PIN}/../plan.md)\n",
                "invalid cited file path",
            ),
        ]:
            with self.subTest(message=message, text=text):
                with self.assertRaises(ValueError) as raised:
                    intent_docs.parse(text)
                self.assertIn(message, str(raised.exception))

    def test_fenced_examples_are_not_headings(self):
        for fence in ["```", "~~~~"]:
            with self.subTest(fence=fence):
                hidden = DOC.replace(
                    "## Invocation", fence + "\n## Invocation\n" + fence
                )
                with self.assertRaises(ValueError):
                    intent_docs.parse(hidden)
                fake = (
                    DOC
                    + "\n"
                    + fence
                    + "diff\n# Fake title\n## Upstream\n"
                    + fence
                    + "\n"
                )
                self.assertIsNone(intent_docs.parse(fake).upstream)


class WithPins(unittest.TestCase):
    def test_repins_only_the_named_repositorys_influences(self):
        matt = "https://github.com/mattpocock/skills"
        other = f"- [grill]({matt}/blob/{PIN}/skills/grill/SKILL.md): the interview.\n"
        text = DOC + UPSTREAM + INFLUENCES + other
        target = "e" * 40
        updated = intent_docs.with_pins(intent_docs.parse(text), matt, target)
        doc = intent_docs.parse(updated)
        self.assertEqual(
            {i.source: i.pin for i in doc.influences},
            {"skills/loop": PIN, "skills/grill": target},
        )
        self.assertEqual(doc.upstream.baseline, BASELINE)
        self.assertEqual(intent_docs.with_pins(doc, matt, target), updated)

    def test_repins_cited_files_anywhere_in_prose_but_not_in_fences(self):
        cite = f"[plan]({TSTACK}/blob/{PIN}/skills/loop/playbooks/plan.md)"
        text = (
            DOC.replace("An example skill.", "An example skill after the " + cite + ".")
            + INFLUENCES
        )
        text += "\n```\n" + cite + "\n```\n"
        target = "e" * 40
        updated = intent_docs.with_pins(intent_docs.parse(text), TSTACK, target)
        doc = intent_docs.parse(updated)
        self.assertEqual(
            doc.cited,
            (intent_docs.Cited(TSTACK, "skills/loop/playbooks/plan.md", target),),
        )
        self.assertEqual(doc.influences[0].pin, target)
        self.assertTrue(updated.endswith("\n```\n" + cite + "\n```\n"))


class DeclaresSources(unittest.TestCase):
    def test_detects_the_heading_without_validating_the_doc(self):
        self.assertTrue(intent_docs.declares_sources("## Upstream\n"))
        self.assertTrue(intent_docs.declares_sources(DOC + UPSTREAM))
        self.assertTrue(intent_docs.declares_sources(DOC + INFLUENCES))
        self.assertFalse(intent_docs.declares_sources(DOC))
        self.assertFalse(intent_docs.declares_sources("```\n## Upstream\n```\n"))


class WithDiff(unittest.TestCase):
    def test_replaces_only_the_diff_section(self):
        target = "c" * 40
        text = DOC + UPSTREAM + "\n## Other\n\nKeep this.\n"
        updated = intent_docs.with_diff(
            intent_docs.parse(text), target, [("SKILL.md", "-old\n+```\n")]
        )
        self.assertEqual(intent_docs.parse(updated).upstream.baseline, target)
        self.assertEqual(updated.split("### Diff")[0], text.split("### Diff")[0])
        self.assertTrue(updated.endswith("\n## Other\n\nKeep this.\n"))
        self.assertIn("#### SKILL.md\n\n````diff\n-old\n+```\n````\n", updated)

    def test_links_the_baseline_in_the_docs_own_repository(self):
        text = (DOC + UPSTREAM).replace("mattpocock/skills", "example-org/agent-skills")
        updated = intent_docs.with_diff(
            intent_docs.parse(text), "c" * 40, [("SKILL.md", "+new\n")]
        )
        self.assertIn(
            "(https://github.com/example-org/agent-skills/commit/{})".format("c" * 40),
            updated,
        )

    def test_in_repo_diff_names_the_working_tree_source(self):
        text = DOC + IN_REPO
        updated = intent_docs.with_diff(
            intent_docs.parse(text), None, [("SKILL.md", "+new\n")]
        )
        self.assertIn(
            "Compared with the working-tree [`widget`](../../skills/widget/SKILL.md) "
            "files.",
            updated,
        )
        self.assertIn("kept current by the pre-commit check", updated)
        self.assertIsNone(intent_docs.parse(updated).upstream.baseline)
        self.assertEqual(
            intent_docs.with_diff(
                intent_docs.parse(updated), None, [("SKILL.md", "+new\n")]
            ),
            updated,
        )

    def test_keeps_crlf_line_endings(self):
        text = (DOC + UPSTREAM).replace("\n", "\r\n")
        updated = intent_docs.with_diff(
            intent_docs.parse(text), "c" * 40, [("SKILL.md", "+new\n")]
        )
        self.assertNotIn("\n", updated.replace("\r\n", ""))


if __name__ == "__main__":
    unittest.main()
