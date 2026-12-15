# Skill roadmap

**Build incremental implementation next.** [Guide Me](skills/guide-me.md) and [Carry Me](skills/carry-me.md) help us agree on what to build. [TDD](skills/tdd.md) drives one behavior at a time. Implement will decide which change to make next, call TDD where practical and check the whole change. [Council](skills/council.md) can review the design or the resulting code.

## What to build next

Try each capability on a single change before automating delivery or running several changes in parallel. Skill names and invocation rules are still open.

| Priority | Capability | What it should deliver and why it comes here | Sources to study |
| --- | --- | --- | --- |
| 1 | Incremental implementation | Break an agreed design into small changes, choose their order and check each before moving on. Call [TDD](skills/tdd.md) for testable behavior and take responsibility for the final suite run. For other changes, choose a direct check and report what it demonstrates. | Addy’s [incremental implementation][addy-incremental-implementation] and Matt’s [implement][matt-implement] |
| 2 | Independent verification | Have someone other than the author exercise the changed behavior. Record what they ran, what they observed and what remains unproven. This gives reviewers evidence they can reproduce. | Lauren’s [proof principle][pstack-principle-prove-it-works] and [independent verification before merge][play-autopilot-full] |
| 3 | PR creation and communication | Open a PR that explains the problem, shows the evidence and identifies the risks. Make clear who wrote replies on the user’s behalf. | Theo’s [file-pr][tstack-file-pr] and [leaving-pr-comments][tstack-leaving-pr-comments], Matt’s [PR format][matt-pr] |
| 4 | CI monitoring and review resolution | Follow an open PR through checks and review. Investigate failures, resolve findings and recheck fixes so the evidence still covers the latest change. | Theo’s [babysit-pr][tstack-babysit-pr] and Lauren’s [Babysit][play-babysit] |
| 5 | Autonomous delivery with human merge | Combine the earlier steps. Leave the PR open with automatic merging off and report whether it is ready, waiting for approval or blocked. Try the readiness checks while the user still makes the merge decision. | Theo’s [full-stop][tstack-full-stop] and Lauren’s [Autopilot-stack][play-autopilot-stack] |
| 6 | Fully autonomous delivery | With explicit permission to merge, recheck the final revision and confirm what landed. Reuse the readiness checks from the human merge workflow so the two paths agree about when a change is safe to merge. | Theo’s [full-send][tstack-full-send] and Lauren’s [Autopilot-full][play-autopilot-full] |
| 7 | Parallel implementation | Assign independent work to separate workers, integrate their changes and verify the combined result. Parallel work saves time but multiplies coordination costs and the risk of missing an interaction. | Matt’s [implement-spec][matt-implement-spec] and Lauren’s [Feature][play-feature] and [swarm][pstack-swarm] |

## Workflow comparison

Compared on 2026-12-13. A dash means the collection has no dedicated equivalent. A repeated entry can cover several stages in one run.

| Stage | This collection | Theo Browne · tstack | Addy Osmani · Agent Skills | Matt Pocock · Skills | Lauren Tan · pstack |
| --- | --- | --- | --- | --- | --- |
| Clarify the goal | [Guide Me](skills/guide-me.md), [Carry Me](skills/carry-me.md) | Lead agent, optionally [council][tstack-council] | [interview-me][addy-interview-me] | [grill-me][matt-grill-me], [grill-with-docs][matt-grill-with-docs] | [sharpen][pstack-sharpen], [Prototype][play-prototype] |
| Design and plan | [Guide With Docs](skills/guide-with-docs.md), [Carry With Docs](skills/carry-with-docs.md) | Lead agent | [/spec][cmd-spec], [/planning][cmd-planning] | [to-spec][matt-to-spec], [to-tickets][matt-to-tickets] | [architect][pstack-architect], [Multi-phase plan][play-multi-phase-plan] |
| Implement | Lead agent chooses the order and uses [TDD](skills/tdd.md) for testable behaviors | Lead agent in [full-send][tstack-full-send] | [/build or /build auto][cmd-build] | [implement][matt-implement], [implement-spec][matt-implement-spec] | [Feature][play-feature] delegates coding, [arena][pstack-arena] compares alternatives |
| Test and verify | [TDD](skills/tdd.md) reports failing and passing runs. The lead agent handles other checks. | Proof in [full-send][tstack-full-send] | [test-driven-development][addy-test-driven-development] | [tdd][matt-tdd], type checks and tests | [Prove It Works][pstack-principle-prove-it-works], [tdd][pstack-tdd] for suitable cases |
| Review code | [Council](skills/council.md) | [sol-loop][tstack-sol-loop] | [/review][cmd-review] runs [code-review-and-quality][addy-code-review-and-quality] | [code-review][matt-code-review] | [interrogate][pstack-interrogate] reproduces findings |
| Get other perspectives | Council, up to three model families | [council][tstack-council], on request | [/ship][cmd-ship] usually runs three specialists | [code-review][matt-code-review] checks standards and the spec in parallel when available | [interrogate][pstack-interrogate] runs an adversarial panel |
| Open a PR | — | [file-pr][tstack-file-pr] | [Git workflow guidance][addy-git-workflow-and-versioning] | [pr][matt-pr] formats the body, [implement-spec][matt-implement-spec] can open a PR | [Opening a PR][play-opening-a-pr] |
| Handle PR comments | — | [leaving-pr-comments][tstack-leaving-pr-comments], [babysit-pr][tstack-babysit-pr] | — | — | [Babysit][play-babysit] |
| Watch CI and fix failures | — | [babysit-pr][tstack-babysit-pr] | — | — | [Babysit][play-babysit] in drive mode |
| Hand off | [Settle Thread](skills/settle-thread.md) checks loose ends | [full-stop][tstack-full-stop] leaves a merge-ready PR | [/ship][cmd-ship] gives a launch decision and rollback plan | [implement-spec][matt-implement-spec] leaves an integration branch or PR ready for review | [Autopilot-stack][play-autopilot-stack] leaves verified PRs with passing checks |
| Merge automatically | — | [full-send][tstack-full-send] | — | — | [Autopilot-full][play-autopilot-full], [Shipping][play-shipping] |

## How the workflows fit together

- **Our TDD works on its own or inside another workflow.** It honors agreed testing interfaces and can infer them from callers and nearby tests. A caller can take over the final suite run. See [TDD’s upstream and influences](skills/tdd.md#influences) for the design choices. When designing independent verification, consider [full-send’s distinction][tstack-full-send] between evidence for one change and a regression test worth keeping.
- **Theo delegates review and automates delivery.** [full-stop][tstack-full-stop] inherits [full-send][tstack-full-send] through the readiness check. The lead agent implements and proves the change, then uses [sol-loop][tstack-sol-loop], [file-pr][tstack-file-pr] and [babysit-pr][tstack-babysit-pr] in order. Both PR skills use [leaving-pr-comments][tstack-leaving-pr-comments] when posting comments. [Council][tstack-council] is independent. A request for both council and full stop can therefore run two review loops, even when Sol sits on the council.
- **Addy makes each task independently testable.** [/build][cmd-build] combines incremental implementation with test-driven development. The default stops after one task. The auto variant works through an approved plan, testing and committing each task. [CI/CD automation][addy-ci-cd-and-automation] covers building pipelines. The separate [/ship][cmd-ship] command assesses launch readiness.
- **Matt carries decisions from the interview into the build.** [grill-with-docs][matt-grill-with-docs] combines the interview with [domain-modeling][matt-domain-modeling]. Guide With Docs and Carry With Docs use that same dependency. [implement][matt-implement] uses test-driven development where practical and reviews each piece of work. [implement-spec][matt-implement-spec] gives each unblocked ticket its own worker and worktree, then reviews the integrated branch.
- **Lauren separates the author from the verifier.** [poteto-mode][pstack-poteto-mode] selects playbooks. In [Feature][play-feature], the lead owns design and verification while a worker writes the code. [Autopilot-full][play-autopilot-full] assigns each PR an owner and uses independent workers to check it before merge. [Autopilot-stack][play-autopilot-stack] keeps that verification, allows dependent PRs to stack and leaves merging to the user.

## Where Council fits

Consider a fix for a form that loses a draft on reload. With [TDD](skills/tdd.md), the implementer sees a regression test fail when the draft disappears and pass after the fix. An independent verifier enters text in the running app, reloads and records what survives. Council can use that evidence to review whether the fix also handles switching accounts without exposing another user’s draft.

Our [Council already borrows from sol-loop](skills/council.md#influences) for review scope, severity, round limits and follow-up reviews. Start with Council for multi-model review. A council that reviewed only the design leaves the implementation unreviewed. When designing delivery, decide whether a separate single-reviewer loop would catch enough additional defects to justify its cost.

## Supporting skills

[Scripting](skills/scripting.md) picks the language and strict checks for scripts that skills or repositories ship. A new skill that ships a helper script should use it.

## Keeping this roadmap current

Update the local column and priorities as skills ship. The external links pin the revisions examined. Refresh them when revisiting a comparison. The [upstream candidates list](../.agents/skills/explore-upstreams/references/upstream-candidates.md) tracks suites worth exploring. Only the individual intent docs determine which upstreams and influences the repository checks.

[tstack-full-stop]: https://github.com/t3dotgg/tstack/blob/1b7c50ecfdd85154180fa0282a75a7f635ea451e/skills/full-stop/SKILL.md
[tstack-full-send]: https://github.com/t3dotgg/tstack/blob/1b7c50ecfdd85154180fa0282a75a7f635ea451e/skills/full-send/SKILL.md
[tstack-sol-loop]: https://github.com/t3dotgg/tstack/blob/1b7c50ecfdd85154180fa0282a75a7f635ea451e/skills/sol-loop/SKILL.md
[tstack-council]: https://github.com/t3dotgg/tstack/blob/1b7c50ecfdd85154180fa0282a75a7f635ea451e/skills/council/SKILL.md
[tstack-file-pr]: https://github.com/t3dotgg/tstack/blob/1b7c50ecfdd85154180fa0282a75a7f635ea451e/skills/file-pr/SKILL.md
[tstack-leaving-pr-comments]: https://github.com/t3dotgg/tstack/blob/1b7c50ecfdd85154180fa0282a75a7f635ea451e/skills/leaving-pr-comments/SKILL.md
[tstack-babysit-pr]: https://github.com/t3dotgg/tstack/blob/1b7c50ecfdd85154180fa0282a75a7f635ea451e/skills/babysit-pr/SKILL.md

[addy-interview-me]: https://github.com/addyosmani/agent-skills/blob/57d90c8b288b6d87787e6451f24af6e095ef4488/skills/interview-me/SKILL.md
[addy-incremental-implementation]: https://github.com/addyosmani/agent-skills/blob/57d90c8b288b6d87787e6451f24af6e095ef4488/skills/incremental-implementation/SKILL.md
[addy-test-driven-development]: https://github.com/addyosmani/agent-skills/blob/57d90c8b288b6d87787e6451f24af6e095ef4488/skills/test-driven-development/SKILL.md
[addy-code-review-and-quality]: https://github.com/addyosmani/agent-skills/blob/57d90c8b288b6d87787e6451f24af6e095ef4488/skills/code-review-and-quality/SKILL.md
[addy-git-workflow-and-versioning]: https://github.com/addyosmani/agent-skills/blob/57d90c8b288b6d87787e6451f24af6e095ef4488/skills/git-workflow-and-versioning/SKILL.md
[addy-ci-cd-and-automation]: https://github.com/addyosmani/agent-skills/blob/57d90c8b288b6d87787e6451f24af6e095ef4488/skills/ci-cd-and-automation/SKILL.md
[cmd-spec]: https://github.com/addyosmani/agent-skills/blob/57d90c8b288b6d87787e6451f24af6e095ef4488/commands/spec.toml
[cmd-planning]: https://github.com/addyosmani/agent-skills/blob/57d90c8b288b6d87787e6451f24af6e095ef4488/commands/planning.toml
[cmd-build]: https://github.com/addyosmani/agent-skills/blob/57d90c8b288b6d87787e6451f24af6e095ef4488/commands/build.toml
[cmd-review]: https://github.com/addyosmani/agent-skills/blob/57d90c8b288b6d87787e6451f24af6e095ef4488/commands/review.toml
[cmd-ship]: https://github.com/addyosmani/agent-skills/blob/57d90c8b288b6d87787e6451f24af6e095ef4488/commands/ship.toml

[matt-grill-me]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/productivity/grill-me/SKILL.md
[matt-grill-with-docs]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/engineering/grill-with-docs/SKILL.md
[matt-domain-modeling]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/engineering/domain-modeling/SKILL.md
[matt-to-spec]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/engineering/to-spec/SKILL.md
[matt-to-tickets]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/engineering/to-tickets/SKILL.md
[matt-implement]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/engineering/implement/SKILL.md
[matt-implement-spec]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/engineering/implement-spec/SKILL.md
[matt-tdd]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/engineering/tdd/SKILL.md
[matt-code-review]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/engineering/code-review/SKILL.md
[matt-pr]: https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/engineering/pr/SKILL.md

[pstack-poteto-mode]: https://github.com/cursor/plugins/blob/0a7e681e52d45436846fd182ca728e7d5b5f7435/pstack/skills/poteto-mode/SKILL.md
[pstack-sharpen]: https://github.com/cursor/plugins/blob/0a7e681e52d45436846fd182ca728e7d5b5f7435/pstack/skills/sharpen/SKILL.md
[pstack-architect]: https://github.com/cursor/plugins/blob/0a7e681e52d45436846fd182ca728e7d5b5f7435/pstack/skills/architect/SKILL.md
[pstack-arena]: https://github.com/cursor/plugins/blob/0a7e681e52d45436846fd182ca728e7d5b5f7435/pstack/skills/arena/SKILL.md
[pstack-principle-prove-it-works]: https://github.com/cursor/plugins/blob/0a7e681e52d45436846fd182ca728e7d5b5f7435/pstack/skills/principle-prove-it-works/SKILL.md
[pstack-tdd]: https://github.com/cursor/plugins/blob/0a7e681e52d45436846fd182ca728e7d5b5f7435/pstack/skills/tdd/SKILL.md
[pstack-interrogate]: https://github.com/cursor/plugins/blob/0a7e681e52d45436846fd182ca728e7d5b5f7435/pstack/skills/interrogate/SKILL.md
[pstack-swarm]: https://github.com/cursor/plugins/blob/0a7e681e52d45436846fd182ca728e7d5b5f7435/pstack/skills/swarm/SKILL.md
[play-prototype]: https://github.com/cursor/plugins/blob/0a7e681e52d45436846fd182ca728e7d5b5f7435/pstack/skills/poteto-mode/playbooks/prototype.md
[play-multi-phase-plan]: https://github.com/cursor/plugins/blob/0a7e681e52d45436846fd182ca728e7d5b5f7435/pstack/skills/poteto-mode/playbooks/multi-phase-plan.md
[play-feature]: https://github.com/cursor/plugins/blob/0a7e681e52d45436846fd182ca728e7d5b5f7435/pstack/skills/poteto-mode/playbooks/feature.md
[play-opening-a-pr]: https://github.com/cursor/plugins/blob/0a7e681e52d45436846fd182ca728e7d5b5f7435/pstack/skills/poteto-mode/playbooks/opening-a-pr.md
[play-babysit]: https://github.com/cursor/plugins/blob/0a7e681e52d45436846fd182ca728e7d5b5f7435/pstack/skills/poteto-mode/playbooks/babysit.md
[play-autopilot-stack]: https://github.com/cursor/plugins/blob/0a7e681e52d45436846fd182ca728e7d5b5f7435/pstack/skills/poteto-mode/playbooks/autopilot-stack.md
[play-autopilot-full]: https://github.com/cursor/plugins/blob/0a7e681e52d45436846fd182ca728e7d5b5f7435/pstack/skills/poteto-mode/playbooks/autopilot-full.md
[play-shipping]: https://github.com/cursor/plugins/blob/0a7e681e52d45436846fd182ca728e7d5b5f7435/pstack/skills/poteto-mode/playbooks/shipping.md
