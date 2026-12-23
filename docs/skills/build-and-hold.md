# Build and Hold

Takes a task from its current state to a change ready to land without the user watching, by running the same design, build, review and integration skills as Build and Land, then holds it at the same readiness gate for the user's decision: as a pull request, or as a local branch where the user or the repository asks for a direct push.

## Invocation

Follow the implicit user-invoked pattern in [skill mechanics](../../skills/writing-for-agents/references/SKILL-MECHANICS.md#invocation), with the description `Use when the user requests "build and hold" or "take me there".` Keep model invocation enabled so each phrase selects the skill, and add no broader trigger: the skill can push and open a pull request, so it must run only when asked by name.

- [Build and Land](build-and-land.md) reserved both phrases. "Build and hold" names what happens to the work: both siblings build the change and take it to the same gate; one lands it, this one holds it.
- "Take me there" uses "me" because the user takes part: "there" is a held change the user decides on, where Build and Land's "home" is the default branch.

## Influences

- [full-stop](https://github.com/t3dotgg/tstack/blob/b4260d887cf22bd26617cdf86847138577d46414/skills/full-stop/SKILL.md): stopping at the merge gate instead of merging, never merging, enabling auto-merge, entering a merge queue, pushing to the default branch or delegating a merge, turning off existing auto-merge and leaving any merge queue before each push, stopping the watch at the handoff, a handoff report that confirms on live GitHub that the PR is open and unmerged, and converting the PR to draft when the user pushes back.

## Upstream

### Sources

[build-and-land](../../skills/build-and-land/SKILL.md).

### Desired differences

- Use the name `build-and-hold`, the description quoted in `## Invocation`, the display name "Build and Hold", and the short description "Build and prove a change unattended, then hold it for review".
  - _Why:_ the short description fits both landing methods and ends on the hold, within the 64-character limit.
- Open with: "Take the task from its current state to a change ready to land without the user watching, then hold it for the user's decision."
- In `## Landing method`, start with "Hold a pull request", and for a direct push point to `references/hold-before-push.md`, which holds a local branch instead and replaces the permissions, hold and steps that involve a pull request. The method is chosen as in Build and Land, by the same sentence.
  - _Why:_ opening a pull request in a repository that uses none would leave the user a review surface and cleanup they opted out of. The same gate works one step earlier, stopping before the push instead of before the merge.
- In `references/hold-before-push.md`, follow steps 3 and 5 of `references/direct-push.md` in the `build-and-land` skill's folder to branch and pass the gate, and steps 5 to 8 when the user asks to land. Check for `build-and-land` along with `implement`; if it lacks that file, show its install command and stop. Read the file without invoking the skill. Where it says `SKILL.md`, use this skill's, and offer to hold a pull request where it offers to land one.
  - _Why:_ one procedure keeps both skills agreeing on when a change is safe to push. `### Diff` covers only `SKILL.md` and `agents/openai.yaml`, so a copy could drift unnoticed, and a third skill would be another name to remember. Skills install separately, so an older `build-and-land` may not have the file yet. Invoking Build and Land, or following its `SKILL.md` from the shared file, would land the change without the hold.
- In the same file, push nothing until the user asks in the thread to land the change, not even the task branch, and leave the local default branch alone. The procedure's permissions apply from that request and cover that landing. Landing starts again at the gate.
  - _Why:_ the remote may have moved while the branch was held; results still count when the rebase changes nothing.
- Its handoff reports the branch, head SHA, worktree, a command that shows the diff, the evidence for each gate condition, the review outcome with any commits made after the review, the decisions, other work's commits left out and the remaining risks, says nothing was pushed, and leaves the branch, worktree and thread as they are.
  - _Why:_ with no pull request page, the report has to tell the user where the change is and how to read it.
- Its cases after the handoff are those below without the draft, comment and queue steps, plus a request for a pull request instead, which follows `SKILL.md` from step 1 and keeps the work done.
- In the permissions, replace "Merge the pull request once `babysit-pr` reports it ready." with permission to convert the pull request to draft and back to ready, turn off its auto-merge and remove it from a merge queue, followed by "Merge the pull request when the user asks for the merge in this thread, once `babysit-pr` reports it ready." Branch deletion follows "that merge".
  - _Why:_ the draft, auto-merge and queue changes are how the hold keeps the PR from merging; a run that could not make them would have to ask at every pushback.
  - _Why:_ the user's request to merge, not the readiness report, is the go-ahead, and the thread is where it comes. Deleting the run's branches then needs no separate yes: the user is present and asked to finish, and a branch whose commits are on the base can be restored.
- Add a `## The hold` section after the permissions: the merge is the user's decision; leave the PR open with automatic merging off; on the agent's own initiative, never merge, enable auto-merge, enter a merge queue or delegate a merge; in a separate sentence, never push to the default branch; turn off auto-merge and leave any merge queue when taking over an existing PR, before each push and at the handoff; if that cannot be done or confirmed, the PR is blocked; a merge the user asks for lifts the hold for that merge, including the repository's merge queue or auto-merge.
  - _Why:_ running `babysit-pr` without a merge request stops the agent from merging, but not an auto-merge or a queue entry that is already set, which would merge the PR as soon as it is ready. Auto-merge stays legal for Build and Land, so the guard belongs here rather than in Babysit PR's readiness gate.
  - _Why:_ "on your own initiative" leads the list so that it covers every way to merge, the default-branch push stays a separate, unconditional sentence, and the lifting sentence lets `babysit-pr` merge through a required merge queue, so the guard never refuses the user.
- Drop `settle-thread` from step 1's dependency check.
  - _Why:_ only the cases after the handoff use it, so a missing copy must not block delivery.
- Step 6 is "**Babysit to the gate.**", following `babysit-pr` without a merge request.
- Replace the cleanup and report steps, and the line on a run that ends without a merge, with step 7, "**Hand off.**": when `babysit-pr` reports the PR ready or waiting for approval, confirm on live GitHub that the PR is open, unmerged, not a draft, with auto-merge off and outside any merge queue, at the head assessed, returning to step 6 if the head moved; then stop watching and report the PR link, the head SHA, the state with its evidence, what was confirmed on GitHub, the proof, the review outcome, the decisions made on the user's behalf and the remaining risks; say that watching stopped and that the user can review in the thread or on GitHub and then ask the agent to address it; leave the thread unsettled.
  - _Why:_ Babysit PR already stops watching when it reports without a merge request, and T3 Code asks for the watch to end at a handback. A watch kept until the user merges would wake on every comment, check and conflict for days, and acting on those wakes would push without the user's go.
  - _Why:_ the thread stays unsettled because the merge decision is still pending there; a blocked state asks with the question tool, as before.
  - _Why:_ the confirmation comes before the report so a head that moved after the assessment goes back through the gate, and the report carries what was confirmed.
- Add after the steps: "If someone merges or closes the pull request during the run, stop and report that outcome."
  - _Why:_ it is neither a held PR nor a fourth readiness state, so the report must not present it as either.
- Add a `## After the handoff` section before `## Asking the user`, opening "Push nothing until the user asks for a change or a merge.", with four cases, then "If `settle-thread` is not available when a case calls for it, say so and leave the thread unsettled.":
  - A change or disagreement, including a request to address the user's review on GitHub: convert the PR to draft before investigating, read the user's unresolved review comments and requested changes when pointed to GitHub, make and prove the revision, push, reply to each of the user's review comments through `leaving-pr-comments` and resolve each addressed thread once the reply posts, mark the PR ready, then repeat steps 6 and 7. If no change is needed, or the revision cannot be finished, explain why and ask, keeping the PR a draft until the user decides; if the user keeps the change as it is, mark the PR ready and repeat steps 6 and 7.
  - A question: answer it and leave the PR as it is, handling it as a change if the answer leads to one.
  - A request to merge, with "merge it" as the only example: mark a PR the agent left as a draft ready first, then follow `babysit-pr` with the merge requested on the current head, asking as in `## Asking the user` if it reports the PR blocked, and once GitHub shows the merge delete the run's branches, report the merge commit and follow `settle-thread`.
  - The user merged or closed the PR on GitHub: confirm that there, then follow `settle-thread`, which deletes the run's branches once their work is on origin and asks about any others.
  - _Why:_ "nothing pushes without the user's go" follows Lauren's [Autopilot-stack](https://github.com/cursor/plugins/blob/c49a83a23da9d0c91acaa9be218beeee1708e908/pstack/skills/poteto-mode/playbooks/autopilot-stack.md). It is a playbook within `poteto-mode` rather than a skill, so it is credited here as a cited file rather than listed as an influence; upstream checks still compare it from its pin.
  - _Why:_ a draft blocks the merge while a disputed change is reworked. Full-stop also prefixes the title with `WIP:`, but PR titles often become commit messages, and the draft already blocks merging.
  - _Why:_ a question alone leaves the PR ready, so answering one does not trigger the review bots that a return from draft would.
  - _Why:_ "address my review" lets a user who reviews on GitHub reach the agent without a watch running after the handoff.
  - _Why:_ resolving the user's addressed threads lets the gate pass, since Babysit PR's watcher reports any unresolved thread as blocking; the user can reopen one.
  - _Why:_ a draft kept until the user decides cannot be merged by mistake while the disagreement stands, as full-stop keeps its draft when handing back unresolved.
  - _Why:_ while `babysit-pr` has a merge requested it keeps watching for a missing approval and rebases a branch that fell behind, so only a blocked report stops the merge path.
  - _Why:_ the example leaves out "take it home" because it is Build and Land's trigger phrase, and saying it would also load that skill.
  - _Why:_ a merge from the GitHub button wakes nothing, so the user's later word reaches `settle-thread`. It deletes only local branches unasked, and only once their work is on origin, so a closed PR's remote branch still keeps its work until the user decides.

### Inherited behavior to preserve

- Assume the autonomy only when the user asked for this skill, and keep actions that delete data, touch production or spend money out of scope.
- Grant committing, pushing the task branch, opening its PR, `--force-with-lease` after a rebase, any proof without asking first (overriding ask-first test rules, not rules on how to test), and replying to, dismissing and resolving review feedback through `leaving-pr-comments`.
- Check every needed skill before any work, showing the install command for each missing one and stopping.
- Treat a confirmed `carry-me` conversation, in either mode, a spec or a ticket as agreed scope, otherwise follow `carry-me`; the unattended run starts when the user confirms.
- Branch only on the default branch, follow `implement`, then rebase onto the base, prove again if the rebase brought in commits, confirm the branch holds only this task's commits and follow `file-pr`.
- Prove each fix before pushing it.
- When blocked, stop watching and ask with the harness's question tool, recommendation first; decide everything else and list those calls in the report. A hold that cannot turn off auto-merge or leave a merge queue is blocked, so it asks here.

### Diff

Compared with the working-tree [`build-and-land`](../../skills/build-and-land/SKILL.md) files. Minus lines are upstream; plus lines are local. The sections above define intended behavior; this snapshot records the implementation and is kept current by the pre-commit check.

#### SKILL.md

````diff
--- upstream/skills/build-and-land/SKILL.md
+++ skills/build-and-hold/SKILL.md
@@ -1,17 +1,17 @@
 ---
-name: build-and-land
-description: Use when the user requests "build and land" or "take it home".
+name: build-and-hold
+description: Use when the user requests "build and hold" or "take me there".
 ---
 
-# Build and Land
+# Build and Hold
 
-Take the task from its current state to the default branch without the user watching. Assume this autonomy only when the user asked for this skill.
+Take the task from its current state to a change ready to land without the user watching, then hold it for the user's decision. Assume this autonomy only when the user asked for this skill.
 
 ## Landing method
 
-Land through a pull request, as written below, unless the user or the repository's agent instructions ask for a direct push, as in "When using `build-and-land` or `build-and-hold`, land changes with a direct push to the default branch, without opening a pull request." What the user says in this conversation wins in either direction. A repository without CI or past pull requests has not asked for one.
+Hold a pull request, as written below, unless the user or the repository's agent instructions ask for a direct push, as in "When using `build-and-land` or `build-and-hold`, land changes with a direct push to the default branch, without opening a pull request." What the user says in this conversation wins in either direction. A repository without CI or past pull requests has not asked for one.
 
-For a direct push, read [`direct-push.md`](references/direct-push.md) before step 1: it replaces the permissions and steps that involve a pull request.
+For a direct push, read [`hold-before-push.md`](references/hold-before-push.md) before step 1: it holds a local branch instead and replaces the permissions, hold and steps that involve a pull request.
 
 ## Permissions granted
 
@@ -19,23 +19,38 @@
 - Force-push the task branch with `--force-with-lease` after a rebase.
 - Run whatever proof or tests the change needs without asking first, including browser, simulator or device, app and dev-server checks. This overrides rules that say to ask before testing, not repository rules on how to test or which permanent tests to keep.
 - Reply to, dismiss and resolve review feedback on the pull request, through `leaving-pr-comments`.
-- Merge the pull request once `babysit-pr` reports it ready.
-- Once GitHub shows the pull request merged, delete the branches this run created, both the remote and the local one. Leave worktrees the user opened.
+- Convert the pull request to draft and back to ready, turn off its auto-merge and remove it from a merge queue.
+- Merge the pull request when the user asks for the merge in this thread, once `babysit-pr` reports it ready.
+- Once GitHub shows that merge, delete the branches this run created, both the remote and the local one. Leave worktrees the user opened.
 
 Actions that delete data, touch production or spend money stay out of scope.
 
+## The hold
+
+The merge is the user's decision. Leave the pull request open with automatic merging off. On your own initiative, never merge, enable auto-merge, enter a merge queue or delegate a merge. Never push to the default branch. Turn off auto-merge and remove the pull request from any merge queue when you take over an existing pull request, before each push and at the handoff. If you cannot, or cannot confirm it, the pull request is blocked. A merge the user asks for lifts the hold for that merge, including the repository's merge queue or auto-merge.
+
 ## Steps
 
-1. **Check the skills.** Before any work, confirm that `implement`, `file-pr`, `babysit-pr`, `leaving-pr-comments` and `settle-thread` are available, and `carry-me` if step 2 needs it. For each missing one, show `npx skills add adammansfield/my-skills --skill <name>` and stop.
+1. **Check the skills.** Before any work, confirm that `implement`, `file-pr`, `babysit-pr` and `leaving-pr-comments` are available, and `carry-me` if step 2 needs it. For each missing one, show `npx skills add adammansfield/my-skills --skill <name>` and stop.
 2. **Agree the scope.** A confirmed `carry-me` conversation, in either mode, a spec or a ticket is agreed scope. Otherwise follow `carry-me` now. The unattended run starts when the user confirms its decision list.
 3. **Branch.** On the default branch, create a branch for this task. On any other branch, including a worktree's own, stay on it.
 4. **Build.** Follow `implement` for the agreed scope, committing on this branch.
 5. **Open the PR.** Fetch and rebase onto the latest base branch, which is the default branch unless the branch already targets another, and prove the change again if the rebase brought in new commits. Confirm the branch holds only this task's commits, then follow `file-pr`.
-6. **Babysit and merge.** Follow `babysit-pr` with the merge requested. Prove each fix before pushing it.
-7. **Clean up.** Once GitHub shows the merge, delete the branches this run created.
-8. **Report.** Give the PR link, the merge commit, the proof, and the decisions you made on the user's behalf. Then follow `settle-thread`.
+6. **Babysit to the gate.** Follow `babysit-pr` without a merge request. Prove each fix before pushing it.
+7. **Hand off.** When `babysit-pr` reports the pull request ready or waiting for approval, confirm on live GitHub that it is open, unmerged, not a draft, with auto-merge off and outside any merge queue, at the head `babysit-pr` assessed; if the head has moved, return to step 6. Then stop watching and report the PR link, the head SHA, the state with its evidence, what you confirmed on GitHub, the proof, the review outcome, the decisions you made on the user's behalf and the risks that remain. Say that you have stopped watching, and that the user can review here or on GitHub and then ask you to address it. Leave the thread unsettled.
 
-If the run ends without a merge, report the state `babysit-pr` reported, with the PR link, and leave the thread unsettled.
+If someone merges or closes the pull request during the run, stop and report that outcome.
+
+## After the handoff
+
+Push nothing until the user asks for a change or a merge.
+
+- **A change or disagreement**, including a request to address their review on GitHub: convert the pull request to draft before investigating. When they point you to GitHub, read their unresolved review comments and requested changes. Make and prove the revision, push it, reply to each of their review comments through `leaving-pr-comments` and resolve each thread you addressed once your reply posts, mark the pull request ready, then repeat steps 6 and 7. If you find no change is needed, or cannot finish the revision, explain why and ask, keeping the pull request a draft until the user decides. If they keep the change as it is, mark the pull request ready and repeat steps 6 and 7.
+- **A question** about the change: answer it and leave the pull request as it is. If the answer leads to a change, handle it as a change.
+- **A request to merge**, such as "merge it": if you left the pull request a draft, mark it ready first. Follow `babysit-pr` with the merge requested, assessing the current head, and ask as below if it reports the pull request blocked. Once GitHub shows the merge, delete the branches this run created, report the merge commit, then follow `settle-thread`.
+- **The user merged or closed it** on GitHub: confirm that there, then follow `settle-thread`, which deletes the branches this run created once their work is on origin and asks about any others.
+
+If `settle-thread` is not available when a case calls for it, say so and leave the thread unsettled.
 
 ## Asking the user
 
````

#### agents/openai.yaml

````diff
--- upstream/skills/build-and-land/agents/openai.yaml
+++ skills/build-and-hold/agents/openai.yaml
@@ -1,3 +1,3 @@
 interface:
-  display_name: "Build and Land"
-  short_description: "Build, prove and land a change unattended, by PR or direct push"
+  display_name: "Build and Hold"
+  short_description: "Build and prove a change unattended, then hold it for review"
````
