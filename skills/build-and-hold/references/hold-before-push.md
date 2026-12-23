# Hold before a direct push

Take the task to a local branch that has passed the gate, with nothing pushed, and hold it there until the user asks to land it. This file replaces the parts of `SKILL.md` that involve a pull request.

The branch, gate and landing steps are in `references/direct-push.md` in the `build-and-land` skill's folder, called **the procedure** below. Read that file directly; invoking the skill would ask you to land without the hold. Where the procedure says `SKILL.md`, use this skill's, and where its step 3 asks about landing through a pull request, offer to hold that pull request.

## Permissions granted

Commit on the local task branch, run proof as `SKILL.md` allows, and create the worktree the procedure's step 3 may call for. The permissions in the procedure apply only once the user asks in this thread to land the change, and cover that landing. The out-of-scope actions stay out of scope.

## The hold

Landing is the user's decision. Until they ask for it, push nothing, including the task branch, and leave the local default branch as it is.

## Steps

1. **Check the skills.** As in `SKILL.md`, but only for `implement` and `build-and-land`, and `carry-me` if step 2 needs it. If `build-and-land` has no `references/direct-push.md`, it is out of date: show its install command and stop.
2. **Agree the scope.** As in `SKILL.md`.
3. **Branch.** Follow the procedure's step 3.
4. **Build.** As in `SKILL.md`.
5. **Pass the gate.** Follow the procedure's step 5.
6. **Hand off.** Report the branch, its head SHA, the worktree it is in, a command that shows its diff against the remote default branch, the evidence for each gate condition, the review outcome with any commits made after the review, the decisions you made on the user's behalf, other work's commits you left out and the risks that remain. Say that nothing has been pushed, and that the user can review the branch and then ask for changes or ask to land it. Keep the branch and worktree, and leave the thread unsettled.

## After the handoff

- **A change or disagreement:** make and prove the revision on the task branch, commit it, then repeat steps 5 and 6. If you find no change is needed, or cannot finish the revision, explain why and ask.
- **A question:** answer it. If the answer leads to a change, handle it as a change.
- **A request to land**, such as "land it", "push it" or "merge it": follow the procedure from step 5 to its end.
- **A request for a pull request instead:** follow `SKILL.md` from step 1, keeping the work already done.
- **The user landed it themselves:** fetch and confirm the commits are on the remote default branch, then follow `settle-thread`, which deletes the branch this run created once its work is on origin and asks about anything else left, the worktree included unless the harness removes it.

If `settle-thread` is not available when a case calls for it, say so and leave the thread unsettled.

## Asking the user

Ask as the procedure says.
