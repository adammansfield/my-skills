---
name: build-and-land
description: Use when the user requests "build and land", "cook and land" or "take it all the way".
---

# Build and Land

Take the task from its current state to a merged pull request without the user watching. Assume this autonomy only when the user asked for this skill.

## Permissions granted

- Commit, push the task branch and open its pull request.
- Force-push the task branch with `--force-with-lease` after a rebase.
- Run whatever proof or tests the change needs without asking first, including browser, simulator or device, app and dev-server checks. This overrides rules that say to ask before testing, not repository rules on how to test or which permanent tests to keep.
- Reply to, dismiss and resolve review feedback on the pull request, through `leaving-pr-comments`.
- Merge the pull request once `babysit-pr` reports it ready.
- Once GitHub shows the pull request merged, delete the branches this run created, both the remote and the local one. Leave worktrees the user opened.

Actions that delete data, touch production or spend money stay out of scope.

## Steps

1. **Check the skills.** Before any work, confirm that `implement`, `file-pr`, `babysit-pr`, `leaving-pr-comments` and `settle-thread` are available, and `carry-me` if step 2 needs it. For each missing one, show `npx skills add adammansfield/my-skills --skill <name>` and stop.
2. **Agree the scope.** A confirmed `carry-me` or `guide-me` conversation, a spec or a ticket is agreed scope. Otherwise follow `carry-me` now. The unattended run starts when the user confirms its decision list.
3. **Branch.** On the default branch, create a branch for this task. On any other branch, including a worktree's own, stay on it.
4. **Build.** Follow `implement` for the agreed scope, committing on this branch.
5. **Open the PR.** Fetch and rebase onto the latest base branch, which is the default branch unless the branch already targets another, and prove the change again if the rebase brought in new commits. Confirm the branch holds only this task's commits, then follow `file-pr`.
6. **Babysit and merge.** Follow `babysit-pr` with the merge requested. Prove each fix before pushing it.
7. **Clean up.** Once GitHub shows the merge, delete the branches this run created.
8. **Report.** Give the PR link, the merge commit, the proof, and the decisions you made on the user's behalf. Then follow `settle-thread`.

If the run ends without a merge, report the state `babysit-pr` reported, with the PR link, and leave the thread unsettled.

## Asking the user

If blocked, stop watching the pull request and ask with the harness's question tool, giving the PR link, the blocker and options with your recommendation first. Blockers include `babysit-pr` reporting the PR blocked, a change you cannot prove, an ambiguous goal, an obsolete PR, a branch that already holds commits from other work, and a step that needs an out-of-scope action. Decide everything else yourself and list those calls in the report.
