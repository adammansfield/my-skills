"""Read repository files from a tree: Git's index, the working directory, a commit, or
memory. Python 3.9+, standard library only.

Every tree exposes `paths()` (sorted POSIX paths relative to the root), `read(path)`
(UTF-8 text) and `link(path)` (a symlink's POSIX target, or None for anything else).
A missing path raises ValueError or OSError from `read`. Every tree is a context manager
whose `close()` ends any Git process it started.
"""

from __future__ import annotations

import os
import stat
import subprocess
import tempfile
import weakref
from pathlib import Path
from typing import IO, TYPE_CHECKING, Protocol, TypeVar

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping

# typing.Self is Python 3.11+, and typing_extensions is not in the standard library.
_Self = TypeVar("_Self")


class Tree(Protocol):
    """What every tree here provides, for code that reads any of them."""

    def paths(self) -> list[str]: ...

    def read(self, path: str) -> str: ...

    def link(self, path: str) -> str | None: ...


def git(
    root: str | os.PathLike[str],
    *args: str,
    input: str | None = None,  # noqa: A002 - mirrors subprocess.run; callers pass it by name
    errors: str = "strict",
) -> str:
    """Run Git in `root`, with optional text `input`, and return stdout as UTF-8 text
    decoded with `errors`; raise ValueError with Git's message on failure."""
    result = subprocess.run(
        ["git", "-C", str(root), *args],  # noqa: S607 - Git is found on PATH by design
        input=None if input is None else input.encode("utf-8"),
        capture_output=True,
        check=False,
    )
    if result.returncode:
        raise ValueError(result.stderr.decode("utf-8", errors="replace").strip())
    return result.stdout.decode("utf-8", errors=errors)


def git_list(root: str | os.PathLike[str], *args: str) -> list[str]:
    """Run a Git listing command with `-z` and return its entries."""
    return [entry for entry in git(root, *args, "-z").split("\0") if entry]


def toplevel(directory: str | os.PathLike[str]) -> Path:
    """Return the root of the Git checkout containing `directory`."""
    return Path(git(directory, "rev-parse", "--show-toplevel").strip())


class Objects:
    """Blob contents read through one `git cat-file --batch` process, started on the
    first read.

    Close it, or use it as a context manager, to end the process; Windows keeps a
    repository's files locked while it runs. Garbage collection closes a forgotten one.
    """

    def __init__(self, root: str | os.PathLike[str]) -> None:
        self.root = Path(root)
        self._process: subprocess.Popen[bytes] | None = None
        self._finalizer: weakref.finalize[[subprocess.Popen[bytes]], Objects] | None
        self._finalizer = None

    def read(self, sha: str) -> bytes:
        """Return the bytes of blob `sha`; raise ValueError when it is missing or not a
        blob."""
        if self._process is None:
            self._process = subprocess.Popen(
                ["git", "-C", str(self.root), "cat-file", "--batch"],  # noqa: S607 - Git is found on PATH by design
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
            )
            self._finalizer = weakref.finalize(self, _stop, self._process)
        stdin, stdout = _pipes(self._process)
        stdin.write(sha.encode("ascii") + b"\n")
        stdin.flush()
        header = stdout.readline().decode("utf-8", errors="replace").split()
        if len(header) != 3:  # "SHA missing", or the process died.
            raise ValueError(f"no object {sha} in {self.root}")
        content = stdout.read(int(header[2]) + 1)[:-1]
        if header[1] != "blob":
            raise ValueError(f"object {sha} is a {header[1]}, not a file")
        return content

    def close(self) -> None:
        if self._finalizer is not None:
            self._finalizer()
        self._process = self._finalizer = None

    def __enter__(self: _Self) -> _Self:  # noqa: PYI019 - see _Self
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


def _pipes(process: subprocess.Popen[bytes]) -> tuple[IO[bytes], IO[bytes]]:
    """Return the stdin and stdout of a process started with both piped."""
    if process.stdin is None or process.stdout is None:
        raise ValueError("the process was started without pipes")
    return process.stdin, process.stdout


def _stop(process: subprocess.Popen[bytes]) -> None:
    stdin, stdout = _pipes(process)
    stdin.close()
    stdout.close()
    process.wait()


class _Tree:
    """A context manager whose `close` ends any process the tree started."""

    def close(self) -> None:
        pass

    def __enter__(self: _Self) -> _Self:  # noqa: PYI019 - see _Self
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


class _GitTree(_Tree):
    """A tree listed once from Git, with each entry's mode and blob SHA, whose files are
    read through `objects`. A tree that creates its own Objects closes them in
    `close`."""

    def __init__(
        self, root: str | os.PathLike[str], objects: Objects | None = None
    ) -> None:
        self.root = Path(root)
        self._objects, self._owns = (
            (objects, False) if objects is not None else (Objects(self.root), True)
        )
        self._listing: dict[str, tuple[str, str, int]] | None = None

    def _list(self) -> Iterator[tuple[str, str, str, int]]:
        """Yield (path, mode, SHA, stage) for each entry; subclasses list them."""
        raise NotImplementedError

    def _entries(self) -> dict[str, tuple[str, str, int]]:
        """Return {path: (mode, SHA, stage)} from the subclass's listing, which runs
        once."""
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

    def paths(self) -> list[str]:
        return sorted(self._entries())

    def read(self, path: str) -> str:
        entry = self._entries().get(path)
        if entry is None:
            raise ValueError("missing " + path)
        mode, sha, stage = entry
        if stage:
            raise ValueError("unmerged " + path)
        if mode == "160000":
            raise ValueError(f"submodule {path} is not a file")
        return self._objects.read(sha).decode("utf-8")

    def link(self, path: str) -> str | None:
        entry = self._entries().get(path)
        return self.read(path) if entry and entry[0] == "120000" else None

    def close(self) -> None:
        if self._owns:
            self._objects.close()


class IndexTree(_GitTree):
    """Files as staged in Git's index; unmerged paths are listed but cannot be read."""

    def _list(self) -> Iterator[tuple[str, str, str, int]]:
        for entry in git_list(
            self.root, "ls-files", "--stage"
        ):  # "MODE SHA STAGE\tPATH"
            info, _, path = entry.partition("\t")
            mode, sha, stage = info.split()
            yield path, mode, sha, int(stage)


class CommitTree(_GitTree):
    """Files as committed at one commit; `commit` is its full SHA. Raise ValueError for
    an unknown commit."""

    def __init__(
        self, root: str | os.PathLike[str], ref: str, objects: Objects | None = None
    ) -> None:
        super().__init__(root, objects)
        self.commit = git(
            self.root, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}"
        ).strip()

    def _list(self) -> Iterator[tuple[str, str, str, int]]:
        for entry in git_list(
            self.root, "ls-tree", "-r", self.commit
        ):  # "MODE TYPE SHA\tPATH"
            info, _, path = entry.partition("\t")
            mode, _, sha = info.split()
            yield path, mode, sha, 0


class MemoryTree(_Tree):
    """Files held in memory as {path: text}, and symlinks as {path: target}."""

    def __init__(
        self, files: Mapping[str, str], links: Mapping[str, str] | None = None
    ) -> None:
        self.files = dict(files)
        self.links = dict(links or {})

    def paths(self) -> list[str]:
        return sorted(self.files)

    def read(self, path: str) -> str:
        if path not in self.files:
            raise OSError("missing " + path)
        return self.files[path]

    def link(self, path: str) -> str | None:
        return self.links.get(path)


class WorkingTree(_Tree):
    """Files in the working directory: tracked and untracked, excluding ignored and
    deleted files."""

    def __init__(self, root: str | os.PathLike[str]) -> None:
        self.root = Path(root)

    def paths(self) -> list[str]:
        listed = git_list(
            self.root, "ls-files", "--cached", "--others", "--exclude-standard"
        )
        return sorted({p for p in listed if (self.root / p).is_file()})

    def read(self, path: str) -> str:
        return (self.root / path).read_bytes().decode("utf-8")

    def link(self, path: str) -> str | None:
        # Windows stores relative targets with backslashes; Git and the other trees use
        # slashes.
        full = self.root / path
        if not full.is_symlink():
            return None
        # Path.readlink would normalize the target, dropping a "./" or trailing slash.
        return os.readlink(str(full)).replace("\\", "/")  # noqa: PTH115 - keep the raw target


def atomic_write(path: Path, content: str) -> None:
    """Replace the file at `path` with UTF-8 `content` in one step, keeping its
    permissions."""
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(content.encode("utf-8"))
    try:
        if path.exists():
            temporary.chmod(stat.S_IMODE(path.stat().st_mode))
        temporary.replace(path)
    finally:
        if temporary.exists():
            temporary.unlink()
