"""Read repository files from a tree: Git's index, the working directory, a commit, or memory.
Python 3.8+, standard library only.

Every tree exposes `paths()` (sorted POSIX paths relative to the root), `read(path)`
(UTF-8 text) and `link(path)` (a symlink's POSIX target, or None for anything else).
A missing path raises ValueError or OSError from `read`.
"""

import os
from pathlib import Path
import stat
import subprocess
import tempfile


def git(root, *args):
    """Run Git in `root` and return stdout as UTF-8 text; raise ValueError with Git's message on failure."""
    result = subprocess.run(["git", "-C", str(root), *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode:
        raise ValueError(result.stderr.decode("utf-8", errors="replace").strip())
    return result.stdout.decode("utf-8")


def git_list(root, *args):
    """Run a Git listing command with `-z` and return its entries."""
    return [entry for entry in git(root, *args, "-z").split("\0") if entry]


def toplevel(directory):
    """Return the root of the Git checkout containing `directory`."""
    return Path(git(directory, "rev-parse", "--show-toplevel").strip())


class IndexTree:
    """Files as staged in Git's index."""

    def __init__(self, root):
        self.root = Path(root)

    def paths(self):
        return sorted(git_list(self.root, "ls-files", "--cached"))

    def read(self, path):
        return git(self.root, "show", ":" + path)

    def link(self, path):
        listed = git(self.root, "ls-files", "--stage", "-z", "--", path)  # "MODE SHA STAGE\tPATH"
        return _git_link(listed, path, lambda: self.read(path))


class CommitTree:
    """Files as committed at one commit; `commit` is its full SHA. Raise ValueError for an unknown commit."""

    def __init__(self, root, ref):
        self.root = Path(root)
        self.commit = git(self.root, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}").strip()

    def paths(self):
        listed = git(self.root, "ls-tree", "-r", "--name-only", "-z", self.commit)
        return sorted(entry for entry in listed.split("\0") if entry)

    def read(self, path):
        return git(self.root, "show", "{}:{}".format(self.commit, path))

    def link(self, path):
        listed = git(self.root, "ls-tree", "-z", self.commit, "--", path)  # "MODE TYPE SHA\tPATH"
        return _git_link(listed, path, lambda: self.read(path))


def _git_link(listed, path, read):
    """Return the target of the symlink at `path` in NUL-separated Git listing `listed`, or None."""
    for entry in listed.split("\0"):
        info, _, listed = entry.partition("\t")
        if listed == path and info.startswith("120000 "):
            return read()
    return None


class MemoryTree:
    """Files held in memory as {path: text}, and symlinks as {path: target}."""

    def __init__(self, files, links=None):
        self.files = dict(files)
        self.links = dict(links or {})

    def paths(self):
        return sorted(self.files)

    def read(self, path):
        if path not in self.files:
            raise OSError("missing " + path)
        return self.files[path]

    def link(self, path):
        return self.links.get(path)


class WorkingTree:
    """Files in the working directory: tracked and untracked, excluding ignored and deleted files."""

    def __init__(self, root):
        self.root = Path(root)

    def paths(self):
        listed = git_list(self.root, "ls-files", "--cached", "--others", "--exclude-standard")
        return sorted({p for p in listed if (self.root / p).is_file()})

    def read(self, path):
        return (self.root / path).read_bytes().decode("utf-8")

    def link(self, path):
        # Windows stores relative targets with backslashes; Git and the other trees use slashes.
        full = self.root / path
        return os.readlink(str(full)).replace("\\", "/") if full.is_symlink() else None


def atomic_write(path, content):
    """Replace the file at `path` with UTF-8 `content` in one step, keeping its permissions."""
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(content.encode("utf-8"))
    try:
        if path.exists():
            temporary.chmod(stat.S_IMODE(path.stat().st_mode))
        os.replace(str(temporary), str(path))
    finally:
        if temporary.exists():
            temporary.unlink()
