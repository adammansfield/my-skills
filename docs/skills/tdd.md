# TDD

Build a feature or fix a bug one behavior at a time, showing how each test fails before the change and passes afterward.

## Invocation

Follow the implicit user- and model-invoked pattern in [skill mechanics](../../skills/writing-for-agents/references/SKILL-MECHANICS.md#invocation), with the description `Use when the user requests "TDD" or wants to build a feature or fix a bug test-first with red-green-refactor.` Keep model invocation enabled and the name `tdd`. A caller such as [Implement](implement.md) can request `tdd` by name, supply the behavior and testing interface, and take responsibility for the final suite run. Keep the skill callable for a single change or a sequence of behaviors. The display name is "TDD" and the short description is "Build and fix one behavior at a time with test-first feedback".

A request for integration tests alone may concern existing code and need no implementation cycle, so the description names building or fixing test-first rather than testing in general.

## Scope

Open with the test-first cycle and leave planning, commits, review and independent verification to the caller. Run the full suite once at the end unless the caller explicitly owns that run. Report the focused command, the observed failure, the passing rerun, the broader checks and any gaps, including an alternative check or a skipped run. The caller can then coordinate one suite run across several changes and tell observed results from outstanding work.

## Tests and seams

Read `GLOSSARY.md` when it exists, so test names and interface vocabulary match the project's domain language, and respect ADRs in the area being changed.

Tests verify behavior through public interfaces and read like a specification, as in a checkout retry that should charge the customer only once. Check each test against two edits: a plausible regression should make it fail, and a behavior-preserving refactor should leave it passing. Rework a test that misses either goal. These questions expose both weak assertions and unnecessary coupling.

A seam is the public interface where behavior is observed. Honor seams agreed with the user or specified by the caller, since a spec can supply a tested interface. Otherwise use the design, real callers and nearby tests to pick the smallest public interface that exercises the behavior. If setup is awkward, sketch a real call and reconsider the interface. Avoid exposing private state or adding abstractions just for tests. Ask only when unknown user priorities could materially affect a consequential choice.

Keep four anti-patterns, each with its fix: implementation coupling, tautological assertions, mock drift and horizontal slicing. Work through one seam, one failing test and one minimal implementation at a time, so each result informs the next test.

The skill ships no example files. Textbook advice on good tests and on mocking only at boundaries is what agents already follow. The anti-patterns keep the cases they still get wrong.

## The loop

Run the focused test before implementation, and for a bug reproduce the reported symptom. The first run shows the test can detect this failure. Investigate an unexpected pass or an unrelated failure before editing production code, and report behavior that already works. Make the smallest change that passes, rerun the same test and keep its expectations intact. Make optional small cleanups only while green, rerunning after each, so their effects stay observable without a separate review.

## When a test is impractical

Run the closest reproducible check before and after the change, explain why an automated test was impractical and disclose what remains unverified. If an explicit requirement for strict TDD or a permanent regression test cannot be met, stop, explain the blocker and get the user's agreement before substituting another check. A reproducible check helps the user assess the change but cannot silently satisfy a stronger requirement.

## Influences

- [tdd](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/engineering/tdd/SKILL.md) supplies the structure: the glossary and ADR guidance, tests through public interfaces that read like a specification, seams, the anti-patterns and one vertical slice per cycle. Matt's `implement` and `implement-spec` also call `tdd` by that name.
- [codebase-design](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/engineering/codebase-design/SKILL.md) informs how to choose a small interface from the caller’s perspective and recognize awkward tests as a design signal.
- [test-driven-development](https://github.com/addyosmani/agent-skills/blob/57d90c8b288b6d87787e6451f24af6e095ef4488/skills/test-driven-development/SKILL.md) informs focused and full runs, and small refactors with passing tests.
- [tdd](https://github.com/cursor/plugins/blob/0a7e681e52d45436846fd182ca728e7d5b5f7435/pstack/skills/tdd/SKILL.md) informs regression checks, diagnosing the initial failure, practical alternatives and reporting before-and-after evidence.
- [principle-test-behavior-not-implementation](https://github.com/cursor/plugins/blob/0a7e681e52d45436846fd182ca728e7d5b5f7435/pstack/skills/principle-test-behavior-not-implementation/SKILL.md) supplies the two questions about how a test responds to a regression and a refactor.
