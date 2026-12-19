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

- For testable behavior, load and follow the `tdd` skill. Give it the behavior and any agreed testing interface. Explicitly take responsibility for the final suite run. If `tdd` is unavailable, show `npx skills add adammansfield/my-skills --skill tdd` and stop before implementing that behavior. Independent work that genuinely needs no TDD can proceed.
- For other changes, choose a direct check that can reveal a mistake, such as rendering the edited output or running the affected command. Report what the check cannot establish.
- If evidence invalidates a design decision, revisit the affected choices before continuing.

Before each commit, inspect the exact changes it will contain, remove leftovers and keep unrelated edits out. A logical commit can contain several TDD cycles. Commit a coherent, verified change with its tests and related docs. Preserve unrelated staged changes even when committing. If you cannot isolate your edits safely, leave them uncommitted and explain why.

Continue through the requested scope without waiting for approval between increments.

## Check and review the whole change

Compare the combined result with each agreed outcome. Run the full suite once at completion and any remaining project checks. Exercise runtime changes directly where practical. Report any checks you could not run.

Call `review-code` for the completed implementation, even if all changes are committed. If the user explicitly requests `council` for this same completed change, substitute that review. A design-only review leaves the implementation review due.

For either review, specify the starting commit as the base, including on `main`. Pass the worktree, prior edits to exclude, task commits and pending files, agreed requirements, relevant standards and check results.

If no independent reviewer returns a usable review, follow the self-review procedure in `review-code` once and disclose the fallback. If you need `review-code` and it is missing, show `npx skills add adammansfield/my-skills --skill review-code`, explain the limitation and check the tests and full task diff yourself against the requirements, project rules, affected callers and error paths.

Validate findings against the evidence. Resolve confirmed must and should findings in scope. Explain disputed findings and keep optional suggestions separate. Rerun checks affected by fixes, including the full suite if its result could have changed. Commit verified corrections separately under the same commit policy.

If `review-code` found issues you corrected, give it the first report, changes and evidence for a focused recheck. If a recheck finds must or should problems and you correct them, request another, within the limit in `review-code`. Council manages its own rounds. Address any remaining confirmed defects and disclose corrections that received no recheck.

Report completed outcomes, commits, consequential decisions, checks and results, review coverage and anything unresolved. If blocked, make clear what remains and the state of the working tree.
