#!/usr/bin/env python3
"""Check skill metadata and intent docs using Python 3.9+ and Git, without
dependencies."""

from __future__ import annotations

import argparse
import ast
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, NamedTuple

import catalog
import upstream_snapshots
from catalog import SKILLS, skill_path
from intent_docs import EXTERNAL
from repo import IndexTree, WorkingTree, git_list, toplevel

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from repo import Tree

# The README's workflow stages, in table order. AGENTS.md lists the same stages.
README_STAGES = (
    "Understand",
    "Design",
    "Build",
    "Review",
    "Integrate",
    "Wrap up",
    "End to end",
    "Support",
)
# Claude Code reads project skills only from .claude/skills, so it links to the
# internal skills.
CLAUDE_SKILLS, CLAUDE_TARGET = ".claude/skills", "../.agents/skills"


def check(tree: Tree) -> list[str]:
    """Return error strings for the skills and intent docs in `tree` (see repo)."""
    skill_catalog = catalog.read(tree)
    misplaced = [
        path for path, _ in skill_catalog.problems if path.endswith("/SKILL.md")
    ]
    if not (skill_catalog.skills or skill_catalog.internal or misplaced):
        return ["no skills found"]
    problems = (
        skill_catalog.problems
        + _metadata_errors(skill_catalog)
        + _claude_link_errors(tree, skill_catalog)
        + _coverage_errors(tree, skill_catalog)
        + _doc_errors(skill_catalog)
        + _in_repo_errors(tree, skill_catalog)
    )
    return [f"{path}: {message}" for path, message in problems]


def _metadata_errors(skill_catalog: catalog.Catalog) -> list[tuple[str, str]]:
    errors: list[tuple[str, str]] = []
    for skill in list(skill_catalog.skills.values()) + list(
        skill_catalog.internal.values()
    ):
        try:
            _check_metadata(skill)
        except ValueError as error:  # noqa: PERF203 - one check per skill
            errors.append((skill.path, str(error)))
    return errors


def require_text(fields: Mapping[tuple[str, ...], object], key: tuple[str, ...]) -> str:
    value = fields.get(key)
    if not isinstance(value, str) or not value.strip():
        message = "{} must be a nonempty string".format(".".join(key))
        raise ValueError(message)
    return value


def _check_metadata(skill: catalog.Skill) -> None:
    meta, ui = skill.fields, skill.ui
    disabled = None
    if meta is not None:
        name = require_text(meta, ("name",))
        if name != skill.name or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
            raise ValueError(
                "name must match its directory and use lowercase words separated by "
                "hyphens"
            )
        require_text(meta, ("description",))
        disabled = meta.get(("disable-model-invocation",), False)
        if type(disabled) is not bool:
            raise ValueError("disable-model-invocation must be a boolean")
    if ui is not None:
        require_text(ui, ("interface", "display_name"))
        description = require_text(ui, ("interface", "short_description"))
        if not 25 <= len(description) <= 64:
            # The en dash is the intended range punctuation.
            raise ValueError("short_description must contain 25–64 characters")  # noqa: RUF001
        implicit = ui.get(("policy", "allow_implicit_invocation"), True)
        if type(implicit) is not bool or (
            disabled is not None and implicit == disabled
        ):
            raise ValueError(
                "allow_implicit_invocation must be the opposite of "
                "disable-model-invocation"
            )


def _claude_link_errors(
    tree: Tree, skill_catalog: catalog.Catalog
) -> list[tuple[str, str]]:
    """Require CLAUDE_SKILLS to be a symlink to CLAUDE_TARGET while internal skills
    exist, and never a folder."""
    folder = any(path.startswith(CLAUDE_SKILLS + "/") for path in skill_catalog.paths)
    if folder or (skill_catalog.internal and tree.link(CLAUDE_SKILLS) != CLAUDE_TARGET):
        return [
            (
                CLAUDE_SKILLS,
                (
                    f"must be a symlink to {CLAUDE_TARGET} so Claude Code loads the "
                    "internal skills; on Windows, enable Developer Mode, run git "
                    f"config core.symlinks true, delete {CLAUDE_SKILLS} and check it "
                    "out again"
                ),
            )
        ]
    return []


def _coverage_errors(
    tree: Tree, skill_catalog: catalog.Catalog
) -> list[tuple[str, str]]:
    """Require one intent doc and one README table row per skill under SKILLS, in
    README order."""
    errors: list[tuple[str, str]] = []
    try:
        readme = tree.read("README.md") if "README.md" in skill_catalog.paths else ""
    except (OSError, ValueError) as error:
        return [("README.md", str(error))]
    rows = _readme_rows(readme)
    listed = {row.skill for row in rows}
    for name, skill in skill_catalog.skills.items():
        if name not in skill_catalog.docs:
            errors.append((skill.path, "missing intent doc " + catalog.doc_path(name)))
        if name not in listed:
            errors.append(
                (
                    skill.path,
                    f"README.md must list `{name}` in the Skill column of a table row",
                )
            )
    readme_errors = _readme_order_errors(rows)
    for row in rows:
        if row.skill not in skill_catalog.skills:
            readme_errors.append(
                f"`{row.skill}` has a table row but no skill at "
                f"{skill_path(SKILLS, row.skill)}"
            )
            continue
        readme_errors.extend(_skill_link_errors(row))
        if (
            row.skill in skill_catalog.docs
            and skill_catalog.docs[row.skill].parsed is not None
        ):
            readme_errors.extend(
                _builds_on_errors(row, skill_catalog.docs[row.skill], readme)
            )
    return errors + [("README.md", error) for error in readme_errors]


class _ReadmeRow(NamedTuple):
    stage: str
    skill: str
    builds_on: str
    link: str | None  # The Skill cell's URL, or None when it names the skill unlinked.


def _readme_rows(readme: str) -> list[_ReadmeRow]:
    """Return each README table row whose second cell is a backticked skill name,
    linked or not."""
    references = _references(readme)
    rows: list[_ReadmeRow] = []
    for line in readme.splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if line.lstrip().startswith("|") and len(cells) > 1:
            skill = re.fullmatch(
                r"`([a-z0-9-]+)`|\[`([a-z0-9-]+)`\](?:\(([^)\s]+)\)|\[([^\]]+)\])",
                cells[1],
            )
            if skill:
                name, link = skill.group(1) or skill.group(2), skill.group(3)
                if skill.group(4) is not None:
                    link = references.get(skill.group(4), "")
                rows.append(
                    _ReadmeRow(cells[0], name, cells[3] if len(cells) > 3 else "", link)
                )
    return rows


def _references(readme: str) -> dict[str, str]:
    """Return the README's reference-style link definitions by label."""
    return dict(re.findall(r"^\[([^\]]+)\]:\s*(\S+)", readme, re.MULTILINE))


def _skill_link_errors(row: _ReadmeRow) -> list[str]:
    """Require a linked Skill cell to point at the skill's SKILL.md on GitHub."""
    path = skill_path(SKILLS, row.skill)
    if row.link is None or re.fullmatch(
        r"https://github\.com/[^/\s]+/[^/\s]+/blob/[^/\s]+/" + re.escape(path), row.link
    ):
        return []
    return [
        (
            f"`{row.skill}` must link https://github.com/OWNER/REPO/blob/BRANCH/{path} "
            "in the Skill column"
        )
    ]


def _readme_order_errors(rows: Sequence[_ReadmeRow]) -> list[str]:
    """Require each row's stage to be one of README_STAGES, in that order, and rows
    within a stage sorted by name."""
    errors = [
        f"`{row.skill}` has stage {row.stage!r}; use one of: {', '.join(README_STAGES)}"
        for row in rows
        if row.stage not in README_STAGES
    ]
    known = [row for row in rows if row.stage in README_STAGES]
    for row, after in zip(known, known[1:]):
        if README_STAGES.index(after.stage) < README_STAGES.index(row.stage):
            errors.append(
                f"stage {after.stage} row `{after.skill}` must come before stage "
                f"{row.stage}"
            )
        elif after.stage == row.stage and after.skill < row.skill:
            errors.append(
                f"`{after.skill}` must come before `{row.skill}` in stage {row.stage}"
            )
    return errors


INFLUENCE_MARK = "(influence)"


def _builds_on_errors(row: _ReadmeRow, doc: catalog.Doc, readme: str) -> list[str]:
    """Require a row's Builds on cell to match its intent doc: the upstream's SKILL.md
    link, the in-repo upstream's backticked name, the first influence's SKILL.md link
    marked INFLUENCE_MARK, or nothing."""
    upstream, influences = doc.upstream, doc.influences
    marked = INFLUENCE_MARK in row.builds_on
    if upstream is None and not influences:
        return (
            []
            if not row.builds_on
            else [
                f"`{row.skill}` has no upstream or influences, so leave Builds on empty"
            ]
        )
    if upstream is not None and upstream.in_repo:
        if row.builds_on == f"`{upstream.skill}`":
            return []
        return [f"`{row.skill}` must give `{upstream.skill}` as Builds on"]
    source, kind = (
        (upstream, "its upstream")
        if upstream is not None
        else (influences[0], "its first influence")
    )
    references = _references(readme)
    urls = re.findall(r"\]\(([^)\s]+)\)", row.builds_on)
    urls += [
        references.get(label, "")
        for label in re.findall(r"\]\[([^\]]+)\]", row.builds_on)
    ]
    linked = {
        (repo, str(PurePosixPath(path).parent))
        for url in urls
        for repo, path in EXTERNAL.findall(url)
    }
    if linked == {(source.repo, source.source)} and marked == (upstream is None):
        return []
    mark = f", marked {INFLUENCE_MARK}," if upstream is None else ", unmarked,"
    return [
        (
            f"`{row.skill}` must link only {kind} "
            f"{source.repo}/blob/main/{source.source}/SKILL.md{mark} in Builds on"
        )
    ]


def _doc_errors(skill_catalog: catalog.Catalog) -> list[tuple[str, str]]:
    """Require each intent doc to name a skill, and any skill description its
    ## Invocation quotes to match."""
    errors: list[tuple[str, str]] = []
    for name, doc in sorted(skill_catalog.docs.items()):
        skill = skill_catalog.skills.get(name)
        if not skill:
            errors.append((doc.path, "no skill at " + skill_path(SKILLS, name)))
            continue
        if doc.parsed is None or skill.fields is None:
            continue  # The catalog reported why.
        quoted = re.findall(
            r"\bthe description `([^`]+)`", doc.parsed.body("Invocation")
        )
        if quoted and set(quoted) != {skill.fields.get(("description",))}:
            errors.append(
                (
                    doc.path,
                    "## Invocation quotes a description that differs from "
                    + skill.path,
                )
            )
    return errors


def _in_repo_errors(
    tree: Tree, skill_catalog: catalog.Catalog
) -> list[tuple[str, str]]:
    """Require each in-repo adaptation's Diff snapshot to match its source's current
    files."""
    errors: list[tuple[str, str]] = []
    for item in skill_catalog.adaptations():
        # Every adaptation has a parsed doc and an upstream.
        if item.parsed is None or item.upstream is None or not item.upstream.in_repo:
            continue
        try:
            if (
                upstream_snapshots.snapshot_in_repo(tree, item, skill_catalog)
                != item.parsed.text
            ):
                errors.append(
                    (
                        item.path,
                        "stale in-repo Diff snapshot; run python3 "
                        "tools/upstream_snapshots.py --refresh --skill " + item.name,
                    )
                )
        except ValueError as error:
            errors.append((item.path, str(error)))
    return errors


PYTHON_SOURCES = (
    "tools/*.py",
    "skills/*/scripts/*.py",
    ".agents/skills/*/scripts/*.py",
)


def imported_modules(source: str) -> set[str] | None:
    """The top-level modules a Python file imports anywhere in it; None when it does not
    parse or imports relatively, so its dependencies are unknown."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return None
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level or node.module is None:
                return None
            modules.add(node.module.split(".")[0])
    return modules


def python_importers(files: Mapping[str, Path]) -> dict[str, set[str]] | None:
    """Each imported module name mapped to the files that import it; None when any
    file's imports are unknown."""
    importers: dict[str, set[str]] = {}
    for path, file in files.items():
        modules = imported_modules(file.read_text(encoding="utf-8"))
        if modules is None:
            return None
        for module in modules:
            importers.setdefault(module, set()).add(path)
    return importers


def tests_named_for(path: str, files: Mapping[str, Path]) -> set[str]:
    """The tools/ test modules for a file: a test itself, else test_<stem> and, for a
    skill script, test_<skill> with dashes as underscores."""
    file = PurePosixPath(path)
    if file.parent.as_posix() == "tools" and file.stem.startswith("test_"):
        return {file.stem}
    names = {"test_" + file.stem}
    if path.startswith(("skills/", ".agents/skills/")):
        names.add("test_" + file.parts[-3].replace("-", "_"))
    return {name for name in names if f"tools/{name}.py" in files}


def staged_python_tests(root: str | os.PathLike[str]) -> list[str] | None:
    """The tools/ test modules that staged Python changes reach, to run against working
    files; [] when nothing staged is Python or under tools/ or .githooks/, and None when
    the whole suite must run.

    A staged file reaches the tests named for it and for every file that imports it,
    directly or not. Anything this cannot trace runs the whole suite: a hook or other
    non-Python tooling change, a deleted or moved file (rename detection stays off), a
    file outside tools/ and the skills' scripts/ folders, a file whose imports are
    unknown, or a staged file that reaches no test."""
    root = Path(root)
    staged = [
        path
        for path in git_list(root, "diff", "--cached", "--name-only", "--no-renames")
        if path.startswith(("tools/", ".githooks/")) or path.endswith(".py")
    ]
    if not staged:
        return []
    files = {
        file.relative_to(root).as_posix(): file
        for pattern in PYTHON_SOURCES
        for file in root.glob(pattern)
    }
    importers = python_importers(files) if all(p in files for p in staged) else None
    if importers is None:
        return None
    tests: set[str] = set()
    for start in staged:
        reached, pending = {start}, [start]
        while pending:
            for importer in importers.get(PurePosixPath(pending.pop()).stem, ()):
                if importer not in reached:
                    reached.add(importer)
                    pending.append(importer)
        found = {test for path in reached for test in tests_named_for(path, files)}
        if not found:
            return None
        tests |= found
    return sorted(tests)


def run_python_tests(
    root: str | os.PathLike[str], env: Mapping[str, str], tests: Sequence[str] | None
) -> int:
    """Run the given tools/ test modules, or the whole suite for None."""
    if tests is None:
        command = ["-m", "unittest", "discover", "-s", "tools", "-p", "test_*.py"]
        cwd = Path(root)
    else:
        print("Python tests: " + ", ".join(tests), flush=True)
        command, cwd = ["-m", "unittest", *tests], Path(root) / "tools"
    return subprocess.run(
        [sys.executable, *command], cwd=cwd, env=env, check=False
    ).returncode


def script_tests(root: str | os.PathLike[str]) -> list[str]:
    """Every skill script's Node tests in the working tree."""
    return sorted(
        path.relative_to(root).as_posix()
        for path in Path(root).glob("skills/*/scripts/*.test.mts")
    )


def staged_script_tests(root: str | os.PathLike[str]) -> list[str]:
    """The script tests of each skill with staged TypeScript changes, or every skill's
    when a staged TypeScript file lies outside a skill and may be shared."""
    paths = [
        path
        for path in git_list(root, "diff", "--cached", "--name-only", "--no-renames")
        if path.endswith(".mts")
    ]
    if any(not path.startswith("skills/") or path.count("/") < 2 for path in paths):
        return script_tests(root)
    skills = {path.split("/")[1] for path in paths}
    return [test for test in script_tests(root) if test.split("/")[1] in skills]


def run_script_tests(
    root: str | os.PathLike[str], env: Mapping[str, str], tests: Sequence[str]
) -> int:
    """Run the given Node tests; 1 when Node is missing. A failure on a Node too old to
    strip types also names the version, checked only then so a passing run starts one
    process."""
    if not tests:
        return 0
    needed = "Node 22.18 or newer must be on PATH to run " + ", ".join(tests)
    node = shutil.which("node")
    if node is None:
        print(needed, file=sys.stderr)
        return 1
    status = subprocess.run(
        [node, "--test", *tests], cwd=root, env=env, check=False
    ).returncode
    if status != 0:
        version = subprocess.run(
            [node, "--version"], capture_output=True, text=True, env=env, check=False
        ).stdout.strip()
        found = re.match(r"v(\d+)\.(\d+)\.", version)
        if found and (int(found.group(1)), int(found.group(2))) < (22, 18):
            print(f"{needed}; found {version}", file=sys.stderr)
    return status


TYPESCRIPT_CHECK_FILES = ("package.json", "package-lock.json", "tsconfig.check.json")
TYPESCRIPT_CHECKERS = ("typescript", "@types/node")


def staged_typescript_check_changed(root: str | os.PathLike[str]) -> bool:
    """Whether staged changes, deletions and both sides of moves included, touch
    TypeScript or the root files that pin and configure its check."""
    paths = git_list(root, "diff", "--cached", "--name-only", "--no-renames")
    return any(
        path.endswith(".mts") or path in TYPESCRIPT_CHECK_FILES for path in paths
    )


def run_typescript_check(root: str | os.PathLike[str], env: Mapping[str, str]) -> int:
    """Run the root package's `npm run check`; 0 in a tree without a package.json. Fail
    when the pinned checkers are not installed, since npm would otherwise run any tsc
    on PATH."""
    root = Path(root)
    if not (root / "package.json").is_file():
        print("TypeScript check skipped (no package.json).")
        return 0
    missing = [
        name
        for name in TYPESCRIPT_CHECKERS
        if not (root / "node_modules" / name / "package.json").is_file()
    ]
    if missing:
        print(
            "The TypeScript check needs {}; run `npm ci` in {}".format(
                ", ".join(missing), root
            ),
            file=sys.stderr,
        )
        return 1
    npm = shutil.which("npm")
    if npm is None:
        print("npm must be on PATH to run the TypeScript check", file=sys.stderr)
        return 1
    return subprocess.run(
        [npm, "run", "check"], cwd=root, env=env, check=False
    ).returncode


PYRIGHT_CONFIGS = ("pyrightconfig.json", "tools/pyrightconfig.internal-skills.json")
PYTHON_CHECK_FILES = (
    "ruff.toml",
    *PYRIGHT_CONFIGS,
    "package.json",
    "package-lock.json",
)
PYRIGHT_PLATFORMS = ("Linux", "Windows", "Darwin")


def staged_python_check_changed(root: str | os.PathLike[str]) -> bool:
    """Whether staged changes, deletions and both sides of moves included, touch
    Python or the root files that pin and configure its checks."""
    paths = git_list(root, "diff", "--cached", "--name-only", "--no-renames")
    return any(path.endswith(".py") or path in PYTHON_CHECK_FILES for path in paths)


def run_python_checks(root: str | os.PathLike[str], env: Mapping[str, str]) -> int:
    """Check every Python file's format and lint with the Ruff that `ruff.toml` pins,
    and its types with the pinned Pyright for each platform; 0 in a tree without a
    `ruff.toml`. Runs every check before failing, so one run reports all findings."""
    root = Path(root)
    ruff_toml = root / "ruff.toml"
    if not ruff_toml.is_file():
        print("Python checks skipped (no ruff.toml).")
        return 0
    # Python 3.9 has no tomllib; the pin is one line.
    pin = re.search(
        r'^required-version\s*=\s*"==([^"]+)"',
        ruff_toml.read_text(encoding="utf-8"),
        re.MULTILINE,
    )
    pyright = root / "node_modules" / "pyright" / "index.js"
    uvx, node = shutil.which("uvx"), shutil.which("node")
    problems: list[str] = []
    if pin is None:
        problems.append('ruff.toml must pin Ruff with required-version = "==X.Y.Z"')
    if uvx is None:
        problems.append("the Python checks need uvx; install uv")
    if not pyright.is_file():
        problems.append(f"the Python checks need Pyright; run `npm ci` in {root}")
    if node is None:
        problems.append("Node must be on PATH to run Pyright")
    if problems or pin is None or uvx is None or node is None:
        print("\n".join(problems), file=sys.stderr)
        return 1
    ruff = [uvx, f"ruff@{pin.group(1)}"]
    commands = [[*ruff, "format", "--check", "."], [*ruff, "check", "."]]
    commands += [
        [node, str(pyright), "-p", config, "--pythonplatform", platform]
        for config in PYRIGHT_CONFIGS
        for platform in PYRIGHT_PLATFORMS
    ]
    failed = False
    for command in commands:
        print(" ".join(command[1:]), flush=True)
        failed |= (
            subprocess.run(command, cwd=root, env=env, check=False).returncode != 0
        )
    return 1 if failed else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--staged",
        action="store_true",
        help="check Git's index instead of working files",
    )
    tests = parser.add_mutually_exclusive_group()
    tests.add_argument(
        "--tests",
        action="store_true",
        help="also run the working-tree Python test suite, skill script tests, the "
        "TypeScript check and the Python checks",
    )
    tests.add_argument(
        "--tests-if-tools-changed",
        action="store_true",
        help="with --staged, run the Python tests staged tooling changes reach, script "
        "tests of skills with staged TypeScript changes, the TypeScript check "
        "for staged TypeScript or checker changes, and the Python checks for "
        "staged Python or checker changes",
    )
    args = parser.parse_args()
    if args.tests_if_tools_changed and not args.staged:
        parser.error("--tests-if-tools-changed requires --staged")
    root = toplevel(Path.cwd())
    with IndexTree(root) if args.staged else WorkingTree(root) as tree:
        errors = check(tree)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(
        "Skill metadata and doc checks passed ({}).".format(
            "staged" if args.staged else "working tree"
        ),
        flush=True,
    )
    # A hook inherits the commit's Git environment, such as `git commit -a`'s temporary
    # index; tests run Git in their own repositories and must not write into it.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    failed = False
    python_tests = (
        None
        if args.tests
        else staged_python_tests(root)
        if args.tests_if_tools_changed
        else []
    )
    if python_tests != []:
        failed |= run_python_tests(root, env, python_tests) != 0
    elif args.tests_if_tools_changed:
        print("Python tests skipped (no staged tooling or hook changes).")
    to_run = (
        script_tests(root)
        if args.tests
        else staged_script_tests(root)
        if args.tests_if_tools_changed
        else []
    )
    if to_run:
        failed |= run_script_tests(root, env, to_run) != 0
    elif args.tests_if_tools_changed:
        print(
            "Script tests skipped (no staged TypeScript changes in a skill with tests)."
        )
    for staged_changed, run_check, skipped in (
        (
            staged_typescript_check_changed,
            run_typescript_check,
            "TypeScript check skipped (no staged TypeScript or checker changes).",
        ),
        (
            staged_python_check_changed,
            run_python_checks,
            "Python checks skipped (no staged Python or checker changes).",
        ),
    ):
        if args.tests or (args.tests_if_tools_changed and staged_changed(root)):
            failed |= run_check(root, env) != 0
        elif args.tests_if_tools_changed:
            print(skipped)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
