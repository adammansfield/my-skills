---
name: implement
description: Use when the user requests "implement the design".
---

# Implement

Complete the agreed scope in small, checked changes. Work on the current branch, including `main` or the branch in the current worktree. Commit at logical boundaries unless the user or project instructions say otherwise. Leave pushing, opening PRs and merging to separate instructions.

## Establish the starting point

For a ticket reference, retrieve the ticket and its linked spec and state the title. Keep the requested scope even when the spec covers more work. Decide small reversible details yourself. Ask only about consequential gaps or conflicts that the evidence cannot resolve.

Record the starting commit before editing. Inspect staged, unstaged and untracked work and retain enough of its original state to distinguish it from your edits, including in shared files. Keep unrelated work intact.

## Work through the design

Prefer a complete path through the affected layers. Among ready changes, tackle uncertainty early. For a migration or repetitive edit, establish a baseline and check one coherent batch before starting the next.

- For testable behavior, follow [Test-first changes](#test-first-changes) before choosing the testing interface or editing production code.
- For other changes, choose a direct check that can reveal a mistake, such as rendering the edited output or running the affected command. Report what the check cannot establish.
- If evidence invalidates a design decision, revisit the affected choices before continuing.

Before each commit, inspect the exact changes it will contain, remove leftovers and keep unrelated edits out. A logical commit can contain several test-first cycles. Commit a coherent, verified change with its tests and related docs. Preserve unrelated staged changes even when committing. If you cannot isolate your edits safely, leave them uncommitted and explain why.

Continue through the requested scope without waiting for approval between increments.

## Check and review the whole change

Compare the combined result with each agreed outcome. Run the full suite once at completion and any remaining project checks. Exercise runtime changes directly where practical. Report any checks you could not run.

Call `review-code` for the completed implementation, even if all changes are committed. If the user explicitly requests `council` for this same completed change, substitute that review. A design-only review leaves the implementation review due.

For either review, specify the starting commit as the base, including on `main`. Pass the worktree, prior edits to exclude, task commits and pending files, agreed requirements, relevant standards and check results.

If no independent reviewer returns a usable review, follow the self-review procedure in `review-code` once and disclose the fallback. If you need `review-code` and it is missing, show `npx skills add adammansfield/my-skills --skill review-code`, explain the limitation and check the tests and full task diff yourself against the requirements, project rules, affected callers and error paths.

Validate findings against the evidence. Resolve confirmed must and should findings in scope. Explain disputed findings and keep optional suggestions separate. Rerun checks affected by fixes, including the full suite if its result could have changed. Commit verified corrections separately under the same commit policy.

If `review-code` found issues you corrected, give it the first report, changes and evidence for a focused recheck. If a recheck finds must or should problems and you correct them, request another, within the limit in `review-code`. Council manages its own rounds. Address any remaining confirmed defects and disclose corrections that received no recheck.

Report completed outcomes, commits, consequential decisions, checks and results, review coverage and anything unresolved. For each test-first cycle, give the focused command, the failure you observed and the passing rerun, and identify any behavior completed without a failing test. If blocked, make clear what remains and the state of the working tree.

## Test-first changes

Work one behavior at a time. Watch a test fail, make it pass, then refactor if useful.

When exploring the codebase, read `GLOSSARY.md` (if it exists) so test names and interface vocabulary match the project's domain language, and respect ADRs in the area you're touching.

### What a good test is

Tests verify behavior through public interfaces. A good test reads like a specification. “Retrying checkout charges the customer only once” describes an observable outcome even if the implementation changes completely.

Check each test against two possible edits. Would it fail if the behavior broke, for example if the customer were charged twice? Would it still pass if you reorganized the internals and preserved the behavior? Revise the test until both answers are yes.

### Seams: where tests go

A **seam** is the public interface where you observe behavior without reaching inside. Honor any seams agreed with the user or specified in the design or spec. Otherwise, use the design, real callers and nearby tests to choose the smallest public interface that exercises the behavior.

If setup is awkward, sketch the call a real consumer would make and reconsider the interface. Avoid exposing private state or adding an abstraction solely for tests.

### Anti-patterns

- **Implementation coupling.** A test that mocks internal collaborators, tests private methods or verifies through a side channel can break when you refactor. For example, read a saved record back through the public interface.
- **Tautological assertions.** If the assertion recomputes the expected value the way the code does (`expect(add(a, b)).toBe(a + b)`), both can share the same mistake. Take expected values from an independent source of truth such as a known-good literal, a worked example or the spec.
- **Mock drift.** A boundary mock returns, raises or writes something the real dependency never would. Base the mock's behavior on a recorded response, the dependency's docs or types, or a contract test.
- **Horizontal slicing.** Writing all tests first commits you to a test structure before you understand the implementation. Work in **vertical slices**. Let what you learned in each cycle guide the next test.

### Rules of the loop

**One slice at a time.** One seam, one test, one minimal implementation per cycle.

1. **Red.** Write and run a focused test for the next behavior. For a bug, reproduce the reported symptom. Confirm the test fails for the expected reason. If it passes immediately or fails for another reason, investigate the setup and the behavior before editing production code. If the behavior already works, report what you observed.
2. **Green.** Write only enough code to pass the test. Rerun the same test and confirm it passes. Never weaken the expectation to fit the implementation.
3. **Refactor if useful.** With the test passing, make small cleanups that preserve behavior. Rerun the test after each change. Restore green before starting the next cycle.

### When a reliable test is impractical

If you cannot meet an explicit requirement for strict TDD or a permanent regression test, stop and explain the blocker. Get the user's agreement before substituting another check.

Otherwise, use the closest reproducible check you can run before and after the change, such as replaying the same CLI input. Explain why an automated test was impractical, what the check established and what remains unverified.
