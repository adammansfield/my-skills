#!/usr/bin/env python3
"""Link this checkout's skills into local agent skill folders, using Python 3.9+ and
only the standard library.

Each `skills/NAME` is linked from the hub (`~/.agents/skills/NAME`), and each hub entry
from every agent folder, so edits in the checkout are live. Links left by renamed or
removed skills are removed. Real folders and links to elsewhere are reported and left in
place. On Windows, a directory junction is used when creating a symlink is not
permitted.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable

if sys.platform == "win32":
    import _winapi

REPO = Path(__file__).resolve().parents[4]


def link_target(path: Path) -> Path | None:
    """Return the absolute target of a symlink or junction at `path`, or None for
    anything else."""
    try:
        # Path.readlink would wrap the raw target, which may carry a \\?\ prefix.
        target = os.readlink(str(path))  # noqa: PTH115 - keep the raw target text
    except (OSError, ValueError):
        return None
    target = target.removeprefix("\\\\?\\")
    return Path(os.path.normpath(path.parent / target))


def make_link(path: Path, target: Path) -> None:
    try:
        path.symlink_to(target, target_is_directory=True)
    except OSError:
        if sys.platform != "win32":
            raise
        _winapi.CreateJunction(str(target), str(path))


def remove_link(path: Path) -> None:
    try:
        path.unlink()
    except OSError:
        path.rmdir()  # Windows removes directory symlinks and junctions with rmdir.


def inside(path: Path, folder: Path) -> bool:
    return os.path.normcase(str(path)).startswith(
        os.path.normcase(str(folder)) + os.sep
    )


def _absolute(path: str | os.PathLike[str]) -> Path:
    """Return `path` made absolute and normalized, without following links."""
    # Path.resolve would follow links, and Path.absolute would keep ".." parts.
    return Path(os.path.abspath(str(path)))  # noqa: PTH100 - see above


class _Run:
    """One sync's skills and mode, collecting its actions and warnings."""

    def __init__(self, skills: list[str], *, dry_run: bool) -> None:
        self.skills, self.dry_run = skills, dry_run
        self.actions: list[str] = []
        self.warnings: list[str] = []

    def ensure(self, path: Path, target: Path) -> None:
        current = link_target(path)
        if current is not None and os.path.normcase(str(current)) == os.path.normcase(
            str(target)
        ):
            return
        if current is not None or path.exists():
            self.warnings.append(
                "skipped {}: already exists as {}".format(
                    path, current or "a real folder"
                )
            )
            return
        self.actions.append(f"link {path} -> {target}")
        if not self.dry_run:
            path.parent.mkdir(parents=True, exist_ok=True)
            make_link(path, target)

    def prune(self, folder: Path, owned: Path) -> None:
        for path in sorted(folder.iterdir()) if folder.is_dir() else []:
            target = link_target(path)
            if (
                target is not None
                and inside(target, owned)
                and target.name not in self.skills
                and not target.exists()
            ):
                self.actions.append(f"remove {path} (missing {target})")
                if not self.dry_run:
                    remove_link(path)


def sync(
    repo: str | os.PathLike[str],
    hub: str | os.PathLike[str],
    agent_dirs: Iterable[str | os.PathLike[str]],
    dry_run: bool = False,  # noqa: FBT001, FBT002 - callers, tests included, pass it by position
) -> tuple[list[str], list[str]]:
    """Link repo skills through `hub` into each of `agent_dirs`; return (actions,
    warnings) as strings."""
    repo, hub = _absolute(repo), _absolute(hub)
    skills = sorted(p.parent.name for p in (repo / "skills").glob("*/SKILL.md"))
    run = _Run(skills, dry_run=dry_run)
    run.prune(hub, repo / "skills")
    for name in skills:
        run.ensure(hub / name, repo / "skills" / name)
    for agent_dir in agent_dirs:
        folder = _absolute(agent_dir)
        run.prune(folder, hub)
        for name in skills:
            run.ensure(folder / name, hub / name)
    return run.actions, run.warnings


def default_agent_dirs() -> list[Path]:
    config = os.environ.get("CLAUDE_CONFIG_DIR")
    return [Path(config) / "skills" if config else Path.home() / ".claude" / "skills"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--hub",
        type=Path,
        default=Path.home() / ".agents" / "skills",
        help="folder that links to the checkout (default: ~/.agents/skills)",
    )
    parser.add_argument(
        "--agent-dir",
        type=Path,
        action="append",
        help="agent skills folder to link into; repeatable "
        "(default: $CLAUDE_CONFIG_DIR/skills, else ~/.claude/skills)",
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="report changes without making them"
    )
    args = parser.parse_args()
    actions, warnings = sync(
        REPO, args.hub, args.agent_dir or default_agent_dirs(), args.dry_run
    )
    for line in actions:
        print(("would " if args.dry_run else "") + line)
    for line in warnings:
        print(line, file=sys.stderr)
    if not actions:
        print("Links are current.")
    return 1 if warnings else 0


if __name__ == "__main__":
    sys.exit(main())
