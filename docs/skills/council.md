# Council

Review or feedback from one strong model in each of up to three model families, repeated after fixes until they are satisfied or three rounds have run, so a change or idea is checked by models that share few of its author's blind spots.

## Invocation

Follow the implicit user-invoked pattern in `AGENTS.md`, with the description `Use when the user requests "council".` Keep model invocation enabled so the natural-language phrase can select the skill. The description carries no broader "review" trigger: a council starts up to three costly delegates, so the model reaches it only when asked.

## Upstream

### Sources

[council](https://github.com/t3dotgg/tstack/blob/main/skills/council/SKILL.md).

### Desired differences

- Use the description quoted in `## Invocation`, the display name "Council", and the short description "Get review or feedback from models in up to three families". Upstream ships no `agents/openai.yaml`, so its Diff records the whole file as added.
  - _Why:_ the description follows this repository's implicit user-invoked pattern; upstream's "Trigger this if the user says 'council'." names the same phrase.
- Replace "Bring in three delegates" with "Bring in up to three delegates", and replace upstream's provider and flagship sentences with: "Use one strong model from each of up to three different model families, such as Claude, GPT and Gemini. If the user's instructions name council members, use those, with the account, model and effort they name. Otherwise pick the most capable model available from each family at high reasoning effort."
  - _Why:_ "model family" rather than "provider", because T3 Code lists each account as its own provider, and another account with the same models adds no independence. This follows [Carry Me](carry-me.md#desired-differences).
  - _Why:_ "most capable" rather than "latest flagship", because recency is a weak proxy for review quality, a newer small model can be the latest, and an agent may not know which models are newest.
  - _Why:_ naming no specific models keeps the skill from aging and ranking models on the host's behalf; the family names show what a different family means.
  - _Why:_ naming the account lets user rules pick among several accounts that offer the same family.
- Replace upstream's T3 Code paragraph with: "Start one delegate per model in parallel, and run with every family you can reach, even one. If a family has no reachable model, or a named member is unavailable, report it, quoting the exact error message, if there was one, without its stack trace. Leave its seat empty rather than giving it to another model from a family already seated."
  - _Why:_ it names no host tools: a host that runs other model families, such as T3 Code, already says how, so naming its tools here would cache the host's instructions.
  - _Why:_ "up to three" and "even one", because the user does not always have three providers available, and a review from the families at hand beats none. Upstream's "report it instead of substituting" leaves unclear whether a short council runs at all.
  - _Why:_ "a family has no reachable model" rather than "cannot reach three providers", so a council the user names with two members, such as Codex and Claude, runs without a report every time.
  - _Why:_ the empty seat keeps upstream's refusal to substitute: a second model from a seated family adds little independence and would make the council look more cross-family than it is. Unlike Carry Me, which falls back to its own sub-agent without reporting it as a gap, the council reports each missing family so a short council is visible.
  - _Why:_ the exact message tells the user whether a provider is disabled, a quota is exhausted or a model id is unknown; the stack trace would bury it.
- Replace "For a code review, ask each delegate for a score out of 10." with a code-review paragraph and request, keeping upstream's test and round sentences after them:
  > For a code review, the change runs from its merge base with the default branch, or the base the user names, through the working tree, untracked files included. Confirm the base resolves and the diff is not empty before starting any delegate. Give every delegate the same diff command, the change's intent, what is out of scope, and the results of the checks you ran.
  > Ask each code-review delegate for findings labelled must (the intended case is wrong), should (a real bug callers will hit) or could (everything else), each with an id, file and line, and a score from -1 to 1 in steps of 0.25 for the change's net effect on overall code health: 1 greatly improves it, 0.5 improves it, 0 leaves it no better or worse, -0.5 harms it, -1 greatly harms it.
  - _Why:_ upstream leaves the scope to the conversation that invokes it. Naming it lets a council review a branch from a fresh thread, and the same diff command keeps every delegate on the same change. The scope and the three severity tiers follow tstack's [sol-loop](https://github.com/t3dotgg/tstack/blob/main/skills/sol-loop/SKILL.md).
  - _Why:_ must, should and could rather than sol-loop's blocker, should and nit: three modal verbs read as one scale that models know from MoSCoW and RFC 2119, where should means fix unless there is a good reason not to, as this loop treats it. "Could" covers rare paths and small costs, which "nit" undersells as style.
  - _Why:_ a score from -1 to 1 rather than out of 10, because unanchored ten-point scores read like school grades: reviews bunch at 7 to 9 and anything under 6 reads as a failure. The sign gives zero a meaning, no net change in code health, which is the approval bar Addy Osmani's [code-review-and-quality](https://github.com/addyosmani/agent-skills/blob/main/skills/code-review-and-quality/SKILL.md) borrows from Google. Steps of 0.25 give nine labelled points, as fine as delegates from different families grade consistently; steps of 0.1 would be a ten-point scale renamed.
  - _Why:_ the score measures the change's net value, which the findings, a list of what is wrong, do not.
  - _Why:_ checking the base and diff first fails a bad ref once, not inside three costly delegates. This follows Matt Pocock's [code-review](https://github.com/mattpocock/skills/blob/main/skills/engineering/code-review/SKILL.md).
  - _Why:_ one skill with a code-review paragraph, rather than a separate review skill, because upstream already serves both review and exploring ideas, and the two would share every other paragraph.
- In the `## Council review` example, show each cell as the delegate's open findings by label, then its signed score, such as `0 must, 1 should, 3 could (+0.5)`, and add after the example: "In each cell, count the findings the delegate had open in that round by label, then give its score with its sign." Replace "do not record its score" with "do not record it in the table".
  - _Why:_ the counts are what end the loop, so a PR reader sees why a delegate was or was not satisfied; the score follows as the delegate's overall view.
- Replace "deduct points" in upstream's test guidance with "raise findings or lower the score", and "optional nits" in its scope-creep paragraph with "could findings".
  - _Why:_ on this scale a missing test would surface as a finding, which can keep the loop running, not only as lost points; "could findings" names the optional tier by its label.
- Extend "Continue this process until all delegates are satisfied with the outcome" with ", for at most three rounds unless the user's instructions set another limit", then add: "A code-review delegate is satisfied when none of its must or should findings is still open; its score does not decide. Fixes to could findings, comments or docs need no fresh review. Ask later rounds to review only the changes since the previous round and the findings still open, marking each earlier finding resolved or still open by its id. When the rounds run out, show each open disagreement with both sides in two or three lines, and let the user decide."
  - _Why:_ upstream never defines satisfied or bounds the loop. With three delegates, one often raises something each round, so the severity labels, not a delegate's overall verdict, decide: a delegate that wants changes only for could findings does not start another round. No verdict is requested, since it would not decide anything.
  - _Why:_ the score stays a report, not a stop rule, matching upstream's ban on chasing a higher score; one flow with both a score and a round limit, rather than a mode for each, because they answer different questions.
  - _Why:_ three rounds follows sol-loop's default budget; a dispute that outlasts it is the user's call. The user's instructions can set another limit, such as more rounds for risky work, instead of the skill encoding sol-loop's extension to five rounds for security, data loss or concurrency.
  - _Why:_ skipping a fresh review for could, comment or doc fixes, and narrowing later rounds to new changes and open findings by id, follow sol-loop. A council pays for each round once per delegate, so narrowing saves more here.

### Inherited behavior to preserve

- Fix known issues, address PR comments and run checks before the audit, except for code the user wants to discard.
- Give delegates the request and context, keep review work read-only, and summarize useful findings, disagreements and next steps.
- Act on each result as it arrives without editing a checkout a delegate still reviews, and treat a non-blocking delegate's late result as feedback.
- Keep upstream's test guidance for code-review delegates, the round counting, and the `## Council review` table in an open PR's description, writing `no score` rather than inventing one.
- Fight scope creep: never add tests or extract helpers solely for optional findings or a higher score.

### Diff

Compared with [upstream commit `1b7c50ecfdd8`](https://github.com/t3dotgg/tstack/commit/1b7c50ecfdd85154180fa0282a75a7f635ea451e). Minus lines are upstream; plus lines are local. The sections above define intended behavior; this snapshot records the implementation and is refreshed during syncing.

#### SKILL.md

````diff
--- upstream/skills/council/SKILL.md
+++ skills/council/SKILL.md
@@ -1,6 +1,6 @@
 ---
 name: council
-description: Trigger this if the user says 'council'.
+description: Use when the user requests "council".
 ---
 
 # Council
@@ -10,16 +10,18 @@
 fixes until reviews return. If the user wants to discard the implementation
 and explore new ideas, skip fixes to code being replaced.
 
-Bring in three delegates to help with the user's request, usually for review
-or feedback. Use one strong model from each of three different providers, at
-high reasoning effort. If the user's instructions name council members, use
-those. Otherwise pick the latest flagship model from each provider, for
-example Claude Opus, GPT Sol, and Gemini Pro.
+Bring in up to three delegates to help with the user's request, usually for
+review or feedback. Use one strong model from each of up to three different
+model families, such as Claude, GPT and Gemini. If the user's instructions
+name council members, use those, with the account, model and effort they name.
+Otherwise pick the most capable model available from each family at high
+reasoning effort.
 
-In T3 Code, use `orchestrator_capabilities` to resolve the models, then
-`delegate_task` to start one delegate per model in parallel. Elsewhere, use
-the harness's subagent tools. If you cannot reach three providers, or a named
-member is unavailable, report it instead of substituting.
+Start one delegate per model in parallel, and run with every family you can
+reach, even one. If a family has no reachable model, or a named member is
+unavailable, report it, quoting the exact error message, if there was one,
+without its stack trace. Leave its seat empty rather than giving it to another
+model from a family already seated.
 
 Give each delegate the request and relevant context. For review or feedback,
 keep their work read-only. Collect their responses and summarize the useful
@@ -29,12 +31,22 @@
 at once and decide what to fix while the other delegates run. Do not edit
 files while a delegate still reviews the same checkout. If the user's
 instructions mark a delegate as non-blocking, do not wait for it; treat a
-late result as feedback and do not record its score.
+late result as feedback and do not record it in the table.
 
-For a code review, ask each delegate for a score out of 10.
-Tell code-review delegates not to deduct points for missing permanent tests on
-narrow fixes, UI polish, or exotic edges when the author provides verification
-proof, and to flag low-value or redundant new tests in the diff.
+For a code review, the change runs from its merge base with the default
+branch, or the base the user names, through the working tree, untracked files
+included. Confirm the base resolves and the diff is not empty before starting
+any delegate. Give every delegate the same diff command, the change's intent,
+what is out of scope, and the results of the checks you ran.
+Ask each code-review delegate for findings labelled must (the intended case is
+wrong), should (a real bug callers will hit) or could (everything else), each
+with an id, file and line, and a score from -1 to 1 in steps of 0.25 for the
+change's net effect on overall code health: 1 greatly improves it, 0.5 improves
+it, 0 leaves it no better or worse, -0.5 harms it, -1 greatly harms it.
+Tell code-review delegates not to raise findings or lower the score for
+missing permanent tests on narrow fixes, UI polish, or exotic edges when the
+author provides verification proof, and to flag low-value or redundant new
+tests in the diff.
 Count each full review pass as one round.
 A fresh review after fixes starts a new round.
 
@@ -48,10 +60,13 @@
 
 | Delegate | Round 1 | Round 2 |
 | --- | --- | --- |
-| Claude Opus | 7/10 | 9/10 |
-| GPT Sol | 8/10 | 10/10 |
-| Gemini Pro | 7/10 | 9/10 |
+| Claude Opus | 1 must, 2 should, 1 could (-0.25) | 0 must, 0 should, 1 could (+0.75) |
+| GPT Sol | 0 must, 1 should, 2 could (+0.25) | 0 must, 0 should, 0 could (+1) |
+| Gemini Pro | 0 must, 2 should, 0 could (+0.5) | 0 must, 0 should, 1 could (+0.75) |
 ```
+
+In each cell, count the findings the delegate had open in that round by label,
+then give its score with its sign.
 
 If a delegate gives no score, write `no score`. Do not invent one.
 If the PR is open, edit the description. Do not post a comment for this.
@@ -59,8 +74,14 @@
 
 If you agree with their recommendations, make the changes and request a fresh
 review after. Continue this process until all delegates are satisfied with the
-outcome.
+outcome, for at most three rounds unless the user's instructions set another
+limit. A code-review delegate is satisfied when none of its must or should
+findings is still open; its score does not decide. Fixes to could findings,
+comments or docs need no fresh review. Ask later rounds to review only the changes since
+the previous round and the findings still open, marking each earlier finding
+resolved or still open by its id. When the rounds run out, show each open
+disagreement with both sides in two or three lines, and let the user decide.
 
 Do not let repeated reviews result in scope creep. It is your job to fight to
 keep scope limited. Never add tests or extract helpers solely to satisfy
-optional nits or chase a higher score once real bugs are fixed.
+could findings or chase a higher score once real bugs are fixed.
````

#### agents/openai.yaml

````diff
--- /dev/null
+++ skills/council/agents/openai.yaml
@@ -0,0 +1,3 @@
+interface:
+  display_name: "Council"
+  short_description: "Get review or feedback from models in up to three families"
````
