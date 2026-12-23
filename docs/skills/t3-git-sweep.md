# T3 Git Sweep

Deletes the branches, backup refs and checkpoint refs that settled T3 Code threads leave in a repository, so the leftovers of stopped, interrupted and finished threads do not pile up.

## Invocation

Follow the explicit user-invoked pattern in [skill mechanics](../../skills/writing-for-agents/references/SKILL-MECHANICS.md#invocation), with the description `Delete the branches, backup refs and checkpoint refs that settled T3 Code threads leave in a repository, after a dry run you review.`

- Keep it explicit: the user starts it by name or from a scheduled prompt.
  - _Why:_ it deletes refs, and nothing in an ordinary request should start it.

## Behavior

- Let `scripts/sweep.mts` make every decision; the skill runs it, recommends on what it skipped, reports and relays answers. Deletion happens only inside the script.
  - _Why:_ the same rules then apply on every run, and the script's tests cover them.
- Clear what T3 Code threads leave behind, and other backup refs only on approval, and name the skill for T3. Leave hand-made branches, stashes, remote-tracking refs and `git gc` to the user and Git.
  - _Why:_ a settled thread is the signal that its work is finished, and other Git leftovers have no such signal. The sweep stops without T3's database, and the name `git-sweep` read as general Git cleanup.
- Count a branch as T3's only when a thread of this repository's T3 project recorded it with a worktree, whatever its prefix, and never a base.
  - _Why:_ T3 lets each project set its own branch prefix, and a person can make branches under the same prefix by hand. A prefix rule missed branches under a project's own prefix and could catch hand-made ones.
- Delete a branch only once every thread naming it, or that thread's root, has been settled, archived or deleted for 24 hours, the branch is checked out in no worktree, and its work is on origin: its tip on an origin base, every commit there by `git cherry`, merging it into origin's base changes nothing, or its commits split into consecutive runs whose combined diffs each match a commit origin's base gained since the merge base by `git patch-id`, giving up after 20 diffs. A thread never settled holds its branch however long it sits.
  - _Why:_ settling is the user's signal that a thread is finished, and an unsettled thread may still be resumed. Work is often reworded or squashed as it lands, which only the patch and tree tests see. The tree test conflicts once the base edits the same lines after a squash merge, and a stacked branch squash-merged one PR at a time matches no single commit; both left merged branches for the user to delete by hand.
- Leave worktrees, and the folders they occupy, to T3's Storage cleanup; the report suggests that setting when branches wait on a worktree.
  - _Why:_ T3 already removes a settled thread's worktree by its own setting, with rules about local files the sweep need not repeat, but it never deletes the branch. Dropping worktree removal halved the script and removed its only deletion of files.
- Take no hold time from T3's settings: a branch and a thread's checkpoint refs wait for T3 to remove the worktree, and a fixed 24 hours covers what has no worktree.
  - _Why:_ the worktree gate already follows whatever the user set, and reading T3's settings file, with its per-project overrides, would add a second private format to track.
- Delete a branch's `refs/backup/<branch>` with it, or once its branch is gone and the threads naming it are released. Keep a backup ref whose branch exists, and report any other backup ref whose branch is gone for approval.
  - _Why:_ other tools and people make backup refs too.
- Read everything before deleting, delete each ref itself, never a branch it points at, only at the commit the checks saw, and turn a failed deletion, or branch settings left behind, into a reported error on one line rather than a stop.
  - _Why:_ a run that stopped partway once deleted refs without reporting their commits, which are what the user needs to restore them. A branch whose worktree folder is gone cannot be deleted until `git worktree prune`, so it waits like one still in a worktree. A `t3-merge-base` setting left behind would count as a base on every later run.
- Treat a branch that a worktree is rebasing or bisecting, or that its rebase will update, as checked out there, though the worktree lists itself as detached.
  - _Why:_ deleting a ref directly skips the check `git branch -D` makes, and the rebase would finish onto a branch that no longer exists.
- Check every thread's payload keys and timestamps, and stop when one is missing or unreadable; take a thread's root from the lineage T3 records.
  - _Why:_ checking only threads with a branch would miss a rename of both worktree fields, after which every checkpoint would look worktree-free, and an unreadable time would release items at once.
- Delete a released thread's checkpoint refs in both layouts, `refs/t3/orchestration-v2/checkpoints/...` and the older `refs/t3/checkpoints/<base64url thread id>/turn/<n>`, once its worktree is gone. Delete a current-layout ref of no thread once its commit is 24 hours old; leave old-layout refs of no known thread to the user.
  - _Why:_ T3 deletes checkpoint refs only for deleted threads and stopped writing the old layout in October 2026, so both build up. Every ref slows `git fetch` and ref listings. `git config fetch.hideRefs refs/t3` speeds fetches in the meantime.
- Approve an item as `<item>@<sha>`, exactly as the report prints it, and delete it only while its tip is still that commit; an approval implies `apply`.
  - _Why:_ with any prefix possible, a name alone could match two items, and a branch can move between the report and the answer.
- Find the repository from the working directory. Take a branch's base from `branch.<b>.t3-merge-base`, else origin's default branch, and let repeatable `t3GitSweep.base` settings add bases a tip may be on. Leave a branch whose base cannot be determined for review.
  - _Why:_ a globally installed skill has no repository of its own, and T3 records the base it cut each worktree from.
- Treat a T3 branch that another branch's `t3-merge-base` names as a base, so it stays until that setting is removed.
  - _Why:_ a branch cut from another T3 branch may still rebase onto it and diff against it while its own thread is open. The cost is that a setting left on a branch kept by hand holds the base until someone removes it.
- Read T3's database read-only, and stop before deleting anything when a table, column or payload key it reads is missing.
  - _Why:_ the database is T3's private, undocumented format, which can change in any release.
- Say that a dry run still fetches the bases and writes loose objects for the merge test, and changes no branch or ref.
  - _Why:_ a fully read-only dry run would need a second merge test.
- Ship the script as TypeScript run by Node 22.18 or newer, or Bun 1.4 or newer, using only `node:` modules. The pre-commit hook runs `sweep.test.mts` when the skill's TypeScript is staged.
  - _Why:_ the script began as TypeScript, chosen over Python for speed, and `node:sqlite` runs under both runtimes.
- Keep the decisions in a function that takes what the script read and the git commands it runs, so the tests run it in-process with git replaced, and keep a single real run against a repository built in one `git fast-import`.
  - _Why:_ a test that builds a repository spawns dozens of git processes at about 130 ms each on Windows. The first suite built one per test and took over a minute; the hook runs it on every commit to the script.
- Recommend on each skipped item with the 🤖, 🟢 and ❓ markers, getting a blind second opinion only for a Delete that loses commits on no origin branch, and number items so a terse reply answers them. Items the user saw and kept stay quiet until their state changes.
  - _Why:_ the same report shape as Carry Me lets a short reply finish a sweep, and only deletions that lose work warrant a second look.
- After an apply run whose report asks nothing, follow `settle-thread`; a dry run never settles.
  - _Why:_ a scheduled sweep should leave no open thread when it has nothing to ask.
