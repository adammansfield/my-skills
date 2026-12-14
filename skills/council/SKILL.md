---
name: council
description: Use when the user requests "council".
---

# Council

Before an audit, address outstanding PR comments, fix known issues, and run
relevant checks. Give council the updated implementation; do not defer known
fixes until reviews return. If the user wants to discard the implementation
and explore new ideas, skip fixes to code being replaced.

Bring in up to three delegates to help with the user's request, usually for
review or feedback. Use one strong model from each of up to three different
model families, such as Claude, GPT and Gemini. If the user's instructions
name council members, use those, with the account, model and effort they name.
Otherwise pick the most capable model available from each family at high
reasoning effort.

Start one delegate per model in parallel, and run with every family you can
reach, even one. If a family has no reachable model, or a named member is
unavailable, report it, quoting the exact error message, if there was one,
without its stack trace. Leave its seat empty rather than giving it to another
model from a family already seated.

Give each delegate the request and relevant context. For review or feedback,
keep their work read-only. Collect their responses and summarize the useful
findings, disagreements, and recommended next steps.

Do not wait idle. When a result arrives, check its findings against the code
at once and decide what to fix while the other delegates run. Do not edit
files while a delegate still reviews the same checkout. If the user's
instructions mark a delegate as non-blocking, do not wait for it; treat a
late result as feedback and do not record it in the table.

For a code review, the change runs from its merge base with the default
branch, or the base the user names, through the working tree, untracked files
included. Confirm the base resolves and the diff is not empty before starting
any delegate. Give every delegate the same diff command, the change's intent,
what is out of scope, and the results of the checks you ran.
Ask each code-review delegate for findings labelled must (the intended case is
wrong), should (a real bug callers will hit) or could (everything else), each
with an id, file and line, and a score from -1 to 1 in steps of 0.25 for the
change's net effect on overall code health: 1 greatly improves it, 0.5 improves
it, 0 leaves it no better or worse, -0.5 harms it, -1 greatly harms it.
Tell code-review delegates not to raise findings or lower the score for
missing permanent tests on narrow fixes, UI polish, or exotic edges when the
author provides verification proof, and to flag low-value or redundant new
tests in the diff.
Count each full review pass as one round.
A fresh review after fixes starts a new round.

If the work ends in a pull request, put the results in the PR description.
Put this section before the model and harness line at the end:

```markdown
## Council review

Rounds: 2

| Delegate | Round 1 | Round 2 |
| --- | --- | --- |
| Claude Opus | 1 must, 2 should, 1 could (-0.25) | 0 must, 0 should, 1 could (+0.75) |
| GPT Sol | 0 must, 1 should, 2 could (+0.25) | 0 must, 0 should, 0 could (+1) |
| Gemini Pro | 0 must, 2 should, 0 could (+0.5) | 0 must, 0 should, 1 could (+0.75) |
```

In each cell, count the findings the delegate had open in that round by label,
then give its score with its sign.

If a delegate gives no score, write `no score`. Do not invent one.
If the PR is open, edit the description. Do not post a comment for this.
If there is no PR, put the same results in the final reply only.

If you agree with their recommendations, make the changes and request a fresh
review after. Continue this process until all delegates are satisfied with the
outcome, for at most three rounds unless the user's instructions set another
limit. A code-review delegate is satisfied when none of its must or should
findings is still open; its score does not decide. Fixes to could findings,
comments or docs need no fresh review. Ask later rounds to review only the changes since
the previous round and the findings still open, marking each earlier finding
resolved or still open by its id. When the rounds run out, show each open
disagreement with both sides in two or three lines, and let the user decide.

Do not let repeated reviews result in scope creep. It is your job to fight to
keep scope limited. Never add tests or extract helpers solely to satisfy
could findings or chase a higher score once real bugs are fixed.
