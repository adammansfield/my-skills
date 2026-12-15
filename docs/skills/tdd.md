# TDD

Build a feature or fix a bug one behavior at a time, showing how each test fails before the change and passes afterward.

## Invocation

Follow the implicit user- and model-invoked pattern in `AGENTS.md`, with the description `Use when the user requests "TDD" or wants to build a feature or fix a bug test-first with red-green-refactor.` Keep model invocation enabled. A caller can request `tdd` by name, supply the behavior and testing interface, and take responsibility for the final suite run.

## Influences

- [codebase-design](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/engineering/codebase-design/SKILL.md) informs how to choose a small interface from the caller’s perspective and recognize awkward tests as a design signal.
- [test-driven-development](https://github.com/addyosmani/agent-skills/blob/57d90c8b288b6d87787e6451f24af6e095ef4488/skills/test-driven-development/SKILL.md) informs test command discovery, focused and full runs, and small refactors with passing tests.
- [tdd](https://github.com/cursor/plugins/blob/0a7e681e52d45436846fd182ca728e7d5b5f7435/pstack/skills/tdd/SKILL.md) informs regression checks, diagnosing the initial failure, practical alternatives and reporting before-and-after evidence.
- [principle-test-behavior-not-implementation](https://github.com/cursor/plugins/blob/0a7e681e52d45436846fd182ca728e7d5b5f7435/pstack/skills/principle-test-behavior-not-implementation/SKILL.md) supplies the two questions about how a test responds to a regression and a refactor.

## Upstream

### Sources

Matt Pocock’s [tdd](https://github.com/mattpocock/skills/blob/main/skills/engineering/tdd/SKILL.md). The accompanying [tests.md](../../skills/tdd/references/tests.md) and [mocking.md](../../skills/tdd/references/mocking.md) come from the same directory at the baseline. Compare these examples separately when syncing. The snapshot covers `SKILL.md` and `agents/openai.yaml`.

### Desired differences

- Use the description in `## Invocation` and the short description "Build and fix one behavior at a time with test-first feedback".
  - _Why:_ a request for integration tests alone may concern existing code and need no implementation cycle.
- Move upstream’s `tests.md` and `mocking.md` into `references/` unchanged and update their links under “What a good test is”.
  - _Why:_ the repository groups supporting examples in each skill’s `references/` directory.
- Open with the test-first cycle and leave planning, commits, review and independent verification to the caller. After the project vocabulary guidance, find the repository’s focused and full test commands and nearby conventions in its documentation, scripts, CI and tests.
  - _Why:_ a standalone run needs the same project-specific checks as a run inside a larger workflow, without taking over that workflow.
- In “What a good test is”, use a checkout retry that should charge the customer once. Ask whether a plausible regression would fail the test and a behavior-preserving refactor would pass it. Rework a test that misses either goal.
  - _Why:_ these questions expose both weak assertions and unnecessary coupling.
- Under “Seams”, replace routine user confirmation and the call to `codebase-design`. Honor agreed seams. Otherwise use the design, real callers and nearby tests to pick the smallest public interface that exercises the behavior. If setup is awkward, sketch a real call and reconsider the interface. Avoid exposing private state or adding abstractions just for tests. Ask only when unknown user priorities could materially affect a consequential choice.
  - _Why:_ callers can supply a tested interface in a spec. The standalone skill can make routine choices consistently across installations.
- In “Rules of the loop”, run the focused test before implementation. For bugs reproduce the reported symptom. Investigate an unexpected pass or unrelated failure before proceeding. Report any behavior that already works. Make the smallest change, rerun the same test and keep its expectations intact. Replace deferred refactoring with optional small cleanups while green, rerunning after each.
  - _Why:_ the first run establishes that the test can detect this failure. Keeping cleanup within a passing cycle makes its effects observable without a separate review skill.
- After the loop, explain how to handle an impractical automated test. Run the closest reproducible check before and after when possible and disclose the gap. If an explicit requirement for strict TDD or a permanent test cannot be met, stop, explain the blocker and seek agreement before substituting another check.
  - _Why:_ a reproducible check can still help the user assess the change. It cannot silently satisfy a stronger requirement.
- Close with a full suite run once at the end unless the caller explicitly owns it. Report the observed failure, passing rerun, broader results and gaps, including any alternative check or skipped run.
  - _Why:_ the caller can coordinate a single run across several changes and needs to distinguish observed results from outstanding work.

### Inherited behavior to preserve

- Keep the name `tdd` and display name “TDD”. Keep the skill callable for a single change or a sequence of behaviors.
  - _Why:_ Matt’s `implement` and `implement-spec` both call `tdd` by name.
- Keep the glossary and architecture decision guidance, the public interface definition of a seam, and the links to the two example files. Preserve the examples of observable results, independent expected values and replacing external dependencies.
  - _Why:_ the project defines the domain language and the examples show how to apply it without inspecting private state.
- Keep the four anti-patterns covering implementation coupling, circular expectations, unrealistic mocks and writing all tests in advance. Work through one seam, one failing test and one minimal implementation at a time.
  - _Why:_ each test should constrain observable behavior and each result should inform the next test.

### Diff

Compared with [upstream commit `dc4eb4d7e5e8`](https://github.com/mattpocock/skills/commit/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf). Minus lines are upstream; plus lines are local. The sections above define intended behavior; this snapshot records the implementation and is refreshed during syncing.

#### SKILL.md

````diff
--- upstream/skills/engineering/tdd/SKILL.md
+++ skills/tdd/SKILL.md
@@ -1,39 +1,51 @@
 ---
 name: tdd
-description: Test-driven development. Use when the user wants to build features or fix bugs test-first, mentions "red-green-refactor", or wants integration tests.
+description: Use when the user requests "TDD" or wants to build a feature or fix a bug test-first with red-green-refactor.
 ---
 
 # Test-Driven Development
 
-TDD is the red → green loop. This skill is the reference that makes that loop produce tests worth keeping: what a good test is, where tests go, the anti-patterns, and the rules of the loop. Every section applies on every cycle: consult them before and during the loop, not after.
+Work one behavior at a time. Watch a test fail, make it pass, then refactor if useful. Leave task planning, commits, review and independent verification to the caller.
 
 When exploring the codebase, read `GLOSSARY.md` (if it exists) so test names and interface vocabulary match the project's domain language, and respect ADRs in the area you're touching.
 
+Find the project's commands for running one test and the full suite in its docs, scripts or CI. Follow nearby tests for placement, naming and setup.
+
 ## What a good test is
 
-Tests verify behavior through public interfaces, not implementation details. Code can change entirely; tests shouldn't. A good test reads like a specification: "user can checkout with valid cart" tells you exactly what capability exists, and it survives refactors because it doesn't care about internal structure.
+Tests verify behavior through public interfaces. A good test reads like a specification. “Retrying checkout charges the customer only once” describes an observable outcome even if the implementation changes completely.
 
-See [tests.md](tests.md) for examples and [mocking.md](mocking.md) for mocking guidelines.
+Check each test against two possible edits. Would it fail if the behavior broke, for example if the customer were charged twice? Would it still pass if you reorganized the internals and preserved the behavior? Revise the test until both answers are yes.
+
+See [tests.md](references/tests.md) for examples and [mocking.md](references/mocking.md) for mocking guidelines.
 
 ## Seams: where tests go
 
-A **seam** is the public boundary you test at: the interface where you observe behavior without reaching inside. Tests live at seams, never against internals.
+A **seam** is the public interface where you observe behavior without reaching inside. Honor any seams agreed with the user or specified by the caller. Otherwise, use the design, real callers and nearby tests to choose the smallest public interface that exercises the behavior.
 
-**Test only at pre-agreed seams.** Before writing any test, write down the seams under test and confirm them with the user. No test is written at an unconfirmed seam. You can't test everything, so agreeing the seams up front is how testing effort lands on the critical paths and complex logic instead of every edge case.
-
-Ask: "What's the public interface, and which seams should we test?" Give each proposed seam a one-line note on what it catches and what it misses.
-
-When the shape of that interface is itself in question (how deep the module is, where the seam belongs, what the interface should expose), call the Skill tool with "codebase-design" for the vocabulary. It is the shared source of the module, interface, depth, seam, adapter, leverage and locality terms, and it is a reference to consult, not a session to run.
+If setup is awkward, sketch the call a real consumer would make and reconsider the interface. Avoid exposing private state or adding an abstraction solely for tests. Ask only when missing information about the user's goals or priorities could materially change a consequential choice.
 
 ## Anti-patterns
 
-- **Implementation-coupled**: mocks internal collaborators, tests private methods, or verifies through a side channel (querying the database instead of using the interface). The tell: the test breaks when you refactor but behavior hasn't changed.
-- **Tautological**: the assertion recomputes the expected value the way the code does (`expect(add(a, b)).toBe(a + b)`, a snapshot derived by hand the same way, a constant asserted equal to itself), so it passes by construction and can never disagree with the code. Expected values must come from an independent source of truth: a known-good literal, a worked example, the spec.
-- **Mock drift**: a boundary mock returns, raises or writes something the real dependency never would, so the test passes against behaviour that doesn't exist. Take the mock's behaviour from an independent source of truth too: a recorded response, the dependency's docs or types, a contract test.
-- **Horizontal slicing**: writing all tests first, then all implementation. Bulk tests verify _imagined_ behavior: you test the _shape_ of things rather than user-facing behavior, the tests go insensitive to real changes, and you commit to test structure before understanding the implementation. Work in **vertical slices** instead: one test → one implementation → repeat, each test a **tracer bullet** that responds to what the last cycle taught you.
+- **Implementation coupling.** A test that mocks internal collaborators, tests private methods or verifies through a side channel can break when you refactor. For example, read a saved record back through the public interface.
+- **Tautological assertions.** If the assertion recomputes the expected value the way the code does (`expect(add(a, b)).toBe(a + b)`), both can share the same mistake. Take expected values from an independent source of truth such as a known-good literal, a worked example or the spec.
+- **Mock drift.** A boundary mock returns, raises or writes something the real dependency never would. Base the mock's behavior on a recorded response, the dependency's docs or types, or a contract test.
+- **Horizontal slicing.** Writing all tests first commits you to a test structure before you understand the implementation. Work in **vertical slices**. Let what you learned in each cycle guide the next test.
 
 ## Rules of the loop
 
-- **Red before green.** Write the failing test first, then only enough code to pass it. Don't anticipate future tests or add speculative features.
-- **One slice at a time.** One seam, one test, one minimal implementation per cycle.
-- **Refactoring is not part of the loop.** It belongs to the review stage (see the `code-review` skill), not the red → green implementation cycle.
+**One slice at a time.** One seam, one test, one minimal implementation per cycle.
+
+1. **Red.** Write and run a focused test for the next behavior. For a bug, reproduce the reported symptom. Confirm the test fails for the expected reason. If it passes immediately or fails for another reason, investigate the setup and the behavior before editing production code. If the behavior already works, report what you observed.
+2. **Green.** Write only enough code to pass the test. Rerun the same test and confirm it passes. Never weaken the expectation to fit the implementation.
+3. **Refactor if useful.** With the test passing, make small cleanups that preserve behavior. Rerun the test after each change. Restore green before starting the next cycle.
+
+## When a reliable test is impractical
+
+If you cannot meet an explicit requirement for strict TDD or a permanent regression test, stop and explain the blocker. Get the user's agreement before substituting another check.
+
+Otherwise, use the closest reproducible check you can run before and after the change, such as replaying the same CLI input. Explain why an automated test was impractical, what the check established and what remains unverified. Identify any work completed without a failing test.
+
+## Finish
+
+Run the full suite once at the end unless the caller explicitly takes responsibility for that run. Report the focused command, the failure you observed, the result after the change and the broader checks. Identify any checks skipped or left to the caller and why.
````

#### agents/openai.yaml

````diff
--- upstream/skills/engineering/tdd/agents/openai.yaml
+++ skills/tdd/agents/openai.yaml
@@ -1,3 +1,3 @@
 interface:
   display_name: "TDD"
-  short_description: "Test-driven red-green-refactor"
+  short_description: "Build and fix one behavior at a time with test-first feedback"
````
