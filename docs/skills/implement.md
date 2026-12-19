# Implement

Turn an agreed design into a sequence of verified commits and review the combined result.

## Invocation

Follow the implicit user-invoked pattern in [skill mechanics](../../skills/writing-for-agents/references/SKILL-MECHANICS.md#invocation), with the description `Use when the user requests "implement the design".` The phrase keeps ordinary coding requests lightweight. Keep model invocation enabled so a delivery skill can call `implement` by name.

## Responsibilities

A confirmed [Guide Me](guide-me.md) or [Carry Me](carry-me.md) conversation is sufficient input. A spec or ticket works too. The user chooses the scope. Implement chooses the order and finishes that scope without requiring another planning artifact or approval after each increment.

- Require [TDD](tdd.md) for testable behavior and take over the final suite run. A missing skill is a setup problem. TDD itself decides how to handle a test that proves impractical.
- Commit on the current branch by default. A user may already have selected a worktree or may intend to work on `main`. A commit groups changes that can be understood and reverted together, even when they took multiple TDD cycles. Preserve the user’s existing work and leave delivery to separate instructions.
- Check each commit before making it. For the final review, give [Review Code](review-code.md) the original starting state so the reviewer can see the entire task even after the last commit. Keep fixes with the implementer and request rechecks within Review Code's three-pass limit. Disclose a fallback to self-review.
- An explicitly requested [Council](council.md) review of the same implementation replaces the routine review. Reviewing only a design leaves the resulting code unchecked. Independent behavioral verification remains a [separate roadmap capability](../skill-roadmap.md#what-to-build-next).

## Influences

- [implement](https://github.com/mattpocock/skills/blob/4cf254eb8ad1036500595515332f8b3030c25cce/skills/engineering/implement/SKILL.md) informs fetching tickets and specs, calling TDD, running focused checks during implementation and the full suite at the end, and committing review fixes separately.
- [implement-spec](https://github.com/mattpocock/skills/blob/4cf254eb8ad1036500595515332f8b3030c25cce/skills/engineering/implement-spec/SKILL.md) informs selecting work whose prerequisites are complete and reviewing the combined result.
- [incremental-implementation](https://github.com/addyosmani/agent-skills/blob/57d90c8b288b6d87787e6451f24af6e095ef4488/skills/incremental-implementation/SKILL.md) informs small end-to-end changes, tackling uncertainty early, staying in scope and committing verified increments.
- [full-send](https://github.com/t3dotgg/tstack/blob/b4260d887cf22bd26617cdf86847138577d46414/skills/full-send/SKILL.md) informs direct evidence for the change, exercising runtime behavior and renewing evidence after corrections.
- [principle-sequence-verifiable-units](https://github.com/cursor/plugins/blob/c49a83a23da9d0c91acaa9be218beeee1708e908/pstack/skills/principle-sequence-verifiable-units/SKILL.md) informs baselines and per-batch checks for migrations and repeated edits.
