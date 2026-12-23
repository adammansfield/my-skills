---
name: build-and-hold
description: Use when the user requests "build and hold" or "take me there".
---

# Build and Hold

Take the task from its current state to a change ready to land without the user watching, then hold it for the user's decision. Assume this autonomy only when the user asked for this skill.

## Landing method

Hold a pull request, as written below, unless the user or the repository's agent instructions ask for a direct push, as in "When using `build-and-land` or `build-and-hold`, land changes with a direct push to the default branch, without opening a pull request." What the user says in this conversation wins in either direction. A repository without CI or past pull requests has not asked for one.

For a direct push, read [`hold-before-push.md`](references/hold-before-push.md) before step 1: it holds a local branch instead and replaces the permissions, hold and steps that involve a pull request.

## Permissions granted

- Commit, push the task branch and open its pull request.
- Force-push the task branch with `--force-with-lease` after a rebase.
- Run whatever proof or tests the change needs without asking first, including browser, simulator or device, app and dev-server checks. This overrides rules that say to ask before testing, not repository rules on how to test or which permanent tests to keep.
- Reply to, dismiss and resolve review feedback on the pull request, through `leaving-pr-comments`.
- Convert the pull request to draft and back to ready, turn off its auto-merge and remove it from a merge queue.
- Merge the pull request when the user asks for the merge in this thread, once `babysit-pr` reports it ready.
- Once GitHub shows that merge, delete the branches this run created, both the remote and the local one. Leave worktrees the user opened.

Actions that delete data, touch production or spend money stay out of scope.

## The hold

The merge is the user's decision. Leave the pull request open with automatic merging off. On your own initiative, never merge, enable auto-merge, enter a merge queue or delegate a merge. Never push to the default branch. Turn off auto-merge and remove the pull request from any merge queue when you take over an existing pull request, before each push and at the handoff. If you cannot, or cannot confirm it, the pull request is blocked. A merge the user asks for lifts the hold for that merge, including the repository's merge queue or auto-merge.

## Steps

1. **Check the skills.** Before any work, confirm that `implement`, `file-pr`, `babysit-pr` and `leaving-pr-comments` are available, and `carry-me` if step 2 needs it. For each missing one, show `npx skills add adammansfield/my-skills --skill <name>` and stop.
2. **Agree the scope.** A confirmed `carry-me` conversation, in either mode, a spec or a ticket is agreed scope. Otherwise follow `carry-me` now. The unattended run starts when the user confirms its decision list.
3. **Branch.** On the default branch, create a branch for this task. On any other branch, including a worktree's own, stay on it.
4. **Build.** Follow `implement` for the agreed scope, committing on this branch.
5. **Open the PR.** Fetch and rebase onto the latest base branch, which is the default branch unless the branch already targets another, and prove the change again if the rebase brought in new commits. Confirm the branch holds only this task's commits, then follow `file-pr`.
6. **Babysit to the gate.** Follow `babysit-pr` without a merge request. Prove each fix before pushing it.
7. **Hand off.** When `babysit-pr` reports the pull request ready or waiting for approval, confirm on live GitHub that it is open, unmerged, not a draft, with auto-merge off and outside any merge queue, at the head `babysit-pr` assessed; if the head has moved, return to step 6. Then stop watching and report the PR link, the head SHA, the state with its evidence, what you confirmed on GitHub, the proof, the review outcome, the decisions you made on the user's behalf and the risks that remain. Say that you have stopped watching, and that the user can review here or on GitHub and then ask you to address it. Leave the thread unsettled.

If someone merges or closes the pull request during the run, stop and report that outcome.

## After the handoff

Push nothing until the user asks for a change or a merge.

- **A change or disagreement**, including a request to address their review on GitHub: convert the pull request to draft before investigating. When they point you to GitHub, read their unresolved review comments and requested changes. Make and prove the revision, push it, reply to each of their review comments through `leaving-pr-comments` and resolve each thread you addressed once your reply posts, mark the pull request ready, then repeat steps 6 and 7. If you find no change is needed, or cannot finish the revision, explain why and ask, keeping the pull request a draft until the user decides. If they keep the change as it is, mark the pull request ready and repeat steps 6 and 7.
- **A question** about the change: answer it and leave the pull request as it is. If the answer leads to a change, handle it as a change.
- **A request to merge**, such as "merge it": if you left the pull request a draft, mark it ready first. Follow `babysit-pr` with the merge requested, assessing the current head, and ask as below if it reports the pull request blocked. Once GitHub shows the merge, delete the branches this run created, report the merge commit, then follow `settle-thread`.
- **The user merged or closed it** on GitHub: confirm that there, then follow `settle-thread`, which deletes the branches this run created once their work is on origin and asks about any others.

If `settle-thread` is not available when a case calls for it, say so and leave the thread unsettled.

## Asking the user

If blocked, stop watching the pull request and ask with the harness's question tool, giving the PR link, the blocker and options with your recommendation first. Blockers include `babysit-pr` reporting the PR blocked, a change you cannot prove, an ambiguous goal, an obsolete PR, a branch that already holds commits from other work, and a step that needs an out-of-scope action. Decide everything else yourself and list those calls in the report.
