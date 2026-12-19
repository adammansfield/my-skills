"""Exercise Diff snapshots through in-memory trees, and the CLI and Check record against real Git."""

from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SPEC = importlib.util.spec_from_file_location("upstream_snapshots", Path(__file__).with_name("upstream_snapshots.py"))
snapshots = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(snapshots)


MATT = "https://github.com/mattpocock/skills"
OTHER = "https://github.com/example-org/agent-skills"
BASE, TARGET = "1" * 40, "2" * 40
SOURCE = "skills/productivity/example"
UPSTREAM_SKILL = "Original workflow.\n\n### Diff\n\n````example\nKeep this fence.\n````\n"
UPSTREAM_UI = 'interface:\n  display_name: "Example"\n'


def adaptation_doc(baseline, repo=MATT):
    return '''# Local skill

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
'''.replace("BASELINE", baseline).replace("REPO", repo)


def in_repo_doc(source):
    text = adaptation_doc(BASE)
    start, end = text.rindex("### Sources"), text.index("### Desired differences")
    return (text[:start] + "### Sources\n\n[{0}](../../skills/{0}/SKILL.md).\n\n".format(source)
            + text[end:].replace("[baseline]({}/commit/{})".format(MATT, BASE), "Compared with the working tree."))


LOOP = "skills/engineering/loop"


def influence_doc(pin, repo=MATT, base=None):
    text = base or "# Council\n\nA review.\n\n## Invocation\n\nExplicit.\n"
    return text + "\n## Influences\n\n- [loop]({}/blob/{}/{}/SKILL.md): the round limit.\n".format(repo, pin, LOOP)


class Snapshots(unittest.TestCase):
    """Diff snapshots compared through in-memory trees."""

    def setUp(self):
        self.files = {}
        self.add_skill("widget", adaptation_doc(BASE))
        self.commits = {BASE: self.upstream(UPSTREAM_SKILL),
                        TARGET: self.upstream(UPSTREAM_SKILL + "\nNew upstream behavior.\n")}

    def add_skill(self, name, doc):
        self.files.update({"skills/{}/SKILL.md".format(name): "Local workflow.\n",
                           "skills/{}/agents/openai.yaml".format(name): 'interface:\n  display_name: "Local"\n',
                           "docs/skills/{}.md".format(name): doc})

    @staticmethod
    def upstream(skill, ui=UPSTREAM_UI):
        files = {SOURCE + "/SKILL.md": skill}
        if ui is not None:
            files[SOURCE + "/agents/openai.yaml"] = ui
        return snapshots.repo.MemoryTree(files)

    def at(self, commit):
        if commit not in self.commits:
            raise ValueError("unknown commit " + commit)
        return self.commits[commit]

    def prepare(self, names=None, url=MATT, target=TARGET):
        return snapshots.prepare(snapshots.repo.MemoryTree(self.files), url, target, self.at, names)

    def prepare_in_repo(self, names=None):
        return snapshots.prepare_in_repo(snapshots.repo.MemoryTree(self.files), names)

    def apply(self, pending):
        self.files.update(pending)

    def test_stale_snapshot_is_rebuilt_and_then_current(self):
        pending, report = self.prepare()
        self.assertEqual(report, [dict(skill="widget", baseline=BASE, source_changed=True, snapshot_stale=True)])
        updated = dict(pending)["docs/skills/widget.md"]
        self.assertIn("Compared with [upstream commit `{}`]({}/commit/{}).".format(TARGET[:12], MATT, TARGET), updated)
        self.assertIn("+Local workflow.\n", updated)
        self.apply(pending)
        self.assertEqual(self.prepare()[0], [])

    def test_rebuild_preserves_requirements_and_suffix_including_crlf(self):
        doc = "docs/skills/widget.md"
        self.files[doc] = self.files[doc].replace("\n", "\r\n")
        before = self.files[doc]
        after = dict(self.prepare()[0])[doc]
        self.assertEqual(before.split("### Diff\r\n", 1)[0], after.split("### Diff\r\n", 1)[0])
        self.assertEqual(before.split("### Additional notes", 1)[1], after.split("### Additional notes", 1)[1])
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

    def test_unrelated_commit_is_not_reported_as_source_change(self):
        self.commits[TARGET] = self.commits[BASE]
        pending, report = self.prepare()
        self.assertTrue(pending)
        self.assertFalse(report[0]["source_changed"])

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
        with self.assertRaisesRegex(ValueError, "no skills are adapted from or influenced by"):
            self.prepare(url="https://github.com/example-org/unused")

    def test_ambiguous_mapping_names_the_doc(self):
        doc = "docs/skills/widget.md"
        self.files[doc] = self.files[doc].replace("### Desired differences", "[duplicate]({}/blob/main/x/SKILL.md)\n\n"
                                                  "### Desired differences".format(MATT))
        with self.assertRaisesRegex(ValueError, "widget.md: .*unambiguous"):
            self.prepare()

    def test_missing_upstream_skill_names_the_doc_and_file(self):
        self.commits[TARGET] = snapshots.repo.MemoryTree({SOURCE + "/agents/openai.yaml": UPSTREAM_UI})
        with self.assertRaisesRegex(ValueError, "widget.md: .*example/SKILL.md"):
            self.prepare()

    def test_missing_upstream_metadata_is_diffed_from_nothing(self):
        self.commits = {commit: self.upstream(UPSTREAM_SKILL, ui=None) for commit in (BASE, TARGET)}
        pending, report = self.prepare()
        self.assertFalse(report[0]["source_changed"])
        updated = dict(pending)["docs/skills/widget.md"]
        self.assertIn("--- /dev/null\n+++ skills/widget/agents/openai.yaml\n@@ -0,0 +1,2 @@\n", updated)
        self.assertIn("--- upstream/{}/SKILL.md\n".format(SOURCE), updated)

    def test_missing_local_file_names_the_doc_and_file(self):
        del self.files["skills/widget/agents/openai.yaml"]
        with self.assertRaisesRegex(ValueError, "widget.md: .*skills/widget/agents/openai.yaml"):
            self.prepare()

    def test_missing_baseline_fails(self):
        self.files["docs/skills/widget.md"] = adaptation_doc("a" * 40)
        with self.assertRaisesRegex(ValueError, "a" * 40):
            self.prepare()

    def test_in_repo_snapshots_compare_with_the_source_in_the_same_tree(self):
        self.add_skill("variant", in_repo_doc("widget"))
        self.files["skills/variant/SKILL.md"] = "Variant workflow.\n"
        pending, report = self.prepare_in_repo()
        self.assertEqual(report, [dict(skill="variant", source="skills/widget", snapshot_stale=True)])
        updated = dict(pending)["docs/skills/variant.md"]
        self.assertIn("-Local workflow.\n+Variant workflow.\n", updated)
        self.assertIn("Compared with the working-tree [`widget`](../../skills/widget/SKILL.md) files.", updated)
        self.apply(pending)
        self.assertEqual(self.prepare_in_repo()[0], [])
        self.files["skills/widget/SKILL.md"] = "Edited source.\n"
        self.assertEqual(len(self.prepare_in_repo()[0]), 1)

    def test_in_repo_snapshots_skip_external_upstreams(self):
        self.add_skill("variant", in_repo_doc("widget"))
        self.assertEqual([r["skill"] for r in self.prepare_in_repo()[1]], ["variant"])
        with self.assertRaisesRegex(ValueError, "widget"):
            self.prepare_in_repo(["widget"])

    def test_in_repo_cycles_and_missing_sources_are_errors(self):
        for docs in [[("loop", "loop")], [("one", "two"), ("two", "one")], [("orphan", "missing")]]:
            with self.subTest(docs=docs):
                self.setUp()
                for name, source in docs:
                    self.add_skill(name, in_repo_doc(source))
                with self.assertRaisesRegex(ValueError, docs[0][0]):
                    self.prepare_in_repo()

    def test_unreadable_intent_doc_is_an_error_not_a_skipped_skill(self):
        class Unreadable(snapshots.repo.MemoryTree):
            def read(self, path):
                if path == "docs/skills/widget.md":
                    raise UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid start byte")
                return super().read(path)

        with self.assertRaisesRegex(ValueError, "widget.md: .*utf-8"):
            snapshots.adaptations(Unreadable(self.files))

    def test_a_cycle_elsewhere_does_not_block_a_selected_in_repo_snapshot(self):
        self.add_skill("variant", in_repo_doc("widget"))
        self.add_skill("loop", in_repo_doc("loop"))
        self.assertEqual([r["skill"] for r in self.prepare_in_repo(["variant"])[1]], ["variant"])
        with self.assertRaisesRegex(ValueError, "loop.md: in-repo adaptation cycle: loop -> loop"):
            self.prepare_in_repo()

    def test_original_skills_without_upstream_are_skipped(self):
        self.files["docs/skills/original.md"] = "# Original\n\nA workflow.\n\n## Invocation\n\nExplicit.\n"
        self.assertEqual([a.name for a in snapshots.adaptations(snapshots.repo.MemoryTree(self.files))], ["widget"])

    def add_loop(self, base="Loop.\n", target="Loop with a new limit.\n"):
        for commit, text in [(BASE, base), (TARGET, target)]:
            self.commits[commit] = snapshots.repo.MemoryTree(dict(self.commits[commit].files, **{LOOP + "/SKILL.md": text}))

    def test_influence_is_compared_and_repinned(self):
        self.add_loop()
        self.add_skill("council", influence_doc(BASE))
        pending, report = self.prepare(["council"])
        self.assertEqual(report, [dict(skill="council", influences=[dict(source=LOOP, pin=BASE, source_changed=True)],
                                       snapshot_stale=True)])
        updated = dict(pending)["docs/skills/council.md"]
        self.assertIn("{}/blob/{}/{}/SKILL.md".format(MATT, TARGET, LOOP), updated)
        self.assertNotIn("### Diff", updated)
        self.apply(pending)
        self.assertEqual(self.prepare(["council"])[0], [])

    def test_unchanged_influence_is_repinned_without_a_source_change(self):
        self.add_loop(target="Loop.\n")
        self.add_skill("council", influence_doc(BASE))
        pending, report = self.prepare(["council"])
        self.assertFalse(report[0]["influences"][0]["source_changed"])
        self.assertTrue(pending)

    def test_upstream_and_influence_from_one_repository_update_together(self):
        self.add_loop()
        self.files["docs/skills/widget.md"] = influence_doc(BASE, base=adaptation_doc(BASE))
        pending, report = self.prepare()
        self.assertEqual(report, [dict(skill="widget", baseline=BASE, source_changed=True,
                                       influences=[dict(source=LOOP, pin=BASE, source_changed=True)],
                                       snapshot_stale=True)])
        self.apply(pending)
        doc = snapshots.intent_docs.parse(self.files["docs/skills/widget.md"])
        self.assertEqual((doc.upstream.baseline, doc.influences[0].pin), (TARGET, TARGET))

    def test_local_refresh_at_the_baseline_leaves_pins_alone(self):
        self.add_loop()
        self.commits["a" * 40] = self.commits[TARGET]
        self.files["docs/skills/widget.md"] = influence_doc("a" * 40, base=adaptation_doc(BASE))
        pending, report = self.prepare(target=BASE)
        self.assertEqual(report[0]["influences"], [dict(source=LOOP, pin="a" * 40, source_changed=True)])
        self.assertIn("{}/blob/{}/{}/SKILL.md".format(MATT, "a" * 40, LOOP), dict(pending)["docs/skills/widget.md"])

    def test_influences_from_another_repository_are_left_alone(self):
        self.add_loop()
        self.files["docs/skills/widget.md"] = influence_doc(BASE, OTHER, base=adaptation_doc(BASE))
        self.assertEqual(self.prepare()[1], [dict(skill="widget", baseline=BASE, source_changed=True,
                                                  snapshot_stale=True)])
        pending, report = self.prepare(url=OTHER)
        self.assertEqual(report, [dict(skill="widget", influences=[dict(source=LOOP, pin=BASE, source_changed=True)],
                                       snapshot_stale=True)])
        self.assertIn("[baseline]({}/commit/{})".format(MATT, BASE), dict(pending)["docs/skills/widget.md"])

    def test_missing_influence_file_names_the_doc_and_file(self):
        self.add_loop()
        del self.commits[TARGET].files[LOOP + "/SKILL.md"]
        self.add_skill("council", influence_doc(BASE))
        with self.assertRaisesRegex(ValueError, "council.md: .*missing upstream file {}/SKILL.md".format(LOOP)):
            self.prepare(["council"])

    def test_missing_pin_names_the_commit(self):
        self.add_loop()
        self.add_skill("council", influence_doc("a" * 40))
        with self.assertRaisesRegex(ValueError, "council.md: .*" + "a" * 40):
            self.prepare(["council"])

    def test_patch_records_missing_final_newline(self):
        delta = snapshots.patch("before", "after", "source", "local")
        self.assertIn("-before\n\\ No newline at end of file\n", delta)
        self.assertIn("+after\n\\ No newline at end of file\n", delta)


class Plans(unittest.TestCase):
    """Command-line arguments resolve to one mode before anything runs."""

    def test_each_mode_resolves_its_options(self):
        self.assertEqual(snapshots.plan(["--status"]), snapshots.Status())
        self.assertEqual(snapshots.plan(["--upstream", MATT, "--record-check", TARGET]), snapshots.Record(MATT, TARGET))
        self.assertEqual(snapshots.plan(["--in-repo", "--skill", "a", "--skill", "b", "--write"]),
                         snapshots.InRepoSnapshots(["a", "b"], write=True))
        self.assertEqual(snapshots.plan(["--upstream", MATT, "--upstream-dir", "up", "--ref", "HEAD"]),
                         snapshots.ExternalSnapshots(MATT, Path("up"), "HEAD", None, write=False))

    def test_invalid_combinations_are_usage_errors(self):
        for argv, message in [
                (["--status", "--in-repo"], "--status and --record-check cannot be combined with snapshot options"),
                (["--status", "--skill", "widget"], "--status and --record-check cannot be combined"),
                (["--status", "--upstream", MATT], "omit --upstream"),
                (["--record-check", TARGET], "requires --upstream"),
                (["--record-check", TARGET, "--upstream", MATT, "--skill", "widget"], "cannot be combined"),
                (["--in-repo", "--upstream", MATT], "--in-repo cannot be combined"),
                (["--upstream-dir", "up", "--ref", "HEAD"], "requires --upstream"),
                (["--upstream", MATT, "--ref", "HEAD"], "requires --upstream, --upstream-dir, and --ref")]:
            with self.subTest(argv=argv), self.assertRaisesRegex(ValueError, message):
                snapshots.plan(argv)


class CommandLine(unittest.TestCase):
    """The CLI and the clone-local Check record against real Git repositories."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "local"
        self.upstream = Path(temporary.name) / "upstream"
        for root in (self.root, self.upstream):
            root.mkdir()
            self.git(root, "init", "-q")
            self.git(root, "config", "user.name", "Snapshot Test")
            self.git(root, "config", "user.email", "test@example.invalid")
        self.skill = self.upstream / SOURCE / "SKILL.md"
        self.skill.parent.mkdir(parents=True)
        self.skill.write_text(UPSTREAM_SKILL)
        ui = self.skill.parent / "agents/openai.yaml"
        ui.parent.mkdir()
        ui.write_text(UPSTREAM_UI)
        self.baseline = self.commit("Original skill")
        self.skill.write_text(self.skill.read_text() + "\nNew upstream behavior.\n")
        self.target = self.commit("Improve upstream skill")
        self.doc = self.add_adaptation("widget")
        self.now = datetime(2026, 11, 10, tzinfo=timezone.utc)

    def git(self, root, *args):
        return subprocess.check_output(["git", "-C", str(root), *args], stderr=subprocess.STDOUT).decode().strip()

    def commit(self, message):
        self.git(self.upstream, "add", ".")
        self.git(self.upstream, "commit", "-qm", message)
        return self.git(self.upstream, "rev-parse", "HEAD")

    def add_adaptation(self, name):
        local = self.root / "skills" / name
        (local / "agents").mkdir(parents=True)
        (local / "SKILL.md").write_text("Local workflow.\n")
        (local / "agents/openai.yaml").write_text('interface:\n  display_name: "Local"\n')
        doc = self.root / "docs/skills" / (name + ".md")
        doc.parent.mkdir(parents=True, exist_ok=True)
        doc.write_text(adaptation_doc(self.baseline))
        return doc

    def add_in_repo_adaptation(self, name, source):
        doc = self.add_adaptation(name)
        doc.write_text(in_repo_doc(source))
        return doc

    def cli(self, *args):
        return subprocess.run([sys.executable, snapshots.__file__, *args], cwd=self.root,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    def snapshot_cli(self, *args):
        return self.cli("--upstream", MATT, "--upstream-dir", str(self.upstream), "--ref", "HEAD", *args)

    def test_check_is_read_only_and_write_is_idempotent(self):
        original = self.doc.read_bytes()
        checked = self.snapshot_cli()
        self.assertEqual(checked.returncode, 1, checked.stderr)
        self.assertEqual(self.doc.read_bytes(), original)
        self.assertTrue(json.loads(checked.stdout)["skills"][0]["source_changed"])
        written = self.snapshot_cli("--write")
        self.assertEqual(written.returncode, 0, written.stderr)
        updated = self.doc.read_bytes()
        self.assertIn(self.target.encode(), updated)
        self.assertEqual(self.snapshot_cli().returncode, 0)
        self.assertEqual(self.snapshot_cli("--write").returncode, 0)
        self.assertEqual(self.doc.read_bytes(), updated)

    def test_in_repo_check_reads_the_working_tree_and_write_refreshes(self):
        doc = self.add_in_repo_adaptation("variant", "widget")
        (self.root / "skills/variant/SKILL.md").write_text("Variant workflow.\n")
        checked = self.cli("--in-repo")
        self.assertEqual(checked.returncode, 1, checked.stderr)
        self.assertEqual([s["skill"] for s in json.loads(checked.stdout)["skills"]], ["variant"])
        self.assertEqual(self.cli("--in-repo", "--write").returncode, 0)
        self.assertIn("+Variant workflow.\n", doc.read_text())
        self.assertEqual(self.cli("--in-repo").returncode, 0)

    def test_ambiguous_mapping_prevents_all_writes(self):
        other = self.add_adaptation("z-other")
        other.write_text(other.read_text().replace("### Desired differences", "[duplicate](https://github.com/mattpocock/skills/blob/main/other/SKILL.md)\n\n### Desired differences"))
        originals = [p.read_bytes() for p in (self.doc, other)]
        result = self.snapshot_cli("--write")
        self.assertEqual(result.returncode, 2)
        self.assertIn("unambiguous", result.stderr)
        self.assertEqual([p.read_bytes() for p in (self.doc, other)], originals)

    def test_missing_blob_is_an_error_without_writes(self):
        self.skill.unlink()
        self.commit("Remove skill")
        original = self.doc.read_bytes()
        result = self.snapshot_cli("--write")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(self.doc.read_bytes(), original)

    def test_missing_upstream_metadata_is_written_as_an_addition(self):
        (self.skill.parent / "agents/openai.yaml").unlink()
        self.commit("Remove metadata")
        result = self.snapshot_cli("--write")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--- /dev/null\n", self.doc.read_text())

    def test_invalid_ref_or_missing_baseline_fails_clearly(self):
        invalid = self.cli("--upstream", MATT, "--upstream-dir", str(self.upstream), "--ref", "no-such-ref")
        self.assertEqual(invalid.returncode, 2)
        self.doc.write_text(self.doc.read_text().replace(self.baseline, "a" * 40))
        self.assertEqual(self.snapshot_cli().returncode, 2)

    def status(self):
        result = self.cli("--status")
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_status_without_record_is_due_and_does_not_write(self):
        status = self.status()
        self.assertTrue(status["due"])
        self.assertEqual(status["skills"], ["widget"])
        self.assertFalse(snapshots.check_record.path(self.root).exists())

    def test_recorded_check_is_checkout_local_and_untracked(self):
        recorded = self.cli("--record-check", self.target, "--upstream", MATT)
        self.assertEqual(recorded.returncode, 0, recorded.stderr)
        self.assertEqual(json.loads(recorded.stdout)["upstream_sha"], self.target)
        self.assertFalse(self.status()["due"])
        state = snapshots.check_record.path(self.root)
        self.assertEqual(state.parent.resolve(), (self.root / ".git").resolve())
        self.assertNotIn("upstream-check.json", self.git(self.root, "ls-files", "--others", "--exclude-standard"))

    def test_linked_worktrees_share_the_record(self):
        self.git(self.root, "add", ".")
        self.git(self.root, "commit", "-qm", "Local skills")
        worktree = self.root.parent / "worktree"
        self.git(self.root, "worktree", "add", "-q", str(worktree))
        self.assertEqual(self.cli("--record-check", self.target, "--upstream", MATT).returncode, 0)
        self.assertEqual(snapshots.check_record.path(worktree).resolve(), snapshots.check_record.path(self.root).resolve())
        self.assertIn(MATT, snapshots.check_record.load(worktree))

    def test_unreadable_or_old_format_record_is_due(self):
        state = snapshots.check_record.path(self.root)
        for text in ["not json", json.dumps(dict(checked_at=self.now.isoformat(), upstream_sha=self.target, scope="x"))]:
            with self.subTest(text=text):
                state.write_text(text)
                self.assertTrue(self.status()["due"])

    def test_malformed_doc_is_an_error_not_a_due_check(self):
        self.doc.write_text(self.doc.read_text().replace("### Sources", "### Notes"))
        result = self.cli("--status")
        self.assertEqual(result.returncode, 2)
        self.assertIn("widget.md", result.stderr)

    def test_broken_doc_without_upstream_does_not_affect_status(self):
        (self.doc.parent / "draft.md").write_text("# Draft\n\nA skill in progress.\n")
        self.assertEqual(self.status()["skills"], ["widget"])

    def test_usage_and_record_errors_exit_2_without_writing(self):
        for args in [("--in-repo", "--upstream", MATT), ("--record-check", "short-sha", "--upstream", MATT)]:
            with self.subTest(args=args):
                result = self.cli(*args)
                self.assertEqual(result.returncode, 2)
                self.assertTrue(result.stderr)
        self.assertFalse(snapshots.check_record.path(self.root).exists())

if __name__ == "__main__":
    unittest.main()
