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
review or feedback. Seat one strong model from each of up to three different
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

Do not wait idle. When a result arrives, check its findings against the subject
at once and decide what to fix while the other delegates run. Do not edit
files while a delegate still reviews the same checkout. If the user's
instructions mark a delegate as non-blocking, do not wait for it; treat a
late result as feedback and do not record it in the table.

For a code review, the change spans its merge base with the default branch,
or the base the user names, through the working tree, untracked files
included. Confirm the base resolves and the diff is not empty before starting
any delegate.

Give every delegate the same brief, with each field filled in:

```text
Request: <what the user asked for>
Subject: <for code: the diff command and `git status --short` output;
otherwise: the plan, the proposal, or the options being compared>
Intent: <what the change or proposal is for>
Standards: <documents you know the subject must follow, such as AGENTS.md,
or none>
Out of scope: <what not to review>
Checks run: <the checks you ran and their results, or none>

Keep your work read-only.

Check the subject against its intent for missing or partial requirements,
behavior nobody asked for, and wrong behavior. For code, cover correctness,
readability, architecture, security and performance, where relevant. A
finding against a standard names the rule it breaks.

Label each finding:
- must: the proposal fails its goal (for code: the intended case is wrong)
- should: a real problem people will hit (for code: a real bug callers will hit)
- could: everything else

Before reporting a finding, verify it against the evidence available (for
code: the callers, guards and tests that reach it), and drop it if it does not
hold. Must and should findings need concrete support; report a concern you
could not verify as could and say so. Zero findings is a valid result. State
the concrete impact, quantifying it when evidence permits. Breaking a
documented standard is could unless it also meets must or should. Label a
defect the subject did not introduce could and start its claim with
`pre-existing:`, unless the subject exposes it, makes it worse, or sets out to
fix it.

Score the net effect of adopting the proposal on its goal (for code: on overall
code health) from -1 to 1 in steps of 0.25: 1 greatly improves it, 0.5
improves it, 0 leaves it no better or worse, -0.5 harms it, -1 greatly harms
it. If several options are compared and none is chosen yet, or there is no
proposal, write `SCORE: no score` and label each suggestion could.

For code, do not raise findings or lower the score for missing permanent tests
on narrow fixes, UI polish, or exotic edges when the author provides
verification proof, and flag low-value or redundant new tests in the diff.

Reply in this format, most important finding first:
SCORE: <signed score, or no score>
<id> <must|should|could> <location> - <claim> - <suggested fix>
The location is file:line for code; otherwise the section or option.
```

For later rounds, add to the brief:

```text
Round <n>: review only the changes since round <n-1> and the findings still
open, but score the whole revised subject. After the SCORE line, write one
line per earlier finding, `<id> resolved` or `<id> open <label>`, then any new
findings. Findings against the dropped options <options, or none> are
resolved. Disputed findings, with the author's evidence: <ids and evidence,
or none>.
```

Count each full review pass as one round.
A fresh review after fixes starts a new round.

If the work ends in a pull request, put the results in the PR description.
Put this section before the model and harness line at the end:

```markdown
## Council review

Rounds: 2
Reviewed: the diff from `main`

| Delegate | Round 1 | Round 2 |
| --- | --- | --- |
| Claude Opus | 1 must, 2 should, 1 could (-0.25) | 0 must, 0 should, 1 could (+0.75) |
| GPT Sol | 0 must, 1 should, 2 could (+0.25) | 0 must, 0 should, 0 could (+1) |
| Gemini Pro | 0 must, 2 should, 0 could (+0.5) | 0 must, 0 should, 1 could (+0.75) |
```

Name what was reviewed. In each cell, count by label the findings the delegate
had open in that round, earlier ones it marked open plus new ones, before your
fixes, then give its score with its sign.

If a delegate gives no score, write `no score`. Do not invent one.
If the PR is open, edit the description. Do not post a comment for this.
If there is no PR, put the same results in the final reply only.

If you agree with their recommendations, make the changes and request a fresh
review after. Continue this process until all delegates are satisfied with the
outcome, for at most three rounds unless the user's instructions set another
limit. A delegate is satisfied when none of its must or should findings is
still open; its score does not decide. Fixes to could findings, comments or
docs need no fresh review. If you disagree with a must or should finding, send
it back in the next round with your evidence. When you drop an option, its
findings close. When the rounds run out, list any fixes made after the last
review as not re-reviewed, show each open disagreement with both sides in two
or three lines, and let the user decide.

Do not let repeated reviews result in scope creep. It is your job to fight to
keep scope limited. Never add tests or extract helpers solely to satisfy
could findings or chase a higher score once real bugs are fixed.
