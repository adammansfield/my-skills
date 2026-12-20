# Direct push

Land the task on the remote default branch with a fast-forward push and no pull request. Follow `SKILL.md` with the replacements below. Step 2, Agree the scope, and step 4, Build, stay as they are.

## Permissions granted

The permissions to commit and to run proof stand, and so do the out-of-scope actions. These replace the rest:

- Push the commit that passed the gate to the remote default branch, as a fast-forward. Never force-push that branch or bypass a hook or branch protection.
- Update the local default branch as step 7 allows.
- Once the remote default branch holds the task's commits, delete the local branch and worktree this run created.

The task branch itself stays local.

## Steps

1. **Check the skills.** As in `SKILL.md`, but only for `implement` and `settle-thread`, and `carry-me` if step 2 needs it.

3. **Branch.** Fetch first.
   - On the default branch, create the task branch from the remote default branch, or from the local one if all its unpushed commits belong to this task. Otherwise bring along only this task's unpushed commits.
   - On any other branch, stay on it. If it has an open pull request or targets another base, ask whether to land through a pull request instead, which follows `SKILL.md` from step 1. If it carries other work's commits that are also on the local default branch, rebase this task's commits onto the remote default branch without them.
   - Leave other work's unpushed commits on the local default branch and list them in the report. Ask only if the task depends on them.
   - If the checkout holds uncommitted changes from other work, leave them there and build on a new task branch in a new worktree, so they cannot block the rebase or reach the checks. Move this task's own uncommitted changes there.

5. **Pass the gate.** Fetch and rebase onto the remote default branch, then confirm every condition on the resulting head commit. Checks and proof from before the rebase count only if the rebase changed nothing.
   - The remote default branch is its ancestor, and every commit between them belongs to this task.
   - The full suite and the project's other checks pass on this exact commit, with no other changes in the checkout.
   - Proof covers every change in the diff. Where the repository has no automated checks, direct proof is enough; report what it cannot establish.
   - The review `implement` ran is finished, and its confirmed must and should findings are fixed.

6. **Push and check CI.** Push that commit by its SHA to the remote default branch.
   - If the push is refused because the remote moved, repeat step 5 and push again, up to three times, then ask. Ask about any other refusal. If the outcome is unclear, fetch and look for the commit on the remote before pushing again.
   - If the repository runs CI on the default branch, wait for its result on the pushed commit. If this change broke it, fix it once through steps 5 and 6, then ask. Fix forward rather than revert, because other sessions may have built on the commit. If you cannot read the result, say so in the report.

7. **Clean up.** Fetch and confirm the remote default branch holds the task's commits.
   - If this run started on the local default branch, return to it and fast-forward it. If it has diverged only by commits that already landed, as `git cherry` shows, rebase it onto the remote default branch instead. If neither works cleanly, leave it as it is.
   - If a worktree other than the one this run started in has the default branch checked out, leave it alone, since another session may be using it.
   - Delete the branch and worktree this run created.

8. **Report.** If CI is still failing, lead with "landed, CI failing". Give the landed commits with a link, the proof, the CI result, the decisions you made on the user's behalf, and how far the local default branch is behind or diverged from the remote. Then follow `settle-thread`, or leave the thread unsettled if CI is still failing.

If the run ends without landing, report the branch, its head SHA and the gate condition that failed, and leave the thread unsettled.

## Asking the user

Ask as `SKILL.md` says, giving the branch and head SHA in place of the PR link. A gate condition you cannot meet is a blocker; other work's commits on the branch are one only if step 3 cannot leave them out.
