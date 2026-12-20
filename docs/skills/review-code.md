# Review Code

One fresh reviewer checks a code change against its requirements and project standards, with focused follow-ups after corrections, three passes at most.

## Invocation

Follow the implicit user- and model-invoked pattern in [skill mechanics](../../skills/writing-for-agents/references/SKILL-MECHANICS.md#invocation), with the description `Use when the user requests "review code" or wants an independent review of code changes.`

Use `review-code` for standalone reviews and for calls from [Implement](implement.md). The verb-first name matches the [workflow stage](../skill-roadmap.md#workflow-comparison) and lets Matt Pocock’s `code-review` remain available to its callers.

## Review scope and ownership

[Implement](implement.md) supplies its starting commit and the changes already present in the worktree. A merge base with the default branch alone could miss every new commit on `main` or include earlier work on a feature branch. The reviewer needs the actual worktree or an equivalent view of pending and untracked files.

Use one reviewer from the same provider by default to keep routine review affordable. A user can choose another reviewer. When delegation fails, disclose that the author performed the review and why. A self-review can catch errors but shares the author’s assumptions.

[Council](council.md) supplies the must, should and could severity meanings. Review Code omits scoring and cross-family comparison. The caller owns edits and requests rechecks, so a standalone review leaves the checkout intact.

A follow-up checks only corrections and open findings. Another follows only when the last one found must or should problems, because fixes to those are the ones most likely to break something and would otherwise land unreviewed. Three passes in all, counting the first, bound the cost of a change that keeps producing findings; past that, the caller discloses what went unrechecked. An explicitly requested Council review of the same completed change can take the place of this review.

## Quality areas

The reviewer weighs correctness, readability, architecture, security and performance, a middle ground between a one-line reminder and Addy Osmani’s full per-area checklists. Each area lists only the checks reviewers tend to miss, not its guiding question, which mostly restates the area’s name. A brief focused on the spec would otherwise crowd these areas out.

Structural findings name the smallest restructuring that addresses the cause. They stay **could** unless they meet the failure criteria for must or should, since raising them would change what [Implement](implement.md) must fix and break consistency with Council. Priority over cosmetic suggestions keeps them from being dismissed.

## Influences

- [sol-loop](https://github.com/t3dotgg/tstack/blob/b4260d887cf22bd26617cdf86847138577d46414/skills/sol-loop/SKILL.md) informs the single reviewer, concrete evidence for findings and limiting follow-up to corrections and open issues.
- [code-review](https://github.com/mattpocock/skills/blob/6634aff3416b6cd9cc6ac825ab68349096ff35eb/skills/engineering/code-review/SKILL.md) informs the fixed comparison point and separate checks of requirements and repository standards.
- [code-review-and-quality](https://github.com/addyosmani/agent-skills/blob/6d9652ef3c1d10676d2bd61284e66c86cd3c6b41/skills/code-review-and-quality/SKILL.md) informs reading tests first, the five quality areas with the checks agents tend to miss in each, naming structural fixes and checking findings against callers and guards.
- [interrogate](https://github.com/cursor/plugins/blob/37a77f767cd0a409a746e00bff005f6a9166d218/pstack/skills/interrogate/SKILL.md) informs reproducing failures where practical, comparing observed and expected outcomes and combining findings that share a cause.
