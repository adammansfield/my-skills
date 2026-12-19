---
name: review-code
description: Use when the user requests "review code" or wants an independent review of code changes.
---

# Review Code

Get one fresh review of the requested change. Return findings to the caller, who owns fixes and verification. Keep the review read-only.

## Establish the scope

Use the caller's starting state and scope when supplied. Include task commits, staged and unstaged changes and new files within that scope. Separate pre-existing work using the caller's record of what was already present, including edits in shared files.

For a standalone review, follow the user's requested range. For a branch, use its merge base with the target branch. For pending work alone, compare with `HEAD`. If the range is ambiguous, resolve it from context or ask.

Verify the base and inspect the actual changes. For a review through the working tree, use `git diff <base>` and read relevant untracked files listed by `git ls-files --others --exclude-standard`. For a committed range, compare the two endpoints. Report an empty scope without claiming approval.

Identify the requested behavior from the conversation, spec or ticket. If unavailable, say which requirements you couldn't assess and still review the code.

## Give one reviewer the change

Use a single fresh-context subagent from your provider by default. Honor a requested provider, model and effort. Give it the worktree path, exact comparison and new files, prior changes to exclude, intent, relevant project rules and check results, including known failures. Confirm it can see the same changes. Keep the reviewed state stable while it reads.

Give the reviewer the checks and reporting instructions below. If delegation is unavailable or returns no usable review, apply them yourself. Label the result as self-review and explain why independent review was unavailable.

- Work read-only. Leave edits, commits and posting to the caller. Do not delegate further.
- Read the tests first. Identify the behavior they protect and any realistic regression they would miss. Trace changed paths through their callers and error handling.
- Check the implementation against the agreed scope for omissions, incorrect behavior and unwanted additions. Separately check applicable project rules and cite any rule violated.
- Weigh correctness, readability, architecture, security and performance where they matter:
  - **Correctness.** Empty, null and boundary inputs, error paths, and races or state left inconsistent after a failure.
  - **Readability.** Whether another engineer or agent could follow it without the author: dead code, abstractions that do not earn their cost, and repeated conditionals that express one decision.
  - **Architecture.** Fit with existing patterns, module boundaries and dependency direction, feature logic leaking into shared modules, and refactors that move complexity rather than reduce it.
  - **Security.** External data treated as untrusted and validated at the boundary, secrets kept out of code and logs, and authorization on every path.
  - **Performance.** N+1 queries, unbounded loops or fetches, missing pagination and expensive work in hot paths.
- Test each suspected problem against the surrounding code, guards and existing checks. Reproduce failures when practical without changing the checkout. Give the command or input, what you expected and what happened, or trace the concrete failure in the code. Drop disproven concerns and combine findings with the same cause.

## Return findings

Lead with the most important findings. Give each a stable ID, severity, file and line, impact, supporting evidence and a focused correction. For a structural problem, name the smallest restructuring that addresses its cause. Give structural regressions with a concrete maintenance cost priority over cosmetic suggestions. Use these severities without a numerical score.

- **must** — the intended case fails.
- **should** — another realistic case breaks for callers.
- **could** — optional improvement, pre-existing issue or unverified concern. Identify which. Escalate an existing defect only if the change exposes or worsens it or was meant to fix it.

Require concrete evidence for must and should. Give the reviewed scope, reviewer or fallback, and gaps in coverage. If nothing stands up, say so.

## Follow-up

Return control after the first pass. If the caller supplies corrections, do one focused follow-up. Give a fresh reviewer the original scope, prior findings with IDs, caller's evidence and changes since the last pass. Apply the same fallback if needed. Check only disputed or unresolved findings and the corrections, including regressions they introduce. Mark IDs resolved or still open, report new findings and stop. Do another follow-up only for corrections to must or should findings from the last pass, and stop after three passes in all, counting the first.
