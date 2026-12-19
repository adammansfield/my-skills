#!/usr/bin/env python3
"""Check skill metadata and intent docs using Python 3.8+ and Git, without dependencies."""

import argparse
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
from typing import NamedTuple

import catalog
from catalog import INTERNAL, SKILLS, WRAPPERS, skill_path
from intent_docs import EXTERNAL
import upstream_snapshots
from repo import IndexTree, WorkingTree, git_list, toplevel

# The README's workflow stages, in table order. AGENTS.md lists the same stages.
README_STAGES = ("Understand", "Design", "Build", "Review", "Integrate", "Wrap up", "End to end", "Support")


def render_wrapper(frontmatter, source_path):
    """Return the Claude wrapper for an internal skill: its frontmatter verbatim, then a pointer to it."""
    newline = "\r\n" if "\r\n" in frontmatter else "\n"
    pointer = "\nRead and follow `{}` from this repository's root.\n".format(source_path)
    return frontmatter + pointer.replace("\n", newline)


def check(tree):
    """Return error strings for the skills and intent docs in `tree` (see repo)."""
    skill_catalog = catalog.read(tree)
    misplaced = [path for path, _ in skill_catalog.problems if path.endswith("/SKILL.md")]
    if not (skill_catalog.skills or skill_catalog.internal or skill_catalog.wrappers or misplaced):
        return ["no skills found"]
    problems = (skill_catalog.problems + _metadata_errors(skill_catalog) + _wrapper_errors(skill_catalog)
                + _coverage_errors(tree, skill_catalog) + _doc_errors(skill_catalog)
                + _in_repo_errors(tree, skill_catalog))
    return ["{}: {}".format(path, message) for path, message in problems]


def _metadata_errors(skill_catalog):
    # Claude wrappers are rendered from their internal skill, which owns Codex UI metadata.
    errors = []
    for skill in list(skill_catalog.skills.values()) + list(skill_catalog.internal.values()):
        try:
            _check_metadata(skill)
        except ValueError as error:
            errors.append((skill.path, str(error)))
    return errors


def require_text(fields, key):
    value = fields.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError("{} must be a nonempty string".format(".".join(key)))
    return value


def _check_metadata(skill):
    meta, ui = skill.fields, skill.ui
    disabled = None
    if meta is not None:
        name = require_text(meta, ("name",))
        if name != skill.name or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
            raise ValueError("name must match its directory and use lowercase words separated by hyphens")
        require_text(meta, ("description",))
        disabled = meta.get(("disable-model-invocation",), False)
        if type(disabled) is not bool:
            raise ValueError("disable-model-invocation must be a boolean")
    if ui is not None:
        require_text(ui, ("interface", "display_name"))
        description = require_text(ui, ("interface", "short_description"))
        if not 25 <= len(description) <= 64:
            raise ValueError("short_description must contain 25–64 characters")
        implicit = ui.get(("policy", "allow_implicit_invocation"), True)
        if type(implicit) is not bool or (disabled is not None and implicit == disabled):
            raise ValueError("allow_implicit_invocation must be the opposite of disable-model-invocation")


def _wrapper_errors(skill_catalog):
    """Compare each Claude wrapper with the one rendered from its internal skill."""
    errors = []
    for name, source in skill_catalog.internal.items():
        wrapper = skill_catalog.wrappers.get(name)
        if source.frontmatter is None or (wrapper and wrapper.text is None):
            continue  # The catalog reported why.
        expected = render_wrapper(source.frontmatter, source.path)
        if not wrapper or wrapper.text != expected:
            path = wrapper.path if wrapper else skill_path(WRAPPERS, name)
            errors.append((path, "Claude wrapper must match {}; expected:\n{}".format(source.path, expected)))
    for name, wrapper in skill_catalog.wrappers.items():
        if name not in skill_catalog.internal:
            errors.append((wrapper.path, "wrapper is missing its internal skill: " + skill_path(INTERNAL, name)))
    return errors


def _coverage_errors(tree, skill_catalog):
    """Require one intent doc and one README table row per skill under SKILLS, in README order."""
    errors = []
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
            errors.append((skill.path, "README.md must list `{}` in the Skill column of a table row".format(name)))
    readme_errors = _readme_order_errors(rows)
    for row in rows:
        if row.skill not in skill_catalog.skills:
            readme_errors.append("`{}` has a table row but no skill at {}".format(row.skill, skill_path(SKILLS, row.skill)))
        elif row.skill in skill_catalog.docs and skill_catalog.docs[row.skill].parsed is not None:
            readme_errors.extend(_builds_on_errors(row, skill_catalog.docs[row.skill], readme))
    return errors + [("README.md", error) for error in readme_errors]


class _ReadmeRow(NamedTuple):
    stage: str
    skill: str
    builds_on: str


def _readme_rows(readme):
    """Return each README table row whose second cell is a backticked skill name."""
    rows = []
    for line in readme.splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if line.lstrip().startswith("|") and len(cells) > 1:
            skill = re.fullmatch(r"`([a-z0-9-]+)`", cells[1])
            if skill:
                rows.append(_ReadmeRow(cells[0], skill.group(1), cells[3] if len(cells) > 3 else ""))
    return rows


def _readme_order_errors(rows):
    """Require each row's stage to be one of README_STAGES, in that order, and rows within a stage sorted by name."""
    errors = []
    for row in rows:
        if row.stage not in README_STAGES:
            errors.append("`{}` has stage {!r}; use one of: {}".format(row.skill, row.stage, ", ".join(README_STAGES)))
    known = [row for row in rows if row.stage in README_STAGES]
    for row, after in zip(known, known[1:]):
        if README_STAGES.index(after.stage) < README_STAGES.index(row.stage):
            errors.append("stage {} row `{}` must come before stage {}".format(after.stage, after.skill, row.stage))
        elif after.stage == row.stage and after.skill < row.skill:
            errors.append("`{}` must come before `{}` in stage {}".format(after.skill, row.skill, row.stage))
    return errors


INFLUENCE_MARK = "(influence)"


def _builds_on_errors(row, doc, readme):
    """Require a row's Builds on cell to match its intent doc: the upstream's SKILL.md link, the in-repo
    upstream's backticked name, the first influence's SKILL.md link marked INFLUENCE_MARK, or nothing."""
    upstream, influences = doc.upstream, doc.influences
    marked = INFLUENCE_MARK in row.builds_on
    if upstream is None and not influences:
        return [] if not row.builds_on else [
            "`{}` has no upstream or influences, so leave Builds on empty".format(row.skill)]
    if upstream is not None and upstream.in_repo:
        if row.builds_on == "`{}`".format(upstream.skill):
            return []
        return ["`{}` must give `{}` as Builds on".format(row.skill, upstream.skill)]
    source, kind = (upstream, "its upstream") if upstream is not None else (influences[0], "its first influence")
    references = dict(re.findall(r"^\[([^\]]+)\]:\s*(\S+)", readme, re.MULTILINE))
    urls = re.findall(r"\]\(([^)\s]+)\)", row.builds_on)
    urls += [references.get(label, "") for label in re.findall(r"\]\[([^\]]+)\]", row.builds_on)]
    linked = {(repo, str(PurePosixPath(path).parent)) for url in urls for repo, path in EXTERNAL.findall(url)}
    if linked == {(source.repo, source.source)} and marked == (upstream is None):
        return []
    mark = ", marked {},".format(INFLUENCE_MARK) if upstream is None else ", unmarked,"
    return ["`{}` must link only {} {}/blob/main/{}/SKILL.md{} in Builds on".format(
        row.skill, kind, source.repo, source.source, mark)]


def _doc_errors(skill_catalog):
    """Require each intent doc to name a skill, and any skill description its ## Invocation quotes to match."""
    errors = []
    for name, doc in sorted(skill_catalog.docs.items()):
        skill = skill_catalog.skills.get(name)
        if not skill:
            errors.append((doc.path, "no skill at " + skill_path(SKILLS, name)))
            continue
        if doc.parsed is None or skill.fields is None:
            continue  # The catalog reported why.
        quoted = re.findall(r"\bthe description `([^`]+)`", doc.parsed.body("Invocation"))
        if quoted and set(quoted) != {skill.fields.get(("description",))}:
            errors.append((doc.path, "## Invocation quotes a description that differs from " + skill.path))
    return errors


def _in_repo_errors(tree, skill_catalog):
    """Require each in-repo adaptation's Diff snapshot to match its source's current files."""
    errors = []
    for item in skill_catalog.adaptations():
        if not item.upstream.in_repo:
            continue
        try:
            if upstream_snapshots.snapshot_in_repo(tree, item, skill_catalog) != item.parsed.text:
                errors.append((item.path, "stale in-repo Diff snapshot; run python3 tools/upstream_snapshots.py "
                                          "--in-repo --write"))
        except ValueError as error:
            errors.append((item.path, str(error)))
    return errors


def staged_tooling_changed(root):
    # Disable rename detection so moves out of these directories still trigger tests. Python files
    # elsewhere, such as internal skill scripts, are tested from tools/.
    paths = git_list(root, "diff", "--cached", "--name-only", "--no-renames")
    return any(path.startswith(("tools/", ".githooks/")) or path.endswith(".py") for path in paths)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--staged", action="store_true", help="check Git's index instead of working files")
    tests = parser.add_mutually_exclusive_group()
    tests.add_argument("--tests", action="store_true", help="also run the working-tree Python test suite")
    tests.add_argument("--tests-if-tools-changed", action="store_true",
                       help="with --staged, run tests only for staged tools/ or .githooks/ changes")
    args = parser.parse_args()
    if args.tests_if_tools_changed and not args.staged:
        parser.error("--tests-if-tools-changed requires --staged")
    root = toplevel(Path.cwd())
    errors = check(IndexTree(root) if args.staged else WorkingTree(root))
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print("Skill metadata and doc checks passed ({}).".format("staged" if args.staged else "working tree"), flush=True)
    if args.tests or (args.tests_if_tools_changed and staged_tooling_changed(root)):
        # A hook inherits the commit's Git environment, such as `git commit -a`'s temporary
        # index; tests run Git in their own repositories and must not write into it.
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        return subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tools",
                               "-p", "test_*.py"], cwd=root, env=env).returncode
    if args.tests_if_tools_changed:
        print("Python tests skipped (no staged tooling or hook changes).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
