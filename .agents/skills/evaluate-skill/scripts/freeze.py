# pyright: strict
"""Copy named skill folders into a new private temporary directory. Run at repo root."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from collections.abc import Iterable


class File(NamedTuple):
    name: str
    data: bytes
    executable: bool


def git(*args: str) -> bytes:
    program = shutil.which("git")
    if not program:
        raise ValueError("Git is required")
    return subprocess.run(
        [program, *args], check=True, capture_output=True, timeout=30
    ).stdout


def committed(sha: str, paths: list[str]) -> Iterable[File]:
    tree = git("ls-tree", "-rz", sha, "--", *paths)
    for entry in tree.decode().split("\0"):
        if entry:
            metadata, name = entry.split("\t", 1)
            mode, _, blob = metadata.split()
            if mode not in {"100644", "100755"}:
                raise ValueError(f"Expected a regular file at {name}")
            yield File(name, git("cat-file", "blob", blob), mode == "100755")


def working(paths: list[str]) -> Iterable[File]:
    if git("ls-files", "-u", "--", *paths):
        raise ValueError("Resolve conflicting files before freezing")
    names = git(
        "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", *paths
    )
    for name in sorted(set(names.decode().split("\0")) - {""}):
        path = Path(name)
        if path.resolve() != Path.cwd() / path or path.is_symlink():
            raise ValueError(f"Refusing link at {name}")
        if path.exists():
            if not path.is_file():
                raise ValueError(f"Expected a regular file at {name}")
            yield File(name, path.read_bytes(), bool(path.stat().st_mode & 0o111))


def write_file(directory: Path, file: File) -> None:
    dest = directory / file.name
    if directory not in dest.resolve().parents or "\\" in file.name:
        raise ValueError("Unsafe snapshot path")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("xb") as stream:
        stream.write(file.data)
    if file.executable:
        dest.chmod(0o700)


def freeze(paths: list[str], ref: str | None) -> dict[str, object]:
    if ref == "":
        raise ValueError("Expected a nonempty revision")
    if git("rev-parse", "--show-prefix").strip():
        raise ValueError("Run at repository root")
    if not all(re.fullmatch(r"(?:\.agents/)?skills/[\w-]+", name) for name in paths):
        raise ValueError("Use skills/NAME or .agents/skills/NAME")
    sha = (
        git("rev-parse", "--verify", "--end-of-options", (ref or "HEAD") + "^{commit}")
        .decode()
        .strip()
    )
    files = list(committed(sha, paths) if ref else working(paths))
    names = {file.name for file in files}
    for path in paths:
        if f"{path}/SKILL.md" not in names:
            raise ValueError(f"Missing {path}/SKILL.md")
    parent = Path(tempfile.gettempdir()).resolve()
    if Path.cwd() == parent or Path.cwd() in parent.parents:
        raise ValueError("Choose a temporary directory outside the repository")
    directory = Path(tempfile.mkdtemp(prefix="skill-", dir=parent))
    hashes: dict[str, str] = {}
    try:
        for file in files:
            write_file(directory, file)
            hashes[file.name] = hashlib.sha256(file.data).hexdigest()
    except (OSError, ValueError):
        shutil.rmtree(directory)
        raise
    return {
        "directory": str(directory),
        "commit": sha,
        "worktree": ref is None,
        "files": hashes,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--ref")
    source.add_argument("--worktree", action="store_true")
    args = parser.parse_args()
    try:
        print(json.dumps(freeze(args.paths, args.ref)))
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
