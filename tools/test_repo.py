# pyright: standard
"""Exercise the Git index and working-directory tree adapters against real Git."""

import importlib.machinery
import importlib.util
import subprocess
import tempfile
import unittest
import unittest.mock
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "repo", Path(__file__).with_name("repo.py")
)
if SPEC is None or not isinstance(SPEC.loader, importlib.machinery.SourceFileLoader):
    raise ImportError("cannot load repo.py")
repo = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(repo)


class Trees(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.git("init", "-q")
        self.write("skills/example/SKILL.md", "staged\n")
        self.git("add", ".")
        self.index, self.working = (
            repo.IndexTree(self.root),
            repo.WorkingTree(self.root),
        )
        self.addCleanup(
            self.index.close
        )  # Runs before the directory cleanup: Windows locks open files.

    def git(self, *args):
        return subprocess.check_output(
            ["git", "-C", str(self.root), *args]  # noqa: S607 - Git from PATH, as in repo
        )

    def write(self, path, text):
        (self.root / path).parent.mkdir(parents=True, exist_ok=True)
        (self.root / path).write_bytes(text.encode())

    def test_index_reads_staged_content_and_working_reads_files(self):
        self.write("skills/example/SKILL.md", "unstaged\n")
        self.assertEqual(self.index.read("skills/example/SKILL.md"), "staged\n")
        self.assertEqual(self.working.read("skills/example/SKILL.md"), "unstaged\n")

    def test_untracked_files_are_only_in_the_working_tree(self):
        self.write("docs/skills/new.md", "new\n")
        self.assertNotIn("docs/skills/new.md", self.index.paths())
        self.assertIn("docs/skills/new.md", self.working.paths())

    def test_staged_deletion_leaves_the_index(self):
        self.git("rm", "-q", "--cached", "skills/example/SKILL.md")
        self.assertNotIn("skills/example/SKILL.md", self.index.paths())
        self.assertIn("skills/example/SKILL.md", self.working.paths())

    def test_ignored_and_deleted_files_are_not_working_paths(self):
        self.write(".gitignore", "scratch/\n")
        self.write("scratch/docs.md", "ignored\n")
        self.git("add", ".gitignore")
        (self.root / "skills/example/SKILL.md").unlink()
        self.assertEqual(self.working.paths(), [".gitignore"])

    def test_git_metadata_is_not_a_working_path(self):
        self.assertFalse([p for p in self.working.paths() if p.startswith(".git/")])

    def test_missing_paths_raise(self):
        for tree in (self.index, self.working):
            with (
                self.subTest(tree=type(tree).__name__),
                self.assertRaises((ValueError, OSError)),
            ):
                tree.read("missing.md")

    def test_git_returns_text(self):
        self.assertEqual(
            repo.git(self.root, "show", ":skills/example/SKILL.md"), "staged\n"
        )

    def test_git_list_splits_nul_separated_output(self):
        self.write("with space.md", "x\n")
        self.git("add", ".")
        self.assertEqual(
            repo.git_list(self.root, "ls-files"),
            ["skills/example/SKILL.md", "with space.md"],
        )
        self.assertEqual(repo.git_list(self.root, "diff", "--name-only"), [])

    def test_toplevel_finds_the_root_from_a_subdirectory(self):
        self.assertEqual(repo.toplevel(self.root / "skills"), self.root.resolve())

    def test_commit_tree_reads_committed_files_at_its_commit(self):
        self.git(
            "-c",
            "user.name=T",
            "-c",
            "user.email=t@example.invalid",
            "commit",
            "-qm",
            "First",
        )
        first = self.git("rev-parse", "HEAD").decode().strip()
        self.write("skills/example/SKILL.md", "second\n")
        self.write("docs/skills/example.md", "doc\n")
        self.git("add", ".")
        self.git(
            "-c",
            "user.name=T",
            "-c",
            "user.email=t@example.invalid",
            "commit",
            "-qm",
            "Second",
        )
        self.write("skills/example/SKILL.md", "uncommitted\n")
        tree = repo.CommitTree(self.root, "HEAD~1")
        self.assertEqual(tree.commit, first)
        self.assertEqual(tree.paths(), ["skills/example/SKILL.md"])
        self.assertEqual(tree.read("skills/example/SKILL.md"), "staged\n")
        self.assertEqual(
            repo.CommitTree(self.root, "HEAD").read("skills/example/SKILL.md"),
            "second\n",
        )
        with self.assertRaises(ValueError):
            tree.read("docs/skills/example.md")

    def test_commit_tree_rejects_unknown_commits(self):
        for ref in ("no-such-ref", "a" * 40, "--all"):
            with self.subTest(ref=ref), self.assertRaises(ValueError):
                repo.CommitTree(self.root, ref)

    def test_index_and_commit_trees_read_symlink_targets(self):
        # Stage the link directly so the test needs no permission to create symlinks.
        blob = (
            subprocess.run(
                ["git", "-C", str(self.root), "hash-object", "-w", "--stdin"],  # noqa: S607 - Git from PATH, as in repo
                input=b"skills/example",
                stdout=subprocess.PIPE,
                check=True,
            )
            .stdout.decode()
            .strip()
        )
        self.git("update-index", "--add", "--cacheinfo", f"120000,{blob},link")
        self.git(
            "-c",
            "user.name=T",
            "-c",
            "user.email=t@example.invalid",
            "commit",
            "-qm",
            "Link",
        )
        for tree in (self.index, repo.CommitTree(self.root, "HEAD")):
            with self.subTest(tree=type(tree).__name__):
                self.assertEqual(tree.link("link"), "skills/example")
                for path in ("skills", "skills/example/SKILL.md", "missing"):
                    self.assertIsNone(tree.link(path), path)

    def test_working_tree_reads_symlink_targets_with_slashes(self):
        try:
            (self.root / "link").symlink_to(
                Path("skills", "example"), target_is_directory=True
            )
        except OSError:
            self.skipTest("this account cannot create symlinks")
        self.assertEqual(self.working.link("link"), "skills/example")
        for path in ("skills", "skills/example/SKILL.md", "missing"):
            self.assertIsNone(self.working.link(path), path)

    def test_memory_tree_holds_files_without_git(self):
        tree = repo.MemoryTree({"b.md": "b\n", "a.md": "a\n"}, {"link": "a.md"})
        self.assertEqual(tree.paths(), ["a.md", "b.md"])
        self.assertEqual(tree.read("a.md"), "a\n")
        self.assertEqual(tree.link("link"), "a.md")
        self.assertIsNone(tree.link("a.md"))
        with self.assertRaises(OSError):
            tree.read("missing.md")

    def test_git_trees_read_many_files_with_two_git_processes(self):
        names = [f"skills/s{n}/SKILL.md" for n in range(6)]
        for name in names:
            self.write(name, name + "\n")
        self.git("add", ".")
        self.git(
            "-c",
            "user.name=T",
            "-c",
            "user.email=t@example.invalid",
            "commit",
            "-qm",
            "Many",
        )
        real = subprocess.Popen
        for make in (
            lambda: repo.IndexTree(self.root),
            lambda: repo.CommitTree(self.root, "HEAD"),
        ):
            started = []
            with (
                unittest.mock.patch.object(
                    repo.subprocess,
                    "Popen",
                    # Used only within this iteration, so the late binding is safe.
                    side_effect=lambda *a, **k: started.append(a) or real(*a, **k),  # noqa: B023
                ),
                make() as tree,
            ):
                started.clear()  # Resolving a commit is not a read.
                self.assertIn(names[0], tree.paths())
                self.assertEqual(
                    [tree.read(name) for name in names],
                    [name + "\n" for name in names],
                )
                self.assertIsNone(tree.link(names[0]))
            with self.subTest(tree=type(tree).__name__):
                self.assertEqual(len(started), 2, started)

    def test_unmerged_and_submodule_entries_are_not_readable_files(self):
        blob = self.git("hash-object", "-w", "skills/example/SKILL.md").decode().strip()
        entries = "".join(
            f"100644 {blob} {stage}\tconflict.md\n" for stage in (1, 2, 3)
        )
        entries += "160000 {} 0\tvendor\n".format("a" * 40)
        subprocess.run(
            ["git", "-C", str(self.root), "update-index", "--index-info"],  # noqa: S607 - Git from PATH, as in repo
            input=entries.encode(),
            check=True,
        )
        with repo.IndexTree(self.root) as tree:
            self.assertIn("conflict.md", tree.paths())
            for path in ("conflict.md", "vendor"):
                with self.subTest(path=path), self.assertRaises(ValueError):
                    tree.read(path)
            self.assertEqual(tree.read("skills/example/SKILL.md"), "staged\n")

    def test_git_errors_carry_git_messages(self):
        with self.assertRaises(ValueError) as raised:
            repo.git(self.root, "rev-parse", "--verify", "no-such-ref")
        self.assertIn("fatal:", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
