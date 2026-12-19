---
name: report-skill-usage
description: Use when the user requests "skill usage" or wants to see how often their installed skills are used.
metadata:
  internal: true
---

From this repository's root, run:

```sh
python3 .agents/skills/report-skill-usage/scripts/skill_usage.py
```

It counts skill loads in Claude Code transcripts, Codex rollouts and, when T3 Code is installed, its thread store, and prints a JSON report. Each run also merges the loads into a usage ledger in this checkout's Git directory, so history outlives Claude Code's 30-day transcript cleanup. Add `--since YYYY-MM-DD` to narrow the window. To check who loads one skill and why, add `--skill NAME`, plus `--with-prompt` for the user message before each load. `--help` lists the folder overrides. Use `python` where that is the Python 3 command.

## Read the report

Act on `warnings` first:

- **Unrecognised T3 schema**: T3 Code changed its store. Inspect it read-only through SQLite's `?mode=ro`, looking at table names, columns and JSON keys only, never message text. Update the T3 queries and reader in the script and the synthetic store in `tools/test_skill_usage.py`, run `python3 tools/check_skills.py --tests`, stage the fix for the user's review, then rerun.
- **Unreadable ledger**: show the user the path; the run left the file unchanged.
- **Previous run over 30 days ago**: tell the user that Claude Code loads made outside T3 during the gap may be missing.

`unrecognised_paths` lists skill folders in Claude Code logs that match no known install location. A new location means the script's `Classifier` needs extending.

## Present it

Lead with the span of each entry in `sources`. Then show the `installed` skills in one table, grouped as heavy (20 or more sessions), moderate (5 to 19), light (1 to 4) and no observed use, with columns for sessions, explicit and model invocations, last use, and explicit-only. Under the table, name:

- **Stale** skills, whose last use is 60 days or more before `generated`.
- **New** skills, `added` or first used within 60 days: too soon to judge.
- **Inferred reads** (`inferred_sessions`), Codex reads of a skill's SKILL.md that may be use or editing.
- `uninstalled` skills that still show loads in the window, which the user may miss.

When recommending, weigh context cost and the no-op test:

- An explicit-only skill costs no context, so low use alone is no reason to remove it.
- A rarely used model-invoked skill is a candidate for the no-op test in `AGENTS.md`, settled by running tasks with and without it. Rarely used is not the same as no-op.
- Heavy use of a skill marks it as worth improving.

Keep the report in the conversation: it holds project names and, with `--with-prompt`, prompt text, and this repository is public. Ask before removing or changing any installed skill.
