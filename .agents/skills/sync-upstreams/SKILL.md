---
name: sync-upstreams
description: Use when the user requests "sync upstreams" or wants to check or sync this repository's adapted skills with their external upstreams and influences, or schedule those checks in T3 Code, or a session-entry or scheduled check is due.
metadata:
  internal: true
---

Work in the `adammansfield/my-skills` checkout. Read its root `AGENTS.md` and the intent doc of every adapted or influenced skill before comparing upstream. Adapted skills are those whose `docs/skills/NAME.md` has a `## Upstream` section, and influenced skills those with `## Influences`; a doc can also cite other upstream files pinned to a commit, which checks compare too; `python3 tools/upstream_snapshots.py --status` lists both under `skills`, groups them under `upstreams` by each external repository URL they draw on, and lists in-repo adaptations under `in_repo`.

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

3. Read the report. Exit 0 means no source a skill here draws on changed, 1 means at least one did, and 2 means a comparison error. Each entry under `sources` is one upstream skill folder, influence folder or cited file at one baseline or pin, with the `skills` that draw on it. A changed source lists its `files` with patches and the `commits` that touched it, newest first; their full messages are under `messages`. `new` marks commits after the last recorded check, or is null when that is unknown; it orders review and never means a change was declined. Under `skills`, `diff_stale` means the Diff needs `--refresh` and `pins_behind` means a sync would move baselines or pins; neither is evidence of an upstream improvement. A patch marked `truncated` is cut off; the full change is in the clone under the reported `cache` path.
4. Read the mapped sources, relevant invocation guidance, and licensing notices in that clone at `target`. Follow renames when paths move; the helper reports a missing upstream file, or a moved influence or cited file, as an error rather than guessing a new mapping.
5. Judge each relevant change as in [Judge each change](#judge-each-change).
6. In check mode, report the target SHA, the judged changes or no changes, and any comparison gaps. Use the successful-check record section below when eligible, then finish without changing snapshots or skill files.

## Judge each change

Before recommending anything, in check and sync modes, work out why upstream made each change and whether that reason holds here.

1. Take each logical change: the net difference from the baseline or pin to the target that serves one purpose, citing its commits. One change can span commits, one commit can hold unrelated changes, and an edit later reverted is no change.
2. For each, write:
   - **What changed**, as behavior.
   - **Why upstream did it**: a reason that the commit message or a linked PR or issue states, quoted; or an inferred reason, labelled as inference, with its evidence and how confident you are; or "unknown" when the evidence supports none. Never supply a plausible reason without evidence. Read a linked PR or issue only when an unsettled reason could change the recommendation.
   - **Whether that reason applies here**, tested against the intent doc: its desired differences and inherited behavior for an upstream, or what its `## Influences` bullet says the skill took. A local decision can stand on its own reason when upstream's stays unknown.
   - **A recommendation**: adopt, adapt or skip.
3. For removed wording, first check whether the instruction moved, became redundant, conflicted with another instruction, or reflects a changed goal upstream. "The model now does this by default" does not show that it holds for this repository's skills, even when upstream says so. When the recommendation turns on it, propose a trial that runs tasks with and without the instruction, for the user to request.
4. If a truncated patch could hide something that would reverse a consequential recommendation, read the full change in the clone before recommending.

Group the judged changes by skill, keep upstream changes apart from influence and cited-file changes, and summarise routine changes that share a reason together. In a scheduled check, present them through `carry-me` as its decisions and questions rather than as a separate report.

When a sync adopts a change, or keeps a lasting difference from upstream, put the local reason in the intent doc as a _Why:_ under the item it affects, and update or remove desired differences that upstream now matches. Keep decision history out of intent docs: a declined influence change is recorded nowhere, and its pin moves only in a sync the user approved.

## Apply a sync

1. Apply the smallest changes that satisfy the intent documents. Keep unchanged upstream wording where it fits, and avoid unrelated refactors or invocation changes. Surface conflicts with intent instead of rewriting requirements to match upstream. Preserve required copyright and permission notices.
2. Refresh the affected documents' `## Upstream` → `### Diff` sections and move their influence pins:

   ```sh
   python3 tools/upstream_snapshots.py --sync URL --ref SHA
   ```

   Use the full target SHA the check reported, so the sync adopts exactly what was reviewed even if upstream has moved since. Repeat `--skill NAME` to limit affected skills. The helper preserves content outside the Diff sections and influence links. It moves every reviewed influence's and cited file's pin to the target, whether you adopted or rejected its changes. The prose defines intent; generated snapshots record implementation differences.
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
