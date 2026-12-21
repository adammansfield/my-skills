# Build and Land

Takes a task from its current state to the default branch without the user watching, by running this collection's design, build, review and integration skills in order and landing at one readiness gate: through a merged pull request, or by a direct push where the user or the repository asks for one.

## Invocation

Follow the implicit user-invoked pattern in [skill mechanics](../../skills/writing-for-agents/references/SKILL-MECHANICS.md#invocation), with the description `Use when the user requests "build and land" or "take it home".` Keep model invocation enabled so each phrase selects the skill, and add no broader trigger: the skill pushes and merges, so it must run only when asked by name.

- "Build and land" names what happens to the work. Both it and its review-stop sibling, [Build and Hold](build-and-hold.md), build the change and take it to the same gate; one lands it, the other holds it.
  - _Why:_ "ship" was rejected because shipping usually means released to users, which makes "ship and land" read backwards and "ship and hold" contradict itself.
- "Take it home" is a friendlier phrase for the same skill. It follows this collection's naming: "it" where the agent finishes the work without the user, "me" (as in [Carry Me](carry-me.md)) where the user takes part. "Home" is the default branch; the sibling's "there" is a held change the user decides on.
  - _Why:_ "take it all the way" was dropped because it is everyday speech about tests, refactors or arguments, so it could start an unattended merge by accident. "Take it home" is rare in coding chat, and when said about work it usually means finish and land it.
  - _Why:_ "cook and land" was dropped because "cook" adds nothing over "build", and a third phrase overloads a skill the user starts by name.
- The sibling is `build-and-hold`, with "build and hold" and "take me there".

## Landing method

The landing method is a pull request by default and a direct push on request. [Build and Hold](build-and-hold.md) shares the choice and the direct push procedure. These rules cover both; `## Responsibilities` describes the pull request path, and everything there that does not involve a pull request holds for both.

- **One skill, with the direct push in `references/direct-push.md`.** `SKILL.md` chooses the method and points to the file, which replaces the permissions and steps that involve a pull request, under the same step numbers. Build and Hold follows steps 3 and 5 to 8 of that file, so a change to them or their numbers must keep it working.
  - _Why:_ the user asks for the same outcome with the same phrase in every repository, so a second skill would only add a name to remember. A run that opens a PR never needs the direct-push steps, so they stay out of its way.
- **Opt in with a sentence.** A repository opts in through its agent instructions, such as `AGENTS.md`: "When using `build-and-land` or `build-and-hold`, land changes with a direct push to the default branch, without opening a pull request." The user's word in the conversation wins in either direction. Missing CI or PR history never selects a direct push.
  - _Why:_ agents already load those instructions, so no config format or parser is needed. "Direct push" is the term both skills branch on, so the sentence selects that path without interpretation. "Land changes with" ties the push to landing, so the sentence does not tell Build and Hold to skip its hold. Guessing from history would publish unreviewed work to the default branch of a new repository.
- **Only the needed skills.** A direct push checks for Implement and Settle Thread, and Carry Me when the scope is open, not the pull request skills.
- **Build on a local task branch.** Create it from the fetched remote default branch, or from the local one when all its unpushed commits are the task's own, or stay on the branch already checked out. Other work's unpushed commits on the local default branch stay there and are reported, even when the checked-out branch was cut from them; the run asks only if the task depends on them. A branch with an open PR or another base is a question, not a bypass.
  - _Why:_ a blocked run leaves nothing half-finished on the default branch, and parallel sessions never need it checked out. Starting from the local branch when its commits are the task's own lets it fast-forward after landing.
- **Keep other work's uncommitted changes out of the build.** When the checkout holds some, build in a new worktree, moving the task's own uncommitted changes there, and delete it after landing.
  - _Why:_ they would block the rebase, and checks that read them could pass on a commit that fails without them. A PR's CI catches that before merging; here nothing would.
- **Its own gate.** After a fetch and rebase, all of these hold on the exact commit to push: it fast-forwards the remote default branch, holds only this task's commits, passes the full suite and project checks, has proof for the whole diff, and has its confirmed must and should findings fixed. Without automated checks, direct proof is enough and the report states its limits.
  - _Why:_ Babysit PR's gate reads a pull request. The checks run after the rebase because no CI stands between the push and the default branch.
- **Implement's review rules stand,** including its disclosed fallback to self-review.
  - _Why:_ the user rejected stopping the run when only that fallback is available; how the work is reviewed stays Implement's decision on both paths.
- **Linear history with the logical commits kept.** Push by SHA as a fast-forward. Never force-push the default branch or bypass a hook or branch protection. When the remote moves first, repeat the gate and push again, up to three times, then ask.
  - _Why:_ squashing would discard the increments Implement verified, and a merge commit per task adds little to a solo repository's history.
- **CI after the push.** Where CI runs on the default branch, wait for it, fix a break this change caused once through the same gate, then ask. Never revert unasked. "Landed, CI failing" leaves the thread unsettled.
  - _Why:_ other sessions may already have built on the commit, so a revert could break their work.
- **Update the local default branch only where it is safe.** When the run started on it, fast-forward it, or rebase it when it has diverged only by commits that already landed. Otherwise, or when a worktree other than the one the run started in has it checked out, leave it and report how far it is behind or diverged.
  - _Why:_ moving a branch that another worktree has checked out would change files under another session. Rebasing onto the landed copies of the same commits drops the duplicates and loses nothing; without it, every later push from the local branch would be refused.

## Responsibilities

- **Compose, don't restate.** The skill owns the order of the stages and the permissions; each stage's skill owns how it is done:
  1. [Carry Me](carry-me.md), only when there is no agreed scope. The user's confirmation of its decision list is the last point that needs them.
  2. [Implement](implement.md), which works test-first and calls [Review Code](review-code.md).
  3. [File PR](file-pr.md).
  4. [Babysit PR](babysit-pr.md), with the merge requested.
  5. The report, then [Settle Thread](settle-thread.md).
  - _Why:_ full-send writes each stage inline. Here each stage is a skill the user also runs alone, so a change to one reaches every path that uses it.
- **Check dependencies first.** Before any work, confirm the skills the run needs and stop with the install command for each missing one, as Implement does for Review Code.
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
