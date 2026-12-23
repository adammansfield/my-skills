# Maintenance

- Keep `README.md` to a short introduction, install commands, a table of skills, and a short Development section that names the request for each development task and leaves the procedure to this file. Give each skill's workflow stage, name linked to its `SKILL.md` on GitHub, a one-sentence description of what it does, without trigger phrases or steps, and what it builds on: the upstream from its intent doc, else its first influence marked "(influence)", else nothing. Use the workflow stages Understand, Design, Build, Review, Integrate, Wrap up, End to end and Support, in that order, and sort the rows within each stage by skill name.
- Keep skill instructions in `SKILL.md`, reference files in `references/`, scripts in `scripts/`, and UI metadata in `agents/openai.yaml`.
- Keep licensing and attribution in the root `LICENSE` and `THIRD_PARTY_NOTICES.md`. Add an attribution before adopting a skill, or copying or adapting text, from a new external repository: one bullet, sorted by first name, naming its license and linking the license text. MIT copyright lines go in `LICENSE`, Adam Mansfield's first and the rest sorted by first name; put any other license's full text in `licenses/` and the copyright line in the bullet. An influence whose ideas alone a skill borrows needs none; its intent doc credits it.
- Keep domain terms in `GLOSSARY.md`. Read it before writing about skills, intent docs or this repository's tooling, and use its terms instead of the ones it lists to avoid.
- Keep each skill's intent in `docs/skills/NAME.md`, following [Intent docs](#intent-docs).
- Leave harness tools unnamed in skills: a host with its own tools says how to use them. The exception is T3 Code, the main harness for these skills: name its tools where a skill's own steps would otherwise conflict with its rules, and give the path for other harnesses alongside.
- Apply the `writing-for-agents` no-op test to whole skills: after reading a skill's intent doc and callers, propose retiring it if the current model and harness already do what it asks by default. Settle it by running tasks with and without the skill, not by debate. A line that makes the agent attend more reliably to something it sometimes overlooks is not a no-op.
- Keep the workflow comparison and priorities for future skills in the [skill roadmap](docs/skill-roadmap.md). Consult it when proposing or designing new skills. Update it as skills ship or priorities change.

## Intent docs

Intent docs (`docs/skills/NAME.md`) use `# {Skill Name}`, a one-sentence description, and `## Invocation`. Adapted skills also include `## Upstream`, organized with `###` subsections, including exactly one `### Sources` linking the upstream `SKILL.md` and one `### Diff`. An external upstream is a GitHub repository: link its `SKILL.md` by URL, and `### Diff` names the baseline commit there. An in-repo upstream is another skill here: link it as `../../skills/NAME/SKILL.md`, and `### Diff` compares against its working-tree files.

A skill that borrows ideas from external skills, adapted or not, also includes one `## Influences` section with a bullet per influence: a link to its GitHub `SKILL.md` pinned to a full commit SHA, then what the skill took from it. List the largest influence first. Every external `SKILL.md` link in an intent doc's prose must be its upstream or a listed influence; other mentions of either may link a branch. Link any other upstream file, such as a playbook, pinned to a full commit SHA to make it a cited file that upstream checks compare and syncs repin; a branch link leaves it untracked. Link in-repo skills that influenced a skill in ordinary prose, not under `## Influences`. Choose an upstream when the skill keeps upstream's structure and much of its wording, so a Diff helps syncing; otherwise list influences.

Write `### Desired differences` and `### Inherited behavior to preserve` so the local skill could be rebuilt from a substantially changed upstream without `### Diff`: state each change's behavior and, for added or moved text, where it goes, quoting wording where the wording itself matters. Put each reason in a _Why:_ sub-bullet under its change; only stated behavior and quoted wording belong in the skill.

## Local checks

Enable the pre-commit hook once per checkout with `git config core.hooksPath .githooks`. It always checks staged skill metadata, that `.claude/skills` is a symlink to `../.agents/skills` so Claude Code loads the internal skills, intent-document structure, that each skill has one intent doc and a README table row in order, with Builds on matching its intent doc, and that each row names a skill and links only to its `SKILL.md`, that a description quoted in `## Invocation` matches the skill's, and that each in-repo adaptation's `### Diff` matches its source's staged files. Staged changes under `tools/` or `.githooks/`, or to any Python file, also run the working-tree Python tests they reach: those named `tools/test_<module>.py` for a changed file or any file that imports it, directly or not, or `tools/test_<skill>.py`, dashes as underscores, for a skill's script. A change it cannot trace runs the whole suite: a hook or non-Python change under `tools/`, a deletion or move, a Python file outside `tools/` and the skills' `scripts/` folders, an unparsable file or relative import anywhere in those, or a changed file no test reaches. Name a new test that way, or import what it tests, so the hook selects it. Staged changes to a skill's `.mts` files also run that skill's `scripts/*.test.mts` with `node --test`, and a staged `.mts` file outside a skill runs every skill's. Staged changes to any `.mts` file, `package.json`, `package-lock.json` or `tsconfig.check.json` also run `npm run check`, which type-checks every script `tsconfig.check.json` includes with the `typescript` and `@types/node` pinned in `package.json`; run `npm ci` once per checkout to install them. Staged changes to any Python file, `ruff.toml`, either Pyright config, `package.json` or `package-lock.json` also run the Python checks over every Python file: `ruff format --check` and `ruff check` with the Ruff that `ruff.toml`'s `required-version` pins, run through `uvx`, then strict Pyright for Linux, Windows and macOS with the `pyright` pinned in `package.json`. `pyrightconfig.json` covers `tools/` and `skills/`; `tools/pyrightconfig.internal-skills.json` covers `.agents/skills/`, which Pyright skips from the root because it starts with a dot. Install uv for them. Checks require dependency-free Python 3.9+, the oldest `python3` that macOS's Command Line Tools, Debian 11 and RHEL 9 install; raise it only once none of those matter, or when Ruff or Pyright drop it. Script tests require Node 22.18+, the first Node that strips types by default, and the TypeScript check requires npm. `@types/node` stays on Node 22.18's release line, so APIs newer than that floor fail the check. Run `python3 tools/check_skills.py --tests` to check working files, run all tests, the TypeScript check and the Python checks; omit `--tests` for metadata and doc checks alone. Use `python` if that is your Python 3 command. The hook only selects the interpreter and runs the checker; keep check logic in Python.

## Landing changes

When using `build-and-land` or `build-and-hold`, land changes with a direct push to the default branch, without opening a pull request.

## Invocation

Follow the description patterns in [skill mechanics](skills/writing-for-agents/references/SKILL-MECHANICS.md#invocation).

## Editing skills with an upstream

Before editing an adapted skill, read its `docs/skills/NAME.md` for source mappings, desired differences, and inherited behavior to preserve. Update the documented differences when changing intended behavior. Follow [Intent docs](#intent-docs).

After editing, regenerate the stale `### Diff` sections:

```sh
python3 tools/upstream_snapshots.py --refresh
```

It compares an external upstream at the skill's documented baseline, fetching it into the upstream cache when the cache lacks it, and an in-repo upstream with its working-tree files. It never moves baselines or pins; follow `sync-upstreams` when adopting upstream changes. Repeat `--skill NAME` to limit it; an in-repo adaptation limited that way needs no network.

Editing a skill that others adapt in-repo makes their snapshots stale. In the same commit, adapt those skills to the change as their intent docs require, then regenerate their snapshots; the pre-commit check rejects stale ones. Run `python3 tools/check_skills.py` and review the resulting diff against the affected intent document.

## Syncing with upstream

Syncing runs one way: take changes from upstream and keep local changes in this repository. At the start of a fresh session working in this repository, run `python3 tools/upstream_snapshots.py --status`. For each external repository whose check is due, as `--status` reports with its reasons, follow `sync-upstreams` in check mode, report relevant changes, and continue the requested work. In-repo upstreams are never due; the pre-commit check keeps them current. If `--status` fails, report its error and continue the requested work without checking upstream. This is best-effort agent behavior: if upstream is unavailable, continue without retrying during the session. Explicit check or sync requests always bypass the freshness interval.

When syncing upstream, read the intent doc of every adapted or influenced skill (each `docs/skills/*.md` with `## Upstream` or `## Influences`; `--status` lists them under `skills`) for source mappings, influences, desired differences, and inherited behavior to preserve. Use the repository's [sync-upstreams skill](.agents/skills/sync-upstreams/SKILL.md) for the procedure. Keep any helper scripts in cross-platform Python using only the standard library.
