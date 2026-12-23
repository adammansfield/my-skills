# Implement

Turn an agreed design into a sequence of verified commits, test-first where behavior is testable, and review the combined result.

## Invocation

Follow the implicit user-invoked pattern in [skill mechanics](../../skills/writing-for-agents/references/SKILL-MECHANICS.md#invocation), with the description `Use when the user requests "implement the design".` The phrase keeps ordinary coding requests lightweight. Keep model invocation enabled so a delivery skill can call `implement` by name.

## Responsibilities

A confirmed [Carry Me](carry-me.md) conversation, in either mode, is sufficient input. A spec or ticket works too. The user chooses the scope. Implement chooses the order and finishes that scope without requiring another planning artifact or approval after each increment.

- Work test-first for testable behavior, following [Test-first changes](#test-first-changes), and run the full suite once at the end with the project's own test command. When the project's instructions or CI configuration leave the full suite to CI or to an explicit request, skip the local run, including reruns after review fixes, and report the focused checks that ran and why the full suite did not.
  - _Why:_ a project can keep its full suite for CI because it is slow or needs infrastructure the agent lacks, and an unconditional local run works against that policy. Reporting the deferral keeps the user able to tell what was verified. A delivery skill that needs the full suite on the exact commit it lands, as `build-and-land` does for a direct push, states that requirement itself.
- Commit on the current branch by default. A user may already have selected a worktree or may intend to work on `main`. A commit groups changes that can be understood and reverted together, even when they took multiple test-first cycles. Preserve the user’s existing work and leave delivery to separate instructions.
- Check each commit before making it. For the final review, give [Review Code](review-code.md) the original starting state so the reviewer can see the entire task even after the last commit. Keep fixes with the implementer and request rechecks within Review Code's three-pass limit. Disclose a fallback to self-review.
- An explicitly requested [Council](council.md) review of the same implementation replaces the routine review. Reviewing only a design leaves the resulting code unchecked. Independent behavioral verification remains a [separate roadmap capability](../skill-roadmap.md#what-to-build-next).
- The final report gives each cycle's focused command, observed failure and passing rerun, and identifies behavior completed without a failing test, so the user can tell observed results from outstanding work.

## Test-first changes

The test-first guidance lives in `SKILL.md`, in a `## Test-first changes` section after the steps, and the build step points to it for testable behavior before the agent chooses a seam or edits production code.

- _Why:_ This guidance was once a separate `tdd` skill that Implement called by name. Implement was its only caller, and outside an Implement run the user prefers to leave building and testing to the agent, so nothing should load test-first guidance on its own. Every Implement run that changes code needs the guidance, so a reference file would save little and add a read the agent can skip.

Read `GLOSSARY.md` when it exists, so test names and interface vocabulary match the project's domain language, and respect ADRs in the area being changed.

Tests verify behavior through public interfaces and read like a specification, as in a checkout retry that should charge the customer only once. Check each test against two edits: a plausible regression should make it fail, and a behavior-preserving refactor should leave it passing. Rework a test that misses either goal. These questions expose both weak assertions and unnecessary coupling.

A seam is the public interface where behavior is observed. Honor seams agreed with the user or specified in the design or spec, since a spec can supply a tested interface. Otherwise use the design, real callers and nearby tests to pick the smallest public interface that exercises the behavior. If setup is awkward, sketch a real call and reconsider the interface. Avoid exposing private state or adding abstractions just for tests.

Keep two anti-patterns, each with its fix: tautological assertions and mock drift. Work through one seam, one failing test and one minimal implementation at a time, so each result informs the next test.

The skill ships no example files. Textbook advice on good tests and on mocking only at boundaries is what agents already follow. The anti-patterns keep the cases they still get wrong that no other rule covers.

- _Why:_ Implementation coupling and horizontal slicing were also listed, but the refactor question already rejects a coupled test and the one-slice-per-cycle rule already rules out writing every test first.

Run the focused test before implementation, and for a bug reproduce the reported symptom. The first run shows the test can detect this failure. Investigate an unexpected pass or an unrelated failure before editing production code, and report behavior that already works. Make the smallest change that passes, rerun the same test and keep its expectations intact. Make optional small cleanups only while green, rerunning after each, so their effects stay observable without a separate review.

When a reliable test is impractical, run the closest reproducible check before and after the change, explain why an automated test was impractical and disclose what remains unverified. If an explicit requirement for strict TDD or a permanent regression test cannot be met, stop, explain the blocker and get the user's agreement before substituting another check. A reproducible check helps the user assess the change but cannot silently satisfy a stronger requirement. Changes with no testable behavior get a direct check that can reveal a mistake instead.

## Influences

- [implement](https://github.com/mattpocock/skills/blob/6634aff3416b6cd9cc6ac825ab68349096ff35eb/skills/engineering/implement/SKILL.md) informs fetching tickets and specs, working test-first, running focused checks during implementation and the full suite at the end, and committing review fixes separately.
- [tdd](https://github.com/mattpocock/skills/blob/6634aff3416b6cd9cc6ac825ab68349096ff35eb/skills/engineering/tdd/SKILL.md) supplies the structure of the test-first guidance: the glossary and ADR guidance, tests through public interfaces that read like a specification, seams, the anti-patterns and one vertical slice per cycle.
- [implement-spec](https://github.com/mattpocock/skills/blob/6634aff3416b6cd9cc6ac825ab68349096ff35eb/skills/engineering/implement-spec/SKILL.md) informs selecting work whose prerequisites are complete and reviewing the combined result.
- [incremental-implementation](https://github.com/addyosmani/agent-skills/blob/702dac3bb2282d8c88c003acb15070e21331cd08/skills/incremental-implementation/SKILL.md) informs small end-to-end changes, tackling uncertainty early, staying in scope and committing verified increments.
- [full-send](https://github.com/t3dotgg/tstack/blob/b4260d887cf22bd26617cdf86847138577d46414/skills/full-send/SKILL.md) informs direct evidence for the change, exercising runtime behavior and renewing evidence after corrections.
- [tdd](https://github.com/cursor/plugins/blob/37a77f767cd0a409a746e00bff005f6a9166d218/pstack/skills/tdd/SKILL.md) informs regression checks, diagnosing the initial failure, practical alternatives and reporting before-and-after evidence.
- [principle-sequence-verifiable-units](https://github.com/cursor/plugins/blob/37a77f767cd0a409a746e00bff005f6a9166d218/pstack/skills/principle-sequence-verifiable-units/SKILL.md) informs baselines and per-batch checks for migrations and repeated edits.
- [codebase-design](https://github.com/mattpocock/skills/blob/6634aff3416b6cd9cc6ac825ab68349096ff35eb/skills/engineering/codebase-design/SKILL.md) informs how to choose a small interface from the caller’s perspective and recognize awkward tests as a design signal.
- [test-driven-development](https://github.com/addyosmani/agent-skills/blob/702dac3bb2282d8c88c003acb15070e21331cd08/skills/test-driven-development/SKILL.md) informs focused and full runs, following the project's test policy on when the full suite runs locally, and small refactors with passing tests.
- [principle-test-behavior-not-implementation](https://github.com/cursor/plugins/blob/37a77f767cd0a409a746e00bff005f6a9166d218/pstack/skills/principle-test-behavior-not-implementation/SKILL.md) supplies the two questions about how a test responds to a regression and a refactor.
