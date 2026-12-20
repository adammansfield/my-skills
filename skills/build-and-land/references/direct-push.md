# Direct push

Land the task on the remote default branch with a fast-forward push and no pull request. Follow `SKILL.md` with the replacements below. Step 2, Agree the scope, and step 4, Build, stay as they are.

## Permissions granted

The permissions to commit and to run proof stand, and so do the out-of-scope actions. These replace the rest:

- Push the commit that passed the gate to the remote default branch, as a fast-forward. Never force-push that branch or bypass a hook or branch protection.
- Fast-forward the local default branch as step 7 allows.
- Once the remote default branch holds the task's commits, delete the local branch this run created.

The task branch itself stays local.

## Steps

1. **Check the skills.** Only `implement` and `settle-thread` are needed, and `carry-me` if step 2 needs it.

3. **Branch.** Fetch first.
   - On the default branch, create the task branch from the remote default branch. Leave other work's unpushed commits where they are and list them in the report; ask only if the task depends on them. Bring along unpushed commits that belong to this task.
   - On any other branch, stay on it. If it has an open pull request or targets another base, ask whether to land through a pull request instead.

5. **Pass the gate.** Fetch and rebase onto the remote default branch, then confirm every condition on the resulting head commit:
   - The remote default branch is its ancestor, and every commit between them belongs to this task.
   - The full suite and the project's other checks pass on this exact commit. Results from before the rebase count only if the rebase changed nothing.
   - Proof covers every change in the diff. Where the repository has no automated checks, direct proof is enough; report what it cannot establish.
   - The review `implement` ran is finished, and its confirmed must and should findings are fixed.

6. **Push and check CI.** Push that commit by its SHA to the remote default branch.
   - If the push is refused because the remote moved, repeat step 5 and push again, up to three times, then ask. Ask about any other refusal. If the outcome is unclear, fetch and look for the commit on the remote before pushing again.
   - If the repository runs CI on the default branch, wait for its result on the pushed commit. If this change broke it, fix it once through steps 5 and 6, then ask. Fix forward rather than revert, because other sessions may have built on the commit. If you cannot read the result, say so in the report.

7. **Clean up.** Fetch and confirm the remote default branch holds the task's commits.
   - If this run started on the local default branch, switch back to it and fast-forward it. If it cannot fast-forward cleanly, leave it as it is.
   - If another worktree has the default branch checked out, leave it alone, since another session may be using it.
   - Delete the branch this run created.

8. **Report.** Give the landed commits with a link, the proof, the CI result, the decisions you made on the user's behalf, and how far the local default branch is behind or diverged from the remote. Then follow `settle-thread`. If CI is still failing, report "landed, CI failing" and leave the thread unsettled.

If the run ends without landing, report the branch, its head SHA and the gate condition that failed, and leave the thread unsettled.

## Asking the user

Ask as `SKILL.md` says, giving the branch and head SHA in place of the PR link. A gate condition you cannot meet is a blocker.
