# Skill roadmap

**Build independent verification next.** [Build and Land](skills/build-and-land.md) and [Build and Hold](skills/build-and-hold.md) take a change through [File PR](skills/file-pr.md) to [Babysit PR](skills/babysit-pr.md)'s readiness gate, one merging there and the other holding the PR for the user. In a repository that asks for direct pushes, both use a local gate instead. In both, the author is the only one who exercises the change.

## What to build next

Try each capability on a single change before running several changes in parallel.

| Priority | Capability | What it should deliver and why it comes here | Sources to study |
| --- | --- | --- | --- |
| 1 | Independent verification | Have someone other than the author exercise the changed behavior. Record what they ran, what they observed and what remains unproven. [Implement](skills/implement.md) checks the work as it goes and [Review Code](skills/review-code.md) looks for defects, but neither has a second party run the result. | Lauren’s [proof principle][pstack-principle-prove-it-works] and [independent verification before merge][play-autopilot-full] |
| 2 | Parallel implementation | Assign independent work to separate workers, integrate their changes and verify the combined result. Parallel work saves time but multiplies coordination costs and the risk of missing an interaction. | Matt’s [implement-spec][matt-implement-spec] and Lauren’s [Feature][play-feature] and [swarm][pstack-swarm] |

Also planned, outside the delivery sequence:

- **Thread recap** (working name `fill-me-in`). After a long thread, explain what it produced overall, one sentence per independent change first, and call [Tutor Me](skills/tutor-me.md) for depth. Verify against the actual work, claim only the thread's own changes, and give items waiting on the user at most one line, leaving loose ends to [Settle Thread](skills/settle-thread.md). Study Lauren’s [ketchup][pstack-ketchup].
- **Alternative designs for one module.** Matt’s [codebase-design][matt-codebase-design] holds the vocabulary behind [Improve Architecture](skills/improve-architecture.md), ways to test a merged module by its kind of dependency, and “design it twice”, where several sub-agents each design a very different interface and the results are compared. Agents may already know most of it, so test before adapting: run the same module redesign with and without it, and compare how different the alternatives are, how useful the tradeoffs are and whether the test plan improves. Adapt only what makes a difference.

## Workflow comparison

Compared on 2026-12-15, the "Understand / Existing code" row on 2026-12-17, the "End to end / Hold for your merge" row on 2026-12-19, the "Design / Improve existing code" row on 2026-12-20, and the "Wrap up / Clean up" row on 2026-12-21. A dash means the collection has no dedicated equivalent. A repeated entry can cover several steps in one run.

| Workflow stage / step | This collection | Theo Browne · tstack | Addy Osmani · Agent Skills | Matt Pocock · Skills | Lauren Tan · pstack |
| --- | --- | --- | --- | --- | --- |
| Understand / Existing code | [Tutor Me](skills/tutor-me.md) explains what it is, how it works and why | — | — | [wait-what][matt-wait-what] re-pitches a message, [teach][matt-teach] runs a course across sessions | [teach][pstack-teach] runs [how][pstack-how] and [why][pstack-why] |
| Design / Clarify the goal | [Guide Me](skills/guide-me.md), [Carry Me](skills/carry-me.md) | Lead agent, optionally [council][tstack-council] | [interview-me][addy-interview-me] | [grill-me][matt-grill-me], [grill-with-docs][matt-grill-with-docs] | [sharpen][pstack-sharpen], [Prototype][play-prototype] |
| Design / Plan | [Guide With Docs](skills/guide-with-docs.md), [Carry With Docs](skills/carry-with-docs.md) | Lead agent | [/spec][cmd-spec], [/planning][cmd-planning] | [to-spec][matt-to-spec], [to-tickets][matt-to-tickets] | [architect][pstack-architect], [Multi-phase plan][play-multi-phase-plan] |
| Design / Improve existing code | [Improve Architecture](skills/improve-architecture.md) surveys for candidates, then designs the ones you pick | — | [code-simplification][addy-code-simplification] simplifies recent changes | [improve-codebase-architecture][matt-improve-codebase-architecture] reports candidates, then interviews you on one | [correct][pstack-correct] removes repeated mistakes, [Refactoring][play-refactoring] reshapes a chosen target |
| Build / Implement | [Implement](skills/implement.md) orders changes and commits verified increments | Lead agent in [full-send][tstack-full-send] | [/build or /build auto][cmd-build] | [implement][matt-implement], [implement-spec][matt-implement-spec] | [Feature][play-feature] delegates coding, [arena][pstack-arena] compares alternatives |
| Build / Test and verify | [Implement](skills/implement.md) writes a failing test before each testable change, checks other changes directly and runs the final suite | Proof in [full-send][tstack-full-send] | [test-driven-development][addy-test-driven-development] | [tdd][matt-tdd], type checks and tests | [Prove It Works][pstack-principle-prove-it-works], [tdd][pstack-tdd] for suitable cases |
| Review / Code review | [Review Code](skills/review-code.md) by default, [Council](skills/council.md) on request | [sol-loop][tstack-sol-loop] | [/review][cmd-review] runs [code-review-and-quality][addy-code-review-and-quality] | [code-review][matt-code-review] | [interrogate][pstack-interrogate] reproduces findings |
| Review / Other perspectives | [Council](skills/council.md), up to three model families | [council][tstack-council], on request | [/ship][cmd-ship] usually runs three specialists | [code-review][matt-code-review] checks standards and the spec in parallel when available | [interrogate][pstack-interrogate] runs an adversarial panel |
| Integrate / Open a PR | [File PR](skills/file-pr.md) leads with the problem and the proof | [file-pr][tstack-file-pr] | [Git workflow guidance][addy-git-workflow-and-versioning] | [pr][matt-pr] formats the body, [implement-spec][matt-implement-spec] can open a PR | [Opening a PR][play-opening-a-pr] |
| Integrate / Handle PR comments | [Babysit PR](skills/babysit-pr.md) fixes or dismisses findings, and [Leaving PR Comments](skills/leaving-pr-comments.md) marks agent replies with the model that wrote them | [leaving-pr-comments][tstack-leaving-pr-comments], [babysit-pr][tstack-babysit-pr] | — | — | [Babysit][play-babysit] |
| Integrate / Watch CI and fix failures | [Babysit PR](skills/babysit-pr.md) watches to a reported readiness state | [babysit-pr][tstack-babysit-pr] | — | — | [Babysit][play-babysit] in drive mode |
| Wrap up / Hand off | [Settle Thread](skills/settle-thread.md) checks loose ends | [full-stop][tstack-full-stop] leaves a merge-ready PR | [/ship][cmd-ship] gives a launch decision and rollback plan | [implement-spec][matt-implement-spec] leaves an integration branch or PR ready for review | [Autopilot-stack][play-autopilot-stack] leaves verified PRs with passing checks |
| Wrap up / Clean up | [Git Sweep](skills/git-sweep.md) deletes settled threads' landed branches, backup refs and checkpoint refs | [catch-up][tstack-catch-up] stops what a dropped task started | [Git workflow guidance][addy-git-workflow-and-versioning] advises deleting merged branches | [implement-spec][matt-implement-spec] removes its workers' worktrees | [Worktree cleanup][play-worktree-cleanup] removes merged, idle worktrees and keeps their branches |
| End to end / Hold for your merge | [Build and Hold](skills/build-and-hold.md) stops at Babysit PR's readiness gate and hands you the PR, or a local branch before a direct push | [full-stop][tstack-full-stop] | — | [implement-spec][matt-implement-spec] leaves an integration branch or PR ready for review | [Autopilot-stack][play-autopilot-stack] |
| End to end / Merge automatically | [Build and Land](skills/build-and-land.md) merges at Babysit PR's readiness gate, or pushes directly where the repository asks for it | [full-send][tstack-full-send] | — | — | [Autopilot-full][play-autopilot-full], [Shipping][play-shipping] |

## How the workflows fit together

- **Our workflow starts from agreed scope.** [Implement](skills/implement.md) accepts a confirmed conversation, spec or ticket. It chooses the order of changes and works test-first for testable behavior. After checking the combined result, it calls [Review Code](skills/review-code.md) and handles any corrections. It leaves pushing and PRs to separate instructions. [Build and Land](skills/build-and-land.md) supplies them: it runs [Carry Me](skills/carry-me.md) when the scope is open, then Implement, [File PR](skills/file-pr.md) and [Babysit PR](skills/babysit-pr.md), merges at Babysit PR's readiness gate and ends with [Settle Thread](skills/settle-thread.md). In a repository that asks for a direct push, it skips the PR skills and pushes to the default branch after running the checks locally. [Build and Hold](skills/build-and-hold.md) runs the same skills but stops at the gate, leaving the merge or the direct push to the user.
- **Theo automates delivery.** [full-stop][tstack-full-stop] and [full-send][tstack-full-send] both implement the change, gather direct evidence, open a PR and use [babysit-pr][tstack-babysit-pr] for checks and review. Full Stop leaves merging to the user. Full Send merges when ready. [sol-loop][tstack-sol-loop] and [council][tstack-council] offer separate reviews.
- **Addy makes each task independently testable.** [/build][cmd-build] combines [incremental implementation][addy-incremental-implementation] with test-driven development. The default stops after one task. The auto variant works through an approved plan, testing and committing each task. [CI/CD automation][addy-ci-cd-and-automation] covers building pipelines. The separate [/ship][cmd-ship] command assesses launch readiness.
- **Matt carries decisions from the interview into the build.** [grill-with-docs][matt-grill-with-docs] combines the interview with [domain-modeling][matt-domain-modeling]. Guide With Docs and Carry With Docs pair our interviews with [Domain Modeling](skills/domain-modeling.md), adapted from it. [implement][matt-implement] uses test-driven development where practical and reviews each piece of work. [implement-spec][matt-implement-spec] gives each unblocked ticket its own worker and worktree, then reviews the integrated branch.
- **Lauren separates the author from the verifier.** [poteto-mode][pstack-poteto-mode] selects playbooks. In [Feature][play-feature], the lead owns design and verification while a worker writes the code. [Autopilot-full][play-autopilot-full] assigns each PR an owner and uses independent workers to check it before merge. [Autopilot-stack][play-autopilot-stack] keeps that verification, allows dependent PRs to stack and leaves merging to the user.

## Review and independent verification

[Review Code](skills/review-code.md) uses one fresh reviewer and allows focused rechecks, three passes at most. If delegation fails, it discloses the fallback to self-review. An explicitly requested [Council](skills/council.md) review of the same implementation replaces that pass. Reviewing a design alone leaves the code review due.

Consider a form that loses a draft on reload. The implementer writes a failing test that reproduces the loss and passes after the fix. A reviewer checks whether the code could restore someone else’s draft after an account switch. An independent verifier enters text in the running app, reloads, switches accounts and records which draft appears at each step.

## Supporting skills

[Cross-Platform Scripting](skills/cross-platform-scripting.md) picks the language and strict checks for scripts that skills or repositories ship. A new skill that ships a helper script should use it.

[Diagnosing Bugs](skills/diagnosing-bugs.md) finds the cause of a hard bug or performance regression. It builds a fast check that fails on the bug before testing any hypothesis. It is Matt’s [diagnosing-bugs][matt-diagnosing-bugs] with its human-in-the-loop script rewritten in Python.

[Evaluate Skills](../.agents/skills/evaluate-skills/SKILL.md) is an internal skill for reviewing one skill's outcomes in local sessions and comparing its revisions in isolated trials.

[Unslop](skills/unslop.md) edits writing to remove the patterns that mark it as AI-written. It is Lauren’s [unslop][pstack-unslop] unchanged apart from its trigger.

[Writing for Agents](skills/writing-for-agents.md) guides writing skills, `AGENTS.md` files and other documents agents read. It is Matt’s [writing-for-agents][matt-writing-for-agents] with its reference file moved into `references/`.

## Keeping this roadmap current

Update the local column and priorities as skills ship. The external links pin the revisions examined. Refresh them when revisiting a comparison. The [upstream candidates list](../.agents/skills/explore-upstreams/references/upstream-candidates.md) tracks suites worth exploring. Only the individual intent docs determine which upstreams and influences the repository checks.

[tstack-full-stop]: https://github.com/t3dotgg/tstack/blob/b4260d887cf22bd26617cdf86847138577d46414/skills/full-stop/SKILL.md
[tstack-full-send]: https://github.com/t3dotgg/tstack/blob/b4260d887cf22bd26617cdf86847138577d46414/skills/full-send/SKILL.md
[tstack-sol-loop]: https://github.com/t3dotgg/tstack/blob/b4260d887cf22bd26617cdf86847138577d46414/skills/sol-loop/SKILL.md
[tstack-council]: https://github.com/t3dotgg/tstack/blob/b4260d887cf22bd26617cdf86847138577d46414/skills/council/SKILL.md
[tstack-file-pr]: https://github.com/t3dotgg/tstack/blob/b4260d887cf22bd26617cdf86847138577d46414/skills/file-pr/SKILL.md
[tstack-leaving-pr-comments]: https://github.com/t3dotgg/tstack/blob/b4260d887cf22bd26617cdf86847138577d46414/skills/leaving-pr-comments/SKILL.md
[tstack-babysit-pr]: https://github.com/t3dotgg/tstack/blob/b4260d887cf22bd26617cdf86847138577d46414/skills/babysit-pr/SKILL.md
[tstack-catch-up]: https://github.com/t3dotgg/tstack/blob/b4260d887cf22bd26617cdf86847138577d46414/skills/catch-up/SKILL.md

[addy-interview-me]: https://github.com/addyosmani/agent-skills/blob/57d90c8b288b6d87787e6451f24af6e095ef4488/skills/interview-me/SKILL.md
[addy-incremental-implementation]: https://github.com/addyosmani/agent-skills/blob/57d90c8b288b6d87787e6451f24af6e095ef4488/skills/incremental-implementation/SKILL.md
[addy-test-driven-development]: https://github.com/addyosmani/agent-skills/blob/57d90c8b288b6d87787e6451f24af6e095ef4488/skills/test-driven-development/SKILL.md
[addy-code-review-and-quality]: https://github.com/addyosmani/agent-skills/blob/57d90c8b288b6d87787e6451f24af6e095ef4488/skills/code-review-and-quality/SKILL.md
[addy-git-workflow-and-versioning]: https://github.com/addyosmani/agent-skills/blob/57d90c8b288b6d87787e6451f24af6e095ef4488/skills/git-workflow-and-versioning/SKILL.md
[addy-ci-cd-and-automation]: https://github.com/addyosmani/agent-skills/blob/57d90c8b288b6d87787e6451f24af6e095ef4488/skills/ci-cd-and-automation/SKILL.md
[addy-code-simplification]: https://github.com/addyosmani/agent-skills/blob/6d9652ef3c1d10676d2bd61284e66c86cd3c6b41/skills/code-simplification/SKILL.md
[cmd-spec]: https://github.com/addyosmani/agent-skills/blob/57d90c8b288b6d87787e6451f24af6e095ef4488/commands/spec.toml
[cmd-planning]: https://github.com/addyosmani/agent-skills/blob/57d90c8b288b6d87787e6451f24af6e095ef4488/commands/planning.toml
[cmd-build]: https://github.com/addyosmani/agent-skills/blob/57d90c8b288b6d87787e6451f24af6e095ef4488/commands/build.toml
[cmd-review]: https://github.com/addyosmani/agent-skills/blob/57d90c8b288b6d87787e6451f24af6e095ef4488/commands/review.toml
[cmd-ship]: https://github.com/addyosmani/agent-skills/blob/57d90c8b288b6d87787e6451f24af6e095ef4488/commands/ship.toml

[matt-grill-me]: https://github.com/mattpocock/skills/blob/4cf254eb8ad1036500595515332f8b3030c25cce/skills/productivity/grill-me/SKILL.md
[matt-grill-with-docs]: https://github.com/mattpocock/skills/blob/4cf254eb8ad1036500595515332f8b3030c25cce/skills/engineering/grill-with-docs/SKILL.md
[matt-domain-modeling]: https://github.com/mattpocock/skills/blob/4cf254eb8ad1036500595515332f8b3030c25cce/skills/engineering/domain-modeling/SKILL.md
[matt-to-spec]: https://github.com/mattpocock/skills/blob/4cf254eb8ad1036500595515332f8b3030c25cce/skills/engineering/to-spec/SKILL.md
[matt-to-tickets]: https://github.com/mattpocock/skills/blob/4cf254eb8ad1036500595515332f8b3030c25cce/skills/engineering/to-tickets/SKILL.md
[matt-implement]: https://github.com/mattpocock/skills/blob/4cf254eb8ad1036500595515332f8b3030c25cce/skills/engineering/implement/SKILL.md
[matt-implement-spec]: https://github.com/mattpocock/skills/blob/4cf254eb8ad1036500595515332f8b3030c25cce/skills/engineering/implement-spec/SKILL.md
[matt-tdd]: https://github.com/mattpocock/skills/blob/4cf254eb8ad1036500595515332f8b3030c25cce/skills/engineering/tdd/SKILL.md
[matt-code-review]: https://github.com/mattpocock/skills/blob/4cf254eb8ad1036500595515332f8b3030c25cce/skills/engineering/code-review/SKILL.md
[matt-pr]: https://github.com/mattpocock/skills/blob/4cf254eb8ad1036500595515332f8b3030c25cce/skills/engineering/pr/SKILL.md
[matt-diagnosing-bugs]: https://github.com/mattpocock/skills/blob/349eb107553f051004ac8fb48323ba4e0e804193/skills/engineering/diagnosing-bugs/SKILL.md
[matt-writing-for-agents]: https://github.com/mattpocock/skills/blob/349eb107553f051004ac8fb48323ba4e0e804193/skills/productivity/writing-for-agents/SKILL.md
[matt-wait-what]: https://github.com/mattpocock/skills/blob/61703f8f71d668e40369940cc95e0d758d02e67b/skills/productivity/wait-what/SKILL.md
[matt-teach]: https://github.com/mattpocock/skills/blob/61703f8f71d668e40369940cc95e0d758d02e67b/skills/productivity/teach/SKILL.md
[matt-codebase-design]: https://github.com/mattpocock/skills/blob/6634aff3416b6cd9cc6ac825ab68349096ff35eb/skills/engineering/codebase-design/SKILL.md
[matt-improve-codebase-architecture]: https://github.com/mattpocock/skills/blob/6634aff3416b6cd9cc6ac825ab68349096ff35eb/skills/engineering/improve-codebase-architecture/SKILL.md

[pstack-poteto-mode]: https://github.com/cursor/plugins/blob/c49a83a23da9d0c91acaa9be218beeee1708e908/pstack/skills/poteto-mode/SKILL.md
[pstack-sharpen]: https://github.com/cursor/plugins/blob/c49a83a23da9d0c91acaa9be218beeee1708e908/pstack/skills/sharpen/SKILL.md
[pstack-architect]: https://github.com/cursor/plugins/blob/c49a83a23da9d0c91acaa9be218beeee1708e908/pstack/skills/architect/SKILL.md
[pstack-arena]: https://github.com/cursor/plugins/blob/c49a83a23da9d0c91acaa9be218beeee1708e908/pstack/skills/arena/SKILL.md
[pstack-principle-prove-it-works]: https://github.com/cursor/plugins/blob/c49a83a23da9d0c91acaa9be218beeee1708e908/pstack/skills/principle-prove-it-works/SKILL.md
[pstack-tdd]: https://github.com/cursor/plugins/blob/c49a83a23da9d0c91acaa9be218beeee1708e908/pstack/skills/tdd/SKILL.md
[pstack-interrogate]: https://github.com/cursor/plugins/blob/c49a83a23da9d0c91acaa9be218beeee1708e908/pstack/skills/interrogate/SKILL.md
[pstack-swarm]: https://github.com/cursor/plugins/blob/c49a83a23da9d0c91acaa9be218beeee1708e908/pstack/skills/swarm/SKILL.md
[pstack-teach]: https://github.com/cursor/plugins/blob/21fd23b108e61ccfbc99f48a07a3168dbec8e052/pstack/skills/teach/SKILL.md
[pstack-how]: https://github.com/cursor/plugins/blob/21fd23b108e61ccfbc99f48a07a3168dbec8e052/pstack/skills/how/SKILL.md
[pstack-why]: https://github.com/cursor/plugins/blob/21fd23b108e61ccfbc99f48a07a3168dbec8e052/pstack/skills/why/SKILL.md
[pstack-ketchup]: https://github.com/cursor/plugins/blob/21fd23b108e61ccfbc99f48a07a3168dbec8e052/pstack/skills/ketchup/SKILL.md
[pstack-unslop]: https://github.com/cursor/plugins/blob/21fd23b108e61ccfbc99f48a07a3168dbec8e052/pstack/skills/unslop/SKILL.md
[pstack-correct]: https://github.com/cursor/plugins/blob/37a77f767cd0a409a746e00bff005f6a9166d218/pstack/skills/correct/SKILL.md
[play-prototype]: https://github.com/cursor/plugins/blob/c49a83a23da9d0c91acaa9be218beeee1708e908/pstack/skills/poteto-mode/playbooks/prototype.md
[play-multi-phase-plan]: https://github.com/cursor/plugins/blob/c49a83a23da9d0c91acaa9be218beeee1708e908/pstack/skills/poteto-mode/playbooks/multi-phase-plan.md
[play-feature]: https://github.com/cursor/plugins/blob/c49a83a23da9d0c91acaa9be218beeee1708e908/pstack/skills/poteto-mode/playbooks/feature.md
[play-refactoring]: https://github.com/cursor/plugins/blob/37a77f767cd0a409a746e00bff005f6a9166d218/pstack/skills/poteto-mode/playbooks/refactoring.md
[play-opening-a-pr]: https://github.com/cursor/plugins/blob/c49a83a23da9d0c91acaa9be218beeee1708e908/pstack/skills/poteto-mode/playbooks/opening-a-pr.md
[play-babysit]: https://github.com/cursor/plugins/blob/c49a83a23da9d0c91acaa9be218beeee1708e908/pstack/skills/poteto-mode/playbooks/babysit.md
[play-autopilot-stack]: https://github.com/cursor/plugins/blob/c49a83a23da9d0c91acaa9be218beeee1708e908/pstack/skills/poteto-mode/playbooks/autopilot-stack.md
[play-autopilot-full]: https://github.com/cursor/plugins/blob/c49a83a23da9d0c91acaa9be218beeee1708e908/pstack/skills/poteto-mode/playbooks/autopilot-full.md
[play-shipping]: https://github.com/cursor/plugins/blob/c49a83a23da9d0c91acaa9be218beeee1708e908/pstack/skills/poteto-mode/playbooks/shipping.md
[play-worktree-cleanup]: https://github.com/cursor/plugins/blob/c49a83a23da9d0c91acaa9be218beeee1708e908/pstack/skills/poteto-mode/playbooks/worktree-cleanup.md
