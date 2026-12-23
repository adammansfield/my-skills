"""Read repository files from a tree: Git's index, the working directory, a commit, or memory.
Python 3.9+, standard library only.

Every tree exposes `paths()` (sorted POSIX paths relative to the root), `read(path)`
(UTF-8 text) and `link(path)` (a symlink's POSIX target, or None for anything else).
A missing path raises ValueError or OSError from `read`. Every tree is a context manager
whose `close()` ends any Git process it started.
"""

import os
from pathlib import Path
import stat
import subprocess
import tempfile
import weakref


def git(root, *args, input=None, errors="strict"):
    """Run Git in `root`, with optional text `input`, and return stdout as UTF-8 text decoded with
    `errors`; raise ValueError with Git's message on failure."""
    result = subprocess.run(
        ["git", "-C", str(root), *args],
        input=None if input is None else input.encode("utf-8"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if result.returncode:
        raise ValueError(result.stderr.decode("utf-8", errors="replace").strip())
    return result.stdout.decode("utf-8", errors=errors)


def git_list(root, *args):
    """Run a Git listing command with `-z` and return its entries."""
    return [entry for entry in git(root, *args, "-z").split("\0") if entry]


def toplevel(directory):
    """Return the root of the Git checkout containing `directory`."""
    return Path(git(directory, "rev-parse", "--show-toplevel").strip())


class Objects:
    """Blob contents read through one `git cat-file --batch` process, started on the first read.

    Close it, or use it as a context manager, to end the process; Windows keeps a repository's
    files locked while it runs. Garbage collection closes a forgotten one.
    """

    def __init__(self, root):
        self.root = Path(root)
        self._process = None
        self._finalizer = None

    def read(self, sha):
        """Return the bytes of blob `sha`; raise ValueError when it is missing or not a blob."""
        if self._process is None:
            self._process = subprocess.Popen(
                ["git", "-C", str(self.root), "cat-file", "--batch"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
            )
            self._finalizer = weakref.finalize(self, _stop, self._process)
        self._process.stdin.write(sha.encode("ascii") + b"\n")
        self._process.stdin.flush()
        header = (
            self._process.stdout.readline().decode("utf-8", errors="replace").split()
        )
        if len(header) != 3:  # "SHA missing", or the process died.
            raise ValueError("no object {} in {}".format(sha, self.root))
        content = self._process.stdout.read(int(header[2]) + 1)[:-1]
        if header[1] != "blob":
            raise ValueError("object {} is a {}, not a file".format(sha, header[1]))
        return content

    def close(self):
        if self._finalizer is not None:
            self._finalizer()
        self._process = self._finalizer = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def _stop(process):
    process.stdin.close()
    process.stdout.close()
    process.wait()


class _Tree:
    """A context manager whose `close` ends any process the tree started."""

    def close(self):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


class _GitTree(_Tree):
    """A tree listed once from Git, with each entry's mode and blob SHA, whose files are read through
    `objects`. A tree that creates its own Objects closes them in `close`."""

    def __init__(self, root, objects=None):
        self.root = Path(root)
        self._objects, self._owns = (
            (objects, False) if objects is not None else (Objects(self.root), True)
        )
        self._listing = None

    def _entries(self):
        """Return {path: (mode, SHA, stage)} from the subclass's listing, which runs once."""
        if self._listing is None:
            self._listing = {}
            for (
                path,
                mode,
                sha,
                stage,
            ) in self._list():  # A path is either at stage 0 or unmerged.
                self._listing[path] = (mode, sha, stage)
        return self._listing

    def paths(self):
        return sorted(self._entries())

    def read(self, path):
        entry = self._entries().get(path)
        if entry is None:
            raise ValueError("missing " + path)
        mode, sha, stage = entry
        if stage:
            raise ValueError("unmerged " + path)
        if mode == "160000":
            raise ValueError("submodule {} is not a file".format(path))
        return self._objects.read(sha).decode("utf-8")

    def link(self, path):
        entry = self._entries().get(path)
        return self.read(path) if entry and entry[0] == "120000" else None

    def close(self):
        if self._owns:
            self._objects.close()


class IndexTree(_GitTree):
    """Files as staged in Git's index; unmerged paths are listed but cannot be read."""

    def _list(self):
        for entry in git_list(
            self.root, "ls-files", "--stage"
        ):  # "MODE SHA STAGE\tPATH"
            info, _, path = entry.partition("\t")
            mode, sha, stage = info.split()
            yield path, mode, sha, int(stage)


class CommitTree(_GitTree):
    """Files as committed at one commit; `commit` is its full SHA. Raise ValueError for an unknown commit."""

    def __init__(self, root, ref, objects=None):
        super().__init__(root, objects)
        self.commit = git(
            self.root, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}"
        ).strip()

    def _list(self):
        for entry in git_list(
            self.root, "ls-tree", "-r", self.commit
        ):  # "MODE TYPE SHA\tPATH"
            info, _, path = entry.partition("\t")
            mode, _, sha = info.split()
            yield path, mode, sha, 0


class MemoryTree(_Tree):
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


class WorkingTree(_Tree):
    """Files in the working directory: tracked and untracked, excluding ignored and deleted files."""

    def __init__(self, root):
        self.root = Path(root)

    def paths(self):
        listed = git_list(
            self.root, "ls-files", "--cached", "--others", "--exclude-standard"
        )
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
