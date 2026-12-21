# Upstream candidates

These four suites complement one another through their different emphases on engineering process, correctness, design and autonomous delivery.

The [skill roadmap](../../../../docs/skill-roadmap.md) compares their workflows with ours and proposes which capabilities to build next.

| Skill suite | Author | Primary focus |
| --- | --- | --- |
| [Agent Skills](https://github.com/addyosmani/agent-skills) | Addy Osmani | Engineering discipline, development lifecycle and quality gates |
| [pstack](https://github.com/cursor/plugins/tree/main/pstack) | Lauren Tan | Rigorous implementation and independent verification |
| [Matt Pocock Skills](https://github.com/mattpocock/skills) | Matt Pocock | Requirements discovery, TDD and software architecture |
| [tstack](https://github.com/t3dotgg/tstack) | Theo Browne | Autonomous delivery, multi-model consensus, PR review and CI automation |

## Distinguishing philosophies

- **Addy Osmani** — Follow established software engineering best practices.
- **Lauren Tan** — Independently verify that the implementation is correct.
- **Matt Pocock** — Ask better questions, establish requirements and build maintainable software.
- **Theo Browne** — Maximize agent autonomy and use multiple models to review, validate and ship changes.

## How we use these suites

- **Matt Pocock Skills** is the upstream for [Guide Me](../../../../docs/skills/guide-me.md#sources) (`grilling`), [Guide With Docs](../../../../docs/skills/guide-with-docs.md#sources) (`grill-with-docs`), [Domain Modeling](../../../../docs/skills/domain-modeling.md#sources) (`domain-modeling`), [Diagnosing Bugs](../../../../docs/skills/diagnosing-bugs.md#sources) (`diagnosing-bugs`) and [Writing for Agents](../../../../docs/skills/writing-for-agents.md#sources) (`writing-for-agents`).
- **Agent Skills**' `interview-me` is an [influence](../../../../docs/skills/guide-me.md#influences) on Guide Me, which states the goal it designs for and names what is out of scope.
- **Agent Skills**' `documentation-and-adrs` is an [influence](../../../../docs/skills/domain-modeling.md#influences) on Domain Modeling, which matches a project's existing decision-record convention.
- **tstack** is the upstream for [Council](../../../../docs/skills/council.md#sources) (`council`).
- The `council` skill in **tstack** is an [influence](../../../../docs/skills/carry-me.md#influences) on Carry Me, which seeks a second opinion from a different model family.
- **tstack**'s `sol-loop`, **Matt Pocock Skills**' `code-review` and **Agent Skills**' `code-review-and-quality` are [influences](../../../../docs/skills/council.md#influences) on Council.
- [Review Code](../../../../docs/skills/review-code.md#influences) draws on those same three skills and **pstack**’s `interrogate`.
- **pstack**’s `teach` is the upstream for [Tutor Me](../../../../docs/skills/tutor-me.md#sources), which merges in **pstack**’s `how` and `why` and draws on its `unslop`, **Matt Pocock Skills**’ `wait-what` and **Agent Skills**’ `documentation-and-adrs` as [influences](../../../../docs/skills/tutor-me.md#influences).
- **pstack**’s `unslop` is the upstream for [Unslop](../../../../docs/skills/unslop.md#sources) (`unslop`).
- [Implement](../../../../docs/skills/implement.md#influences) draws on **Matt Pocock Skills**’ `implement`, `tdd`, `implement-spec` and `codebase-design`, **Agent Skills**’ `incremental-implementation` and `test-driven-development`, **tstack**’s `full-send` and **pstack**’s `tdd`, `principle-sequence-verifiable-units` and `principle-test-behavior-not-implementation`.
- [Improve Architecture](../../../../docs/skills/improve-architecture.md#influences) draws on **Matt Pocock Skills**’ `improve-codebase-architecture` and `codebase-design`, **pstack**’s `correct` and **Agent Skills**’ `code-review-and-quality` and `code-simplification`.

This list is maintained by hand. Adding a suite here has no effect on synchronization. Each adapted skill's intent doc identifies its upstream, and each influenced skill's its influences.
