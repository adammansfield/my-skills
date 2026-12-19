# Build and Land

Takes a task from its current state to a merged pull request without the user watching, by running this collection's design, build, review and integration skills in order and merging at one readiness gate.

## Invocation

Follow the implicit user-invoked pattern in [skill mechanics](../../skills/writing-for-agents/references/SKILL-MECHANICS.md#invocation), with the description `Use when the user requests "build and land" or "take it home".` Keep model invocation enabled so each phrase selects the skill, and add no broader trigger: the skill pushes and merges, so it must run only when asked by name.

- "Build and land" names what happens to the work. Both it and its review-stop sibling, [Build and Hold](build-and-hold.md), build the change, open the PR and babysit it; one lands it, the other holds it.
  - _Why:_ "ship" was rejected because shipping usually means released to users, which makes "ship and land" read backwards and "ship and hold" contradict itself.
- "Take it home" is a friendlier phrase for the same skill. It follows this collection's naming: "it" where the agent finishes the work without the user, "me" (as in [Carry Me](carry-me.md)) where the user takes part. "Home" is the merge; the sibling's "there" is an open PR the user decides on.
  - _Why:_ "take it all the way" was dropped because it is everyday speech about tests, refactors or arguments, so it could start an unattended merge by accident. "Take it home" is rare in coding chat, and when said about work it usually means finish and land it.
  - _Why:_ "cook and land" was dropped because "cook" adds nothing over "build", and a third phrase overloads a skill the user starts by name.
- The sibling is `build-and-hold`, with "build and hold" and "take me there".

## Responsibilities

- **Compose, don't restate.** The skill owns the order of the stages and the permissions; each stage's skill owns how it is done:
  1. [Carry Me](carry-me.md), only when there is no agreed scope. The user's confirmation of its decision list is the last point that needs them.
  2. [Implement](implement.md), which calls [TDD](tdd.md) and [Review Code](review-code.md).
  3. [File PR](file-pr.md).
  4. [Babysit PR](babysit-pr.md), with the merge requested.
  5. The report, then [Settle Thread](settle-thread.md).
  - _Why:_ full-send writes each stage inline. Here each stage is a skill the user also runs alone, so a change to one reaches every path that uses it.
- **Check dependencies first.** Before any work, confirm the skills the run needs and stop with the install command for each missing one, as Implement does for TDD.
  - _Why:_ each skill installs separately, and a missing one discovered after the build would strand a half-delivered change.
- **Branch only on the default branch.** On the default branch, create a branch for the task; on any other branch, including a worktree's own, stay on it. This happens before Implement, which commits on whatever branch is checked out. Before filing, rebase onto the branch's base, the default branch unless it already targets another, and confirm the branch holds only this task's commits; commits from other work are a blocker.
  - _Why:_ the user often starts a thread in a worktree that already has its own branch.
- **Permissions.** Invoking the skill grants full-send's set: commit and push the task branch, force-push it with `--force-with-lease` after a rebase, run any proof without asking first (overriding ask-first test rules, not rules on how to test), and merge at the gate. It adds replying to, dismissing and resolving review feedback through Leaving PR Comments, and deleting the branches the run created, remote and local, once GitHub shows the merge. Worktrees the user opened stay. Actions that delete data, touch production or spend money stay out of scope and stop the run to ask.
  - _Why:_ ask-first test rules would stop an unattended run at the first dev server. Granting the review replies and deleting the run's own branches leaves Settle Thread no unasked posts or leftover branches to put to the user, so a merged run settles without them.
- **One gate.** The merge waits for Babysit PR's readiness report and is tied to the head SHA it assessed. If the run ends without a merge, it reports Babysit PR's state and leaves the thread unsettled.
  - _Why:_ [Build and Hold](build-and-hold.md) stops at the same report, so the two paths agree on when a change is safe to merge.
- **Report before settling.** The report gives the PR link, the merge commit, the proof and the decisions made on the user's behalf. Settle Thread then checks only what the report left out, such as leftover temp files, and settles the thread.
- **Ask only when blocked.** A blocked readiness report, unprovable change, ambiguous goal, obsolete PR or out-of-scope action stops the watch and asks with the harness's question tool, recommendation first. Everything else is decided and listed in the report.

## Influences

- [full-send](https://github.com/t3dotgg/tstack/blob/b4260d887cf22bd26617cdf86847138577d46414/skills/full-send/SKILL.md): unattended delivery from current state to a merged PR on an explicit request, its permissions, creating a branch only on the default branch, rebasing before filing, proving each fix before pushing, merging at a gate, reporting the decisions made, and asking with the question tool only when blocked.
- [full-stop](https://github.com/t3dotgg/tstack/blob/b4260d887cf22bd26617cdf86847138577d46414/skills/full-stop/SKILL.md): the split into a merging skill and a sibling that stops for the user's review, which [Build and Hold](build-and-hold.md) follows.
