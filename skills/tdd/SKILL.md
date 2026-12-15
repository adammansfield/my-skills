---
name: tdd
description: Use when the user requests "TDD" or wants to build a feature or fix a bug test-first with red-green-refactor.
---

# Test-Driven Development

Work one behavior at a time. Watch a test fail, make it pass, then refactor if useful. Leave task planning, commits, review and independent verification to the caller.

When exploring the codebase, read `GLOSSARY.md` (if it exists) so test names and interface vocabulary match the project's domain language, and respect ADRs in the area you're touching.

Find the project's commands for running one test and the full suite in its docs, scripts or CI. Follow nearby tests for placement, naming and setup.

## What a good test is

Tests verify behavior through public interfaces. A good test reads like a specification. “Retrying checkout charges the customer only once” describes an observable outcome even if the implementation changes completely.

Check each test against two possible edits. Would it fail if the behavior broke, for example if the customer were charged twice? Would it still pass if you reorganized the internals and preserved the behavior? Revise the test until both answers are yes.

See [tests.md](references/tests.md) for examples and [mocking.md](references/mocking.md) for mocking guidelines.

## Seams: where tests go

A **seam** is the public interface where you observe behavior without reaching inside. Honor any seams agreed with the user or specified by the caller. Otherwise, use the design, real callers and nearby tests to choose the smallest public interface that exercises the behavior.

If setup is awkward, sketch the call a real consumer would make and reconsider the interface. Avoid exposing private state or adding an abstraction solely for tests. Ask only when missing information about the user's goals or priorities could materially change a consequential choice.

## Anti-patterns

- **Implementation coupling.** A test that mocks internal collaborators, tests private methods or verifies through a side channel can break when you refactor. For example, read a saved record back through the public interface.
- **Tautological assertions.** If the assertion recomputes the expected value the way the code does (`expect(add(a, b)).toBe(a + b)`), both can share the same mistake. Take expected values from an independent source of truth such as a known-good literal, a worked example or the spec.
- **Mock drift.** A boundary mock returns, raises or writes something the real dependency never would. Base the mock's behavior on a recorded response, the dependency's docs or types, or a contract test.
- **Horizontal slicing.** Writing all tests first commits you to a test structure before you understand the implementation. Work in **vertical slices**. Let what you learned in each cycle guide the next test.

## Rules of the loop

**One slice at a time.** One seam, one test, one minimal implementation per cycle.

1. **Red.** Write and run a focused test for the next behavior. For a bug, reproduce the reported symptom. Confirm the test fails for the expected reason. If it passes immediately or fails for another reason, investigate the setup and the behavior before editing production code. If the behavior already works, report what you observed.
2. **Green.** Write only enough code to pass the test. Rerun the same test and confirm it passes. Never weaken the expectation to fit the implementation.
3. **Refactor if useful.** With the test passing, make small cleanups that preserve behavior. Rerun the test after each change. Restore green before starting the next cycle.

## When a reliable test is impractical

If you cannot meet an explicit requirement for strict TDD or a permanent regression test, stop and explain the blocker. Get the user's agreement before substituting another check.

Otherwise, use the closest reproducible check you can run before and after the change, such as replaying the same CLI input. Explain why an automated test was impractical, what the check established and what remains unverified. Identify any work completed without a failing test.

## Finish

Run the full suite once at the end unless the caller explicitly takes responsibility for that run. Report the focused command, the failure you observed, the result after the change and the broader checks. Identify any checks skipped or left to the caller and why.
