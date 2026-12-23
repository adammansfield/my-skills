# pyright: standard
"""Exercise Diff snapshots through in-memory trees, and the CLI once end to end.

The end-to-end run uses real Git.
"""

from __future__ import annotations

import contextlib
import importlib.machinery
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

SCRIPT = Path(__file__).with_name("upstream_snapshots.py")
SPEC = importlib.util.spec_from_file_location("upstream_snapshots", SCRIPT)
if SPEC is None or not isinstance(SPEC.loader, importlib.machinery.SourceFileLoader):
    raise ImportError("cannot load upstream_snapshots.py")
snapshots = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(snapshots)


MATT = "https://github.com/mattpocock/skills"
OTHER = "https://github.com/example-org/agent-skills"
BASE, TARGET = "1" * 40, "2" * 40
SOURCE = "skills/productivity/example"
UPSTREAM_SKILL = (
    "Original workflow.\n\n### Diff\n\n````example\nKeep this fence.\n````\n"
)
UPSTREAM_UI = 'interface:\n  display_name: "Example"\n'


def adaptation_doc(baseline, repo=MATT):
    return """# Local skill

A local workflow.

## Invocation

Model-callable.

~~~~example
## Upstream
### Sources
Ignore this fenced example.
~~~~

## Upstream

### Sources

[example](REPO/blob/main/skills/productivity/example/SKILL.md).

### Desired differences

Preserve this exact requirement.

### Diff

[baseline](REPO/commit/BASELINE)

````diff
Old snapshot.
````

### Additional notes

Preserve these notes too.

## Other

Keep this final section.
""".replace("BASELINE", baseline).replace("REPO", repo)


def in_repo_doc(source):
    text = adaptation_doc(BASE)
    start, end = text.rindex("### Sources"), text.index("### Desired differences")
    return (
        text[:start]
        + f"### Sources\n\n[{source}](../../skills/{source}/SKILL.md).\n\n"
        + text[end:].replace(
            f"[baseline]({MATT}/commit/{BASE})",
            "Compared with the working tree.",
        )
    )


LOOP = "skills/engineering/loop"


def influence_doc(pin, repo=MATT, base=None):
    text = base or "# Council\n\nA review.\n\n## Invocation\n\nExplicit.\n"
    return (
        text
        + "\n## Influences\n\n"
        + f"- [loop]({repo}/blob/{pin}/{LOOP}/SKILL.md): the round limit.\n"
    )


class Snapshots(unittest.TestCase):
    """Diff snapshots compared through in-memory trees."""

    def setUp(self):
        self.files = {}
        self.add_skill("widget", adaptation_doc(BASE))
        self.commits = {
            BASE: self.upstream(UPSTREAM_SKILL),
            TARGET: self.upstream(UPSTREAM_SKILL + "\nNew upstream behavior.\n"),
        }

    def add_skill(self, name, doc):
        self.files.update(
            {
                f"skills/{name}/SKILL.md": "Local workflow.\n",
                f"skills/{name}/agents/openai.yaml": (
                    'interface:\n  display_name: "Local"\n'
                ),
                f"docs/skills/{name}.md": doc,
            }
        )

    @staticmethod
    def upstream(skill, ui: str | None = UPSTREAM_UI):
        files = {SOURCE + "/SKILL.md": skill}
        if ui is not None:
            files[SOURCE + "/agents/openai.yaml"] = ui
        return snapshots.repo.MemoryTree(files)

    def at(self, commit):
        if commit not in self.commits:
            raise ValueError("unknown commit " + commit)
        return self.commits[commit]

    def prepare(self, names=None, url=MATT, target=TARGET):
        return snapshots.prepare(
            snapshots.repo.MemoryTree(self.files), url, target, self.at, names
        )

    def refresh(self, names=None):
        return snapshots.refresh(
            snapshots.repo.MemoryTree(self.files),
            lambda url, commit: self.at(commit),
            names,
        )

    def apply(self, pending):
        self.files.update(pending)

    def test_stale_snapshot_is_rebuilt_and_then_current(self):
        pending, report = self.prepare()
        self.assertEqual(
            report, [{"skill": "widget", "diff_stale": True, "pins_behind": True}]
        )
        updated = dict(pending)["docs/skills/widget.md"]
        self.assertIn(
            f"Compared with [upstream commit `{TARGET[:12]}`]({MATT}/commit/{TARGET}).",
            updated,
        )
        self.assertIn("+Local workflow.\n", updated)
        self.apply(pending)
        self.assertEqual(self.prepare()[0], [])

    def test_rebuild_preserves_requirements_and_suffix_including_crlf(self):
        doc = "docs/skills/widget.md"
        self.files[doc] = self.files[doc].replace("\n", "\r\n")
        before = self.files[doc]
        after = dict(self.prepare()[0])[doc]
        self.assertEqual(
            before.split("### Diff\r\n", 1)[0], after.split("### Diff\r\n", 1)[0]
        )
        self.assertEqual(
            before.split("### Additional notes", 1)[1],
            after.split("### Additional notes", 1)[1],
        )
        self.assertNotIn("\n", after.replace("\r\n", ""))

    def test_nested_fences_and_headings_do_not_confuse_section_boundaries(self):
        self.apply(self.prepare()[0])
        self.assertIn("`````diff", self.files["docs/skills/widget.md"])
        self.assertEqual(self.prepare()[0], [])

    def test_commit_links_in_patch_content_are_not_snapshot_baselines(self):
        link = "\nSee {}/commit/{}\n".format(MATT, "b" * 40)
        self.commits[TARGET] = self.upstream(UPSTREAM_SKILL + link)
        self.apply(self.prepare()[0])
        self.assertEqual(self.prepare()[0], [])

    def test_a_current_diff_with_a_newer_target_only_has_pins_behind(self):
        self.apply(self.refresh()[0])
        pending, report = self.prepare()
        self.assertTrue(pending)
        self.assertEqual(
            report, [{"skill": "widget", "diff_stale": False, "pins_behind": True}]
        )

    def test_selection_compares_only_requested_skills(self):
        self.add_skill("another", adaptation_doc(BASE))
        pending, report = self.prepare(["widget"])
        self.assertEqual([path for path, _ in pending], ["docs/skills/widget.md"])
        self.assertEqual([r["skill"] for r in report], ["widget"])
        with self.assertRaisesRegex(ValueError, "unknown"):
            self.prepare(["unknown"])

    def test_snapshots_compare_only_the_named_upstream(self):
        self.add_skill("other-upstream", adaptation_doc(BASE, OTHER))
        self.assertEqual([r["skill"] for r in self.prepare()[1]], ["widget"])
        with self.assertRaisesRegex(ValueError, "other-upstream"):
            self.prepare(["other-upstream"])
        with self.assertRaisesRegex(
            ValueError, "no skills are adapted from or influenced by"
        ):
            self.prepare(url="https://github.com/example-org/unused")

    def test_ambiguous_mapping_names_the_doc(self):
        doc = "docs/skills/widget.md"
        self.files[doc] = self.files[doc].replace(
            "### Desired differences",
            f"[duplicate]({MATT}/blob/main/x/SKILL.md)\n\n### Desired differences",
        )
        with self.assertRaisesRegex(ValueError, "widget.md: .*unambiguous"):
            self.prepare()

    def test_missing_upstream_skill_names_the_doc_and_file(self):
        self.commits[TARGET] = snapshots.repo.MemoryTree(
            {SOURCE + "/agents/openai.yaml": UPSTREAM_UI}
        )
        with self.assertRaisesRegex(ValueError, "widget.md: .*example/SKILL.md"):
            self.prepare()

    def test_missing_upstream_metadata_is_diffed_from_nothing(self):
        self.commits = {
            commit: self.upstream(UPSTREAM_SKILL, ui=None) for commit in (BASE, TARGET)
        }
        pending, _report = self.prepare()
        updated = dict(pending)["docs/skills/widget.md"]
        self.assertIn(
            "--- /dev/null\n+++ skills/widget/agents/openai.yaml\n@@ -0,0 +1,2 @@\n",
            updated,
        )
        self.assertIn(f"--- upstream/{SOURCE}/SKILL.md\n", updated)

    def test_missing_local_file_names_the_doc_and_file(self):
        del self.files["skills/widget/agents/openai.yaml"]
        with self.assertRaisesRegex(
            ValueError, "widget.md: .*skills/widget/agents/openai.yaml"
        ):
            self.prepare()

    def test_missing_baseline_fails(self):
        self.files["docs/skills/widget.md"] = adaptation_doc("a" * 40)
        with self.assertRaisesRegex(ValueError, "a" * 40):
            self.prepare()

    def test_refresh_rebuilds_in_repo_snapshots_from_the_source_in_the_same_tree(self):
        self.add_skill("variant", in_repo_doc("widget"))
        self.files["skills/variant/SKILL.md"] = "Variant workflow.\n"
        pending, report = self.refresh(["variant"])
        self.assertEqual(
            report,
            [{"skill": "variant", "source": "skills/widget", "diff_stale": True}],
        )
        updated = dict(pending)["docs/skills/variant.md"]
        self.assertIn("-Local workflow.\n+Variant workflow.\n", updated)
        self.assertIn(
            "Compared with the working-tree "
            "[`widget`](../../skills/widget/SKILL.md) files.",
            updated,
        )
        self.apply(pending)
        self.assertEqual(self.refresh(["variant"])[0], [])
        self.files["skills/widget/SKILL.md"] = "Edited source.\n"
        self.assertEqual(len(self.refresh(["variant"])[0]), 1)

    def test_refresh_rebuilds_external_snapshots_at_their_own_baselines(self):
        self.add_skill("variant", in_repo_doc("widget"))
        pending, report = self.refresh()
        self.assertEqual(
            [(r["skill"], r.get("baseline")) for r in report],
            [("variant", None), ("widget", BASE)],
        )
        updated = dict(pending)["docs/skills/widget.md"]
        self.assertIn(
            f"Compared with [upstream commit `{BASE[:12]}`]({MATT}/commit/{BASE}).",
            updated,
        )
        self.assertIn("+Local workflow.\n", updated)
        self.assertNotIn("New upstream behavior", updated)
        self.apply(pending)
        self.assertEqual(self.refresh()[0], [])

    def test_in_repo_cycles_and_missing_sources_are_errors(self):
        for docs in [
            [("loop", "loop")],
            [("one", "two"), ("two", "one")],
            [("orphan", "missing")],
        ]:
            with self.subTest(docs=docs):
                self.setUp()
                for name, source in docs:
                    self.add_skill(name, in_repo_doc(source))
                with self.assertRaisesRegex(ValueError, docs[0][0]):
                    self.refresh()

    def test_unreadable_intent_doc_is_an_error_not_a_skipped_skill(self):
        class Unreadable(snapshots.repo.MemoryTree):
            def read(self, path):
                if path == "docs/skills/widget.md":
                    raise UnicodeDecodeError(
                        "utf-8", b"\xff", 0, 1, "invalid start byte"
                    )
                return super().read(path)

        with self.assertRaisesRegex(ValueError, "widget.md: .*utf-8"):
            snapshots.tracked(Unreadable(self.files))

    def test_a_cycle_elsewhere_does_not_block_a_selected_in_repo_snapshot(self):
        self.add_skill("variant", in_repo_doc("widget"))
        self.add_skill("loop", in_repo_doc("loop"))
        self.assertEqual(
            [r["skill"] for r in self.refresh(["variant"])[1]], ["variant"]
        )
        with self.assertRaisesRegex(
            ValueError, "loop.md: in-repo adaptation cycle: loop -> loop"
        ):
            self.refresh()

    def test_original_skills_without_upstream_are_skipped(self):
        self.files["docs/skills/original.md"] = (
            "# Original\n\nA workflow.\n\n## Invocation\n\nExplicit.\n"
        )
        self.files["docs/skills/draft.md"] = (
            "# Draft\n\nA skill in progress.\n"  # Broken, but not tracked.
        )
        self.assertEqual(
            [a.name for a in snapshots.tracked(snapshots.repo.MemoryTree(self.files))],
            ["widget"],
        )

    def add_loop(self, base="Loop.\n", target="Loop with a new limit.\n"):
        for commit, text in [(BASE, base), (TARGET, target)]:
            self.commits[commit] = snapshots.repo.MemoryTree(
                dict(self.commits[commit].files, **{LOOP + "/SKILL.md": text})
            )

    def test_influence_is_compared_and_repinned(self):
        self.add_loop()
        self.add_skill("council", influence_doc(BASE))
        pending, report = self.prepare(["council"])
        self.assertEqual(report, [{"skill": "council", "pins_behind": True}])
        updated = dict(pending)["docs/skills/council.md"]
        self.assertIn(f"{MATT}/blob/{TARGET}/{LOOP}/SKILL.md", updated)
        self.assertNotIn("### Diff", updated)
        self.apply(pending)
        self.assertEqual(self.prepare(["council"])[0], [])

    def test_a_pin_at_the_target_is_not_behind(self):
        self.add_loop()
        self.add_skill("council", influence_doc(TARGET))
        self.assertEqual(
            self.prepare(["council"]),
            ([], [{"skill": "council", "pins_behind": False}]),
        )

    def test_a_cited_file_is_repinned_and_must_still_exist(self):
        self.add_loop()
        cite = (
            "# Planner\n\nPlans after the [loop notes]({}/blob/{}/{}/notes.md).\n\n"
            "## Invocation\n\nExplicit.\n"
        )
        self.add_skill("planner", cite.format(MATT, BASE, LOOP))
        for commit in (BASE, TARGET):
            self.commits[commit].files[LOOP + "/notes.md"] = "Notes.\n"
        pending, report = self.prepare(["planner"])
        self.assertEqual(report, [{"skill": "planner", "pins_behind": True}])
        self.assertIn(
            f"{MATT}/blob/{TARGET}/{LOOP}/notes.md",
            dict(pending)["docs/skills/planner.md"],
        )
        del self.commits[TARGET].files[LOOP + "/notes.md"]
        with self.assertRaisesRegex(
            ValueError, f"planner.md: .*missing upstream file {LOOP}/notes.md"
        ):
            self.prepare(["planner"])

    def test_upstream_and_influence_from_one_repository_update_together(self):
        self.add_loop()
        self.files["docs/skills/widget.md"] = influence_doc(
            BASE, base=adaptation_doc(BASE)
        )
        pending, report = self.prepare()
        self.assertEqual(
            report, [{"skill": "widget", "diff_stale": True, "pins_behind": True}]
        )
        self.apply(pending)
        doc = snapshots.intent_docs.parse(self.files["docs/skills/widget.md"])
        self.assertEqual(
            (doc.upstream.baseline, doc.influences[0].pin), (TARGET, TARGET)
        )

    def test_refresh_leaves_baselines_and_pins_alone(self):
        self.add_loop()
        self.files["docs/skills/widget.md"] = influence_doc(
            TARGET, base=adaptation_doc(BASE)
        )
        updated = dict(self.refresh()[0])["docs/skills/widget.md"]
        self.assertIn(f"{MATT}/blob/{TARGET}/{LOOP}/SKILL.md", updated)
        self.assertIn(f"{MATT}/commit/{BASE}", updated)

    def test_a_sync_at_the_baseline_still_moves_other_pins(self):
        self.add_loop()
        self.files["docs/skills/widget.md"] = influence_doc(
            TARGET, base=adaptation_doc(BASE)
        )
        pending, report = self.prepare(target=BASE)
        self.assertTrue(report[0]["pins_behind"])
        self.assertIn(
            f"{MATT}/blob/{BASE}/{LOOP}/SKILL.md",
            dict(pending)["docs/skills/widget.md"],
        )

    def test_influences_from_another_repository_are_left_alone(self):
        self.add_loop()
        self.files["docs/skills/widget.md"] = influence_doc(
            BASE, OTHER, base=adaptation_doc(BASE)
        )
        self.assertEqual(
            self.prepare()[1],
            [{"skill": "widget", "diff_stale": True, "pins_behind": True}],
        )
        pending, report = self.prepare(url=OTHER)
        self.assertEqual(report, [{"skill": "widget", "pins_behind": True}])
        self.assertIn(
            f"[baseline]({MATT}/commit/{BASE})",
            dict(pending)["docs/skills/widget.md"],
        )

    def test_missing_influence_file_names_the_doc_and_file(self):
        self.add_loop()
        del self.commits[TARGET].files[LOOP + "/SKILL.md"]
        self.add_skill("council", influence_doc(BASE))
        with self.assertRaisesRegex(
            ValueError, f"council.md: .*missing upstream file {LOOP}/SKILL.md"
        ):
            self.prepare(["council"])

    def test_patch_records_missing_final_newline(self):
        delta = snapshots.patch("before", "after", "source", "local")
        self.assertIn("-before\n\\ No newline at end of file\n", delta)
        self.assertIn("+after\n\\ No newline at end of file\n", delta)


class Plans(unittest.TestCase):
    """Command-line arguments resolve to one mode before anything runs."""

    def test_each_mode_resolves_its_options(self):
        self.assertEqual(snapshots.plan(["--status"]), snapshots.Status())
        self.assertEqual(
            snapshots.plan(["--refresh", "--skill", "a", "--skill", "b"]),
            snapshots.Refresh(["a", "b"]),
        )
        self.assertEqual(snapshots.plan(["--check", MATT]), snapshots.Check(MATT, None))
        self.assertEqual(
            snapshots.plan(["--check", MATT, "--ref", "v1"]),
            snapshots.Check(MATT, "v1"),
        )
        self.assertEqual(
            snapshots.plan(["--sync", MATT, "--ref", TARGET, "--skill", "a"]),
            snapshots.Sync(MATT, TARGET, ["a"]),
        )

    def test_invalid_combinations_are_usage_errors(self):
        for argv, message in [
            ([], "choose a mode"),
            (["--sync", MATT], "full commit SHA"),
            (["--sync", MATT, "--ref", "HEAD"], "full commit SHA"),
            (["--check", MATT, "--skill", "widget"], "a check compares every skill"),
            (["--status", "--ref", "HEAD"], "--ref applies to --check and --sync"),
        ]:
            with self.subTest(argv=argv), self.assertRaisesRegex(ValueError, message):
                snapshots.plan(argv)

    def test_retired_options_are_rejected(self):
        for argv in (
            ["--write"],
            ["--in-repo"],
            ["--upstream-dir", "up"],
            ["--record-check", TARGET],
            ["--upstream", MATT],
            ["--status", "--refresh"],
        ):
            with (
                self.subTest(argv=argv),
                contextlib.redirect_stderr(io.StringIO()),
                self.assertRaises(SystemExit),
            ):
                snapshots.plan(argv)


class FakeCache:
    """The Upstream cache over in-memory commits, with `head` as the remote's HEAD."""

    def __init__(self, commits, head):
        self.commits, self.head_commit, self.fetched = commits, head, []

    def fetch(self, url, commits=()):
        self.fetched.append(sorted(commits))
        return self.head_commit

    def head(self, url):
        return self.head_commit

    def resolve(self, url, ref):
        return ref

    def tree(self, url, commit):
        if commit not in self.commits:
            raise ValueError("unknown commit " + commit)
        return self.commits[commit]

    def history(self, url, last_check=None):
        class History:
            def commits(self, base, target, path):
                return [(target, "Change")]

            def new_since_last_check(self, target):
                return None

        return History()


class Recording(unittest.TestCase):
    """Only a full comparison against the remote's HEAD records a check."""

    def setUp(self):
        self.snapshot = snapshot = Snapshots(
            "test_stale_snapshot_is_rebuilt_and_then_current"
        )
        snapshot.setUp()
        self.files, self.cache = snapshot.files, FakeCache(snapshot.commits, TARGET)
        self.recorded = []
        recorder = unittest.mock.patch.object(
            snapshots,
            "_record",
            side_effect=lambda tree, url, sha, now: self.recorded.append((url, sha)),
        )
        recorder.start()
        self.addCleanup(recorder.stop)
        written = unittest.mock.patch.object(snapshots.repo, "atomic_write")
        written.start()
        self.addCleanup(written.stop)

    def run_command(self, argv):
        tree = snapshots.repo.MemoryTree(self.files)
        tree.root = Path("local")
        with unittest.mock.patch.object(
            snapshots.check_record, "load", return_value={}
        ):
            return snapshots.plan(argv).run(tree, None, self.cache)

    def test_a_check_of_the_remote_head_records_even_when_it_finds_changes(self):
        status, output = self.run_command(["--check", MATT])
        self.assertEqual(
            (status, output["recorded"], self.recorded), (1, True, [(MATT, TARGET)])
        )

    def test_a_check_of_an_older_ref_records_nothing(self):
        _status, output = self.run_command(["--check", MATT, "--ref", BASE])
        self.assertEqual((output["recorded"], self.recorded), (False, []))

    def test_a_full_sync_of_the_remote_head_records_and_a_limited_or_older_one_does_not(
        self,
    ):
        self.assertTrue(
            self.run_command(["--sync", MATT, "--ref", TARGET])[1]["recorded"]
        )
        self.assertFalse(
            self.run_command(["--sync", MATT, "--ref", TARGET, "--skill", "widget"])[1][
                "recorded"
            ]
        )
        self.assertFalse(
            self.run_command(["--sync", MATT, "--ref", BASE])[1]["recorded"]
        )
        self.assertEqual(self.recorded, [(MATT, TARGET)])

    def test_a_check_fetches_every_baseline_pin_and_full_sha_ref_up_front(self):
        self.snapshot.add_loop()
        self.snapshot.add_skill("council", influence_doc("a" * 40))
        self.cache.commits["a" * 40] = self.cache.commits[BASE]
        self.run_command(["--check", MATT, "--ref", TARGET])
        self.assertEqual(self.cache.fetched, [sorted([BASE, "a" * 40, TARGET])])

    def test_a_failed_comparison_records_nothing(self):
        del self.cache.commits[BASE]
        with self.assertRaises(ValueError):
            self.run_command(["--check", MATT])
        self.assertEqual(self.recorded, [])


class CommandLine(unittest.TestCase):
    """One end-to-end run through real Git.

    A local repository stands in for GitHub.
    """

    def test_check_refresh_sync_and_status_through_the_upstream_cache(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        base = Path(temporary.name)
        upstream, local = base / "upstream", base / "local"
        config = base / "gitconfig"
        config.write_text(
            "[user]\n\tname = Snapshot Test\n\temail = test@example.invalid\n"
            f'[url "{upstream.as_uri()}"]\n\tinsteadOf = {MATT}\n'
        )
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        # Only file URLs: a broken rewrite fails instead of reaching GitHub.
        env.update(
            GIT_CONFIG_GLOBAL=str(config),
            GIT_CONFIG_NOSYSTEM="1",
            GIT_ALLOW_PROTOCOL="file",
        )

        def git(root, *args):
            return subprocess.run(
                ["git", "-C", str(root), *args],  # noqa: S607 - Git from PATH, as in repo
                env=env,
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()

        def cli(root, *args, expect=0):
            result = subprocess.run(
                [sys.executable, str(SCRIPT), *args],
                cwd=str(root),
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, expect, result.stderr)
            return json.loads(result.stdout)

        def write(path, text):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)

        def remove_cache():
            # Git marks pack files read-only, which Windows will not delete.
            shutil.rmtree(
                str(local / ".git/upstream-cache"),
                onerror=lambda f, path, e: Path(path).chmod(0o700) or f(path),
            )

        for root in (upstream, local):
            root.mkdir()
            git(root, "init", "-q")
        write(upstream / SOURCE / "SKILL.md", UPSTREAM_SKILL)
        write(upstream / SOURCE / "agents/openai.yaml", UPSTREAM_UI)
        git(upstream, "add", ".")
        git(upstream, "commit", "-qm", "Original skill")
        baseline = git(upstream, "rev-parse", "HEAD")
        git(upstream, "branch", "feat")
        git(
            upstream, "config", "uploadpack.allowAnySHA1InWant", "true"
        )  # As GitHub serves any commit.
        write(
            upstream / SOURCE / "SKILL.md",
            UPSTREAM_SKILL + "\nNew upstream behavior.\n",
        )
        git(upstream, "commit", "-qam", "Improve upstream skill")
        target = git(upstream, "rev-parse", "HEAD")
        write(local / "skills/widget/SKILL.md", "Local workflow.\n")
        write(
            local / "skills/widget/agents/openai.yaml",
            'interface:\n  display_name: "Local"\n',
        )
        doc = local / "docs/skills/widget.md"
        write(doc, adaptation_doc(baseline))

        status = cli(local, "--status")
        self.assertEqual(status["upstreams"][0]["reason"], "no check recorded")
        self.assertEqual(
            Path(status["cache"]).resolve(), (local / ".git/upstream-cache").resolve()
        )

        original = doc.read_bytes()
        checked = cli(local, "--check", MATT, expect=1)
        self.assertEqual((checked["target"], checked["recorded"]), (target, True))
        self.assertFalse(cli(local, "--status")["due"])
        [source] = checked["sources"]
        self.assertEqual(
            [(c["sha"], c["subject"], c["new"]) for c in source["commits"]],
            [(target, "Improve upstream skill", None)],
        )
        self.assertIn("+New upstream behavior.\n", source["files"][0]["patch"])
        self.assertEqual(doc.read_bytes(), original)

        write(local / "skills/widget/SKILL.md", "Edited locally.\n")
        remove_cache()  # A refresh clones a cache that is not there.
        self.assertEqual(cli(local, "--refresh")["written"], 1)
        self.assertIn("+Edited locally.\n", doc.read_text())
        self.assertIn(f"{MATT}/commit/{baseline}", doc.read_text())

        self.assertEqual(cli(local, "--sync", MATT, "--ref", target)["written"], 1)
        self.assertIn(f"{MATT}/commit/{target}", doc.read_text())
        self.assertEqual(
            cli(local, "--check", MATT)["skills"],
            [{"skill": "widget", "diff_stale": False, "pins_behind": False}],
        )

        write(
            upstream / SOURCE / "SKILL.md",
            UPSTREAM_SKILL + "\nNewer upstream behavior.\n",
        )
        git(upstream, "commit", "-qam", "Refine upstream skill\n\nUsers asked for it.")
        newer = cli(local, "--check", MATT, expect=1)
        self.assertEqual(
            [(c["subject"], c["new"]) for c in newer["sources"][0]["commits"]],
            [("Refine upstream skill", True)],
        )
        self.assertEqual(
            list(newer["messages"].values()),
            ["Refine upstream skill\n\nUsers asked for it."],
        )

        # Upstream force-pushes away the synced baseline and renames a branch; the cache
        # is rebuilt.
        git(upstream, "reset", "-q", "--hard", baseline)
        git(upstream, "commit", "-q", "--allow-empty", "-m", "Rewrite history")
        git(upstream, "branch", "-D", "feat")
        git(upstream, "branch", "feat/x")
        self.assertEqual(
            cli(local, "--check", MATT, expect=1)["sources"][0]["commits"], []
        )
        remove_cache()
        rewritten = cli(local, "--check", MATT, expect=1)
        self.assertEqual(rewritten["sources"][0]["base"], target)
        self.assertIn(
            "-New upstream behavior.\n", rewritten["sources"][0]["files"][0]["patch"]
        )
        git(local, "add", ".")
        git(local, "commit", "-qm", "Local skills")
        git(local, "worktree", "add", "-q", str(base / "worktree"))
        self.assertFalse(
            cli(base / "worktree", "--status")["due"]
        )  # Worktrees share the record and cache.


if __name__ == "__main__":
    unittest.main()
