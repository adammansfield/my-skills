---
name: sync-upstreams
description: Use when the user requests "sync upstreams" or wants to check or sync this repository's adapted skills with their external upstreams and influences, or schedule those checks in T3 Code, or a session-entry or scheduled check is due.
metadata:
  internal: true
---

Work in the `adammansfield/my-skills` checkout. Read its root `AGENTS.md` and the intent doc of every adapted or influenced skill before comparing upstream. Adapted skills are those whose `docs/skills/NAME.md` has a `## Upstream` section, and influenced skills those with `## Influences`; `python3 tools/upstream_snapshots.py --status` lists both under `skills`, groups them under `upstreams` by each external repository URL they draw on, and lists in-repo adaptations under `in_repo`.

Work through one external repository at a time; each has its own baseline commits, influence pins and check record. In-repo upstreams need no fetch or check record: the pre-commit check keeps their snapshots current.

These documents define the source mappings, influences, desired differences, and inherited behavior to preserve.

## Mode

- **Check**: report relevant upstream changes without editing tracked files. Use this for "check upstream", session-entry checks, or an ambiguous request to see what changed.
- **Sync**: apply compatible local changes, refresh snapshots, and validate without another confirmation. Ask when upstream conflicts with documented intent. Commit, push, and reinstall only when the request includes those actions.
- **Schedule**: set up the recurring T3 Code task that runs a scheduled check, as in [Schedule](#schedule).

An explicit request always checks immediately. For a session-entry check, `python3 tools/upstream_snapshots.py --status` reports which external upstreams are due; check only those. If fresh, continue the user's task. If fetching fails, briefly report it and continue; leave the successful-check record unchanged and avoid repeated attempts that session.

A scheduled check is the session-entry check run unattended by the task from [Schedule](#schedule). Run it in the main worktree, the first path `git worktree list` prints, so it reads the user's latest local commits and any adopted edits land where they work. When nothing is due, say so and stop. When a check finds upstream changes relevant to a skill here, use the `carry-me` skill to decide with the user whether and how to adopt them, then adopt the confirmed changes in sync mode; edit nothing before the user confirms.

## Comparison

1. Inspect local changes. Preserve unrelated work and distinguish it from any sync edits.
2. Run the snapshot helper's check. It fetches the upstream into the upstream cache, a bare clone under the `cache` path it reports, and resolves one target commit, the remote's HEAD unless `--ref REF` names another, for the entire comparison:

   ```sh
   python3 tools/upstream_snapshots.py --check URL
   ```

3. Read the mapped sources, relevant invocation guidance, and licensing notices in that clone at the reported `target`. Follow renames when paths move; the helper reports missing files rather than guessing new mappings. The check compares only the skills adapted from or influenced by `URL` and reads source mappings, baseline SHAs and influence pins from the docs. Exit 0 means snapshots match, 1 means snapshots are stale, and 2 means a comparison error. `source_changed` distinguishes changes to mapped files from a newer target SHA alone; `snapshot_stale` also reflects local edits. A stale snapshot is not itself evidence of an upstream improvement. Use the reported baseline-to-target history and compare upstream with local intent before deciding what to adopt. Each entry under a skill's `influences` reports whether that influence's `SKILL.md` changed since its pin; weigh such changes against what the `## Influences` bullet says the skill took, and report them apart from upstream changes. A missing or moved influence file is a comparison error.
4. In check mode, report the target SHA, relevant upstream changes or no changes, and any comparison gaps. Use the successful-check record section below when eligible, then finish without changing snapshots or skill files.

## Apply a sync

1. Apply the smallest changes that satisfy the intent documents. Keep unchanged upstream wording where it fits, and avoid unrelated refactors or invocation changes. Surface conflicts with intent instead of rewriting requirements to match upstream. Preserve required copyright and permission notices.
2. Refresh the affected documents' `## Upstream` → `### Diff` sections and move their influence pins:

   ```sh
   python3 tools/upstream_snapshots.py --sync URL --ref SHA
   ```

   Use the full target SHA the check reported, so the sync adopts exactly what was reviewed even if upstream has moved since. Repeat `--skill NAME` to limit affected skills. The helper preserves content outside the Diff sections and influence links. It moves every reviewed influence's pin to the target, whether you adopted or rejected its changes. The prose defines intent; generated snapshots record implementation differences.
3. If a synced skill is an in-repo upstream of other skills, adapt those skills to the change as their intent docs require, then refresh their snapshots with `python3 tools/upstream_snapshots.py --refresh`.
4. Run `python3 tools/check_skills.py` and inspect the resulting diff against every requirement in the affected intent documents, including inherited behavior and dependency composition. Distinguish metadata checks from behavioral assessment and report unverified behavior.
5. Report the upstream SHA, adopted and skipped changes with reasons, remaining intentional differences, and validation. Include that SHA in a sync commit's body when a commit is requested.

## Successful-check record

After a successful comparison of **all** skills adapted from or influenced by an external repository, record its resolved target SHA, even if it found changes:

```sh
python3 tools/upstream_snapshots.py --upstream URL --record-check SHA
```

This writes only Git state local to the clone and shared by its worktrees, containing the UTC timestamp, upstream SHA, and comparison scope. Do not record a partial or failed check as a complete check. In check mode, record after reporting; in sync mode, record after the final snapshots and validation so the scope reflects the result.

## Schedule

Schedule mode keeps one T3 Code scheduled task, titled `Upstream check`, in this project. It needs T3's scheduling tools. Without them, tell the user that scheduling needs a T3 Code session, that no task was created, and that the session-entry check in `AGENTS.md` still applies, then stop.

1. Propose Monday at 12:00 and ask the user to confirm or change the day and time.
2. List the project's scheduled tasks and match by title. Create the task when none matches; otherwise update only the fields that differ, keeping a paused task paused. When several tasks share the title, show them to the user and stop. Set:
   - a fixed-time schedule with the agreed time and weekday;
   - `bindToCurrentThread: false` and `freshSession: true`, so runs share one thread, each in a fresh session;
   - this prompt:

     > In the main worktree, the first path `git worktree list` prints, run a scheduled check with the sync-upstreams skill.

     It names the main worktree because T3 Code runs the task in a worktree of its own, fixed at the commit the first run started from, whose copy of this skill goes stale. It asks for a scheduled check, not a check, to keep the 30-day interval that an explicit check request would skip.
3. List the tasks again and confirm the schedule, prompt and next run time.
4. Run the task once now, wait for that run to finish, and read its result in the task's thread. Report the result and the next run time. While every upstream is fresh, the run only proves that the task starts and can run commands here; the first due check proves the fetch.

The helper fetches and compares; keep history review and adoption decisions in the agent workflow. Helpers use cross-platform Python and only the standard library; use `python` where that is the Python 3 command.
