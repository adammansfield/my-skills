# Council

Review or feedback from one strong model in each of up to three model families, repeated after fixes until they are satisfied, so a change or idea is checked by models that share few of its author's blind spots.

## Invocation

Follow the implicit user-invoked pattern in `AGENTS.md`, with the description `Use when the user requests "council".` Keep model invocation enabled so the natural-language phrase can select the skill. The description carries no broader "review" trigger: a council starts up to three costly delegates, so the model reaches it only when asked.

## Influences

- [sol-loop](https://github.com/t3dotgg/tstack/blob/b4260d887cf22bd26617cdf86847138577d46414/skills/sol-loop/SKILL.md): the code-review scope, the three severity tiers, the edits that need no fresh review, and narrowing later rounds to new changes and open findings.
- [code-review](https://github.com/mattpocock/skills/blob/4cf254eb8ad1036500595515332f8b3030c25cce/skills/engineering/code-review/SKILL.md): checking the base and diff before starting any reviewer, and, from its Spec and Standards axes, checking the subject against its intent and against named standards.
- [code-review-and-quality](https://github.com/addyosmani/agent-skills/blob/57d90c8b288b6d87787e6451f24af6e095ef4488/skills/code-review-and-quality/SKILL.md): scoring code on overall code health, the five review dimensions, verifying findings before reporting them, accepting zero findings, ordering findings by importance, stating concrete impact, and keeping pre-existing defects apart.

## Upstream

### Sources

[council](https://github.com/t3dotgg/tstack/blob/main/skills/council/SKILL.md).

### Desired differences

- Use the description quoted in `## Invocation`, the display name "Council", and the short description "Get review or feedback from models in up to three families". Upstream ships no `agents/openai.yaml`, so its Diff records the whole file as added.
  - _Why:_ the description follows this repository's implicit user-invoked pattern; upstream's "Trigger this if the user says 'council'." names the same phrase.
- Replace upstream's "Run three read-only delegates in parallel (one flagship model from each of three different providers …, or whichever models the user names)." with: "Run read-only delegates in parallel to help with the user's request, usually for review or feedback. Seat one strong model from each of up to three model families, such as Claude, GPT and Gemini. If the user's instructions name council members, use those, with the account, model and effort they name. Otherwise pick the most capable model available from each family at high reasoning effort."
  - _Why:_ "to help with the user's request, usually for review or feedback" keeps councils on ideas and plans in view, which the one brief below serves alongside code review.
  - _Why:_ the limit of three appears once, on the seats, where it applies.
  - _Why:_ "Seat" rather than "Use", so an unreachable family reads as an empty seat in the next paragraph.
  - _Why:_ "model family" rather than "provider", because T3 Code lists each account as its own provider, and another account with the same models adds no independence. This follows [Carry Me](carry-me.md#desired-differences).
  - _Why:_ "most capable" rather than "flagship", because the newest or headline model is a weak proxy for review quality, and an agent may not know which models are newest.
  - _Why:_ naming no specific models keeps the skill from aging and ranking models on the host's behalf; the family names show what a different family means.
  - _Why:_ naming the account lets user rules pick among several accounts that offer the same family.
- After it, add: "Run with every family you can reach, even one. If a family has no reachable model, or a named member is unavailable, report it, quoting the exact error message, if there was one, without its stack trace. Leave its seat empty rather than giving it to another model from a family already seated."
  - _Why:_ "up to three" and "even one", because the user does not always have three providers available, and a review from the families at hand beats none. Upstream does not say what happens when a provider is unreachable.
  - _Why:_ "a family has no reachable model" rather than a count of providers, so a council the user names with two members, such as Codex and Claude, runs without a report every time.
  - _Why:_ the empty seat keeps the refusal to substitute from earlier upstream versions: a second model from a seated family adds little independence and would make the council look more cross-family than it is. Unlike Carry Me, which falls back to its own sub-agent without reporting it as a gap, the council reports each missing family so a short council is visible.
  - _Why:_ the exact message tells the user whether a provider is disabled, a quota is exhausted or a model id is unknown; the stack trace would bury it.
  - _Why:_ it names no host tools: a host that runs other model families, such as T3 Code, already says how, so naming its tools here would cache the host's instructions.
- Replace upstream's "For code reviews or `council N`, ask each delegate for a score out of 10." paragraph, test guidance included, with a code-review scope paragraph, a target paragraph, a brief for every delegate, and a later-round add-on:
  > For a code review, the change spans its merge base with the default branch, or the base the user names, through the working tree, untracked files included. Confirm the base resolves and the diff is not empty before starting any delegate.

  > For `council N`, N is a target score on the brief's scale, from -1 to 1 in steps of 0.25. If N is outside that range or off its steps, ask the user before starting any delegate. If several options are compared and none is chosen yet, or there is no proposal, say at the start that the target does not apply.

  The brief, in a `text` fence after "Give every delegate the same brief, with each field filled in:", has these parts:
  - Fields: Request; Subject ("for code: the diff command and `git status --short` output; otherwise: the plan, the proposal, or the options being compared"); Intent; Standards ("documents you know the subject must follow, such as AGENTS.md, or none"); Out of scope; Checks run.
  - "Keep your work read-only."
  - "Check the subject against its intent for missing or partial requirements, behavior nobody asked for, and wrong behavior. For code, cover correctness, readability, architecture, security and performance, where relevant. A finding against a standard names the rule it breaks."
  - The labels: "must: the proposal fails its goal (for code: the intended case is wrong)", "should: a real problem people will hit (for code: a real bug callers will hit)", "could: everything else".
  - One paragraph after the labels: "Before reporting a finding, verify it against the evidence available (for code: the callers, guards and tests that reach it), and drop it if it does not hold. Must and should findings need concrete support; report a concern you could not verify as could and say so. Zero findings is a valid result. State the concrete impact, quantifying it when evidence permits. Breaking a documented standard is could unless it also meets must or should. Label a defect the subject did not introduce could and start its claim with `pre-existing:`, unless the subject exposes it, makes it worse, or sets out to fix it."
  - The score: "the net effect of adopting the proposal on its goal (for code: on overall code health) from -1 to 1 in steps of 0.25: 1 greatly improves it, 0.5 improves it, 0 leaves it no better or worse, -0.5 harms it, -1 greatly harms it." Then: "If several options are compared and none is chosen yet, or there is no proposal, write `SCORE: no score` and label each suggestion could."
  - The test guidance: "For code, do not raise findings or lower the score for missing permanent tests on narrow fixes, UI polish, or exotic edges when the author provides verification proof, and flag low-value or redundant new tests in the diff."
  - The reply format, "most important finding first": a `SCORE: <signed score, or no score>` line, then one line per finding, `<id> <must|should|could> <location> - <claim> - <suggested fix>`, where the location is file:line for code and otherwise the section or option.

  The later-round add-on, also in a `text` fence after "For later rounds, add to the brief:", asks for only the changes since the previous round and the findings still open but a score for the whole revised subject, has the reply list each earlier finding as `<id> resolved` or `<id> open <label>` after the SCORE line and before any new findings, resolves findings against the dropped options it names, and lists disputed findings with the author's evidence.
  - _Why:_ upstream leaves the scope to the conversation that invokes it. Naming it lets a council review a branch from a fresh thread, and one brief keeps every delegate on the same subject. The scope and the three severity tiers follow tstack's [sol-loop](https://github.com/t3dotgg/tstack/blob/main/skills/sol-loop/SKILL.md).
  - _Why:_ the intent check and the Standards field follow Matt Pocock's code-review Spec and Standards axes, folded into the one brief rather than a sub-agent per axis, which would multiply the cost and split whole-subject review. Behavior nobody asked for is scope creep inside the subject itself. The author names the standards it knows once, without searching the repository first, and a subject without standards is not blocked.
  - _Why:_ the five dimensions are a one-sentence reminder from Addy Osmani's code-review-and-quality, without its checklists, whose severity rules conflict with the labels here.
  - _Why:_ verifying before reporting, accepting zero findings and stating impact follow code-review-and-quality, whose verification sentence the brief adapts, so Addy Osmani's MIT notice is in the root `LICENSE` and `THIRD_PARTY_NOTICES.md`. Verification sits in one paragraph after the labels because the must and should rule refers to them: a false must or should costs a round per delegate, and a concrete impact lets the author judge a finding at once. Most important first lets the author act on the top findings while other delegates run.
  - _Why:_ requiring support for must and should findings, and making a bare standards violation could, keeps the loop from running on guesses or style rules. A pre-existing defect stays visible, so a serious existing bug a delegate notices reaches the user, but as could it cannot start a round; the subject owns a defect it exposes, worsens or sets out to fix, so those are labelled normally.
  - _Why:_ listing each earlier id as resolved or open, with the label of an open one, lets the author count what a delegate holds open for the table and lets a delegate relabel a finding, and scoring the whole revised subject keeps scores comparable across rounds.
  - _Why:_ leave out the rest of both influences: Pocock's code-smell baseline (invites speculative refactors and helpers), its per-axis sub-agents and 400-word reply cap (cost; a cap can cut real findings), and code-review-and-quality's change-size limits, dependency and dead-code reviews (ordinary findings cover them), mutation checks (edit files), clean working tree (council reviews untracked files), required cleanup and regression tests on every fix (conflict with the scope-creep guard and verification-proof rule), its labels and verdict (duplicate the labels and stop rule), and its order for settling disputes (meant for style disputes; the Standards field already names what counts).
  - _Why:_ checking the base and diff first fails a bad ref once, not inside three costly delegates. This follows Matt Pocock's [code-review](https://github.com/mattpocock/skills/blob/main/skills/engineering/code-review/SKILL.md). The check stays outside the brief because only the author runs it.
  - _Why:_ one brief for every council, not only code review, because a council serves review and exploring ideas alike, and a single brief and reply format give every council the same stop rule and table. Writing the brief out, rather than listing what to give delegates, keeps each round's request identical across model families.
  - _Why:_ must, should and could rather than sol-loop's blocker, should and nit: three modal verbs read as one scale that models know from MoSCoW and RFC 2119, where should means fix unless there is a good reason not to, as this loop treats it. "Could" covers rare paths and small costs, which "nit" undersells as style.
  - _Why:_ general definitions with the code case in parentheses, rather than code-only ones, so a plan or design review uses the same labels. The code cases, file:line locations and the code-health score stay so a code reviewer cannot promote a maintainability preference to should and hold the loop open.
  - _Why:_ a score from -1 to 1 rather than out of 10, because unanchored ten-point scores read like school grades: reviews bunch at 7 to 9 and anything under 6 reads as a failure. The sign gives zero a meaning, no net change, which is this skill's own calibration; scoring code on overall code health follows Addy Osmani's [code-review-and-quality](https://github.com/addyosmani/agent-skills/blob/main/skills/code-review-and-quality/SKILL.md), which, following Google, approves a change only when the change definitely improves code health. Steps of 0.25 give nine labelled points, as fine as delegates from different families grade consistently; steps of 0.1 would be a ten-point scale renamed.
  - _Why:_ every council asks for a score, not only code reviews or `council N`, because the score measures the net value of what is being adopted, which the findings, a list of what is wrong, do not. With no chosen option there is nothing being adopted, and per-option scores would complicate the reply format and the table. Brainstormed suggestions labelled could end the loop after one round under the stop rule, so brainstorming needs no separate path.
  - _Why:_ `council N` keeps upstream's target but on the brief's own scale, so `council 0.75` asks every delegate to reach +0.75. An invalid N is asked about before any delegate starts, because converting upstream's ten-point habit, such as `council 8`, or rounding `council 0.8` would silently change the user's threshold. A subject without a proposal cannot be scored, so the target is announced as not applying rather than holding the loop open.
  - _Why:_ a fixed reply format lets the author count findings by label for the table and track ids across rounds.
  - _Why:_ the test guidance moves into the brief because delegates, not the author, act on it. It keeps "exotic edges" and "new" tests from earlier upstream versions, so a delegate neither asks for tests on rare edges nor flags tests the change did not add.
  - _Why:_ one skill keeps the brief, reply format and stop rule common to every council. Revisit a split if code review needs its own invocation, or develops a distinct review process that the shared brief can no longer express clearly, such as its own standing checklist, evidence-gathering procedure or reply format. Before giving code review its own trigger, settle which requests justify starting costly cross-family reviews, and avoid colliding with an installed `code-review` skill.
- In `## Running rounds`, replace the first bullet with: "Verify each delegate's findings against the subject as results arrive and decide what to fix while the other delegates run, but do not edit files while a delegate still reviews the same checkout. If the user's instructions mark a delegate as non-blocking, do not wait for it; treat a late result as feedback and do not record it in the table."
  - _Why:_ every council has a subject, which is code only for a code review; the word matches the brief's Subject field. Deciding what to fix while the others run uses the wait.
  - _Why:_ "while a delegate still reviews the same checkout" rather than upstream's "until all delegates finish the round": it protects the files a delegate reads without blocking edits it cannot see.
  - _Why:_ the non-blocking rule, kept from earlier upstream versions, lets the user's instructions keep a slow family from holding up every round, and keeps its late result out of the table, whose rounds it did not take part in.
- Replace upstream's "Fix real bugs and run fresh rounds until every delegate hits `N/10` (or is satisfied)." with these bullets:
  - "Fix the findings you agree with and run fresh rounds until every delegate is satisfied, or until a round limit the user's instructions set. Each full review pass counts as one round, including a fresh review after fixes."
  - "A delegate is satisfied when none of its must or should findings is still open, other than disputed ones it held after seeing your evidence. Its score does not decide unless the user set a target: then its latest score must also reach N, and a delegate that gives no score has not reached it."
  - "Fixes to could findings, comments, docs or formatting, and deleting redundant tests, need no fresh review."
  - "If you disagree with a must or should finding, send it back once in the next round with your evidence. If the delegate still holds it open, leave it for the user rather than another round. When you drop an option, its findings close."
  - "If a delegate falls short only of the target and no justified fix within scope remains, stop rather than rescore unchanged work."
  - _Why:_ "the findings you agree with" rather than "real bugs", because a council on a plan has findings but no bugs.
  - _Why:_ no default round limit, as upstream has none: the user starts a council only by asking, and [Review Code](review-code.md) is the bounded, single-reviewer path. The user's instructions can still set a limit. Stopping on a stalled target, on a held dispute, and on a growing change, below, replaces the limit's job of ending a loop that cannot converge.
  - _Why:_ the round definition keeps the `Rounds:` count and any user limit unambiguous.
  - _Why:_ upstream never defines satisfied. With three delegates, one often raises something each round, so the severity labels, not a delegate's overall verdict, decide: a delegate that wants changes only for could findings does not start another round. No verdict is requested, since it would not decide anything.
  - _Why:_ without a target the score stays a report, matching upstream's ban on chasing a higher score. With one, the delegate must meet both conditions, because a positive net effect can coexist with a real bug, and a low target must never waive it. A missing score counts as short, so a delegate cannot meet a target by leaving the score out.
  - _Why:_ skipping a fresh review for could, comment, doc or formatting fixes and for deleting redundant tests, and narrowing later rounds to new changes and open findings by id, follow sol-loop. A council pays for each round once per delegate, so narrowing saves more here. An unmet target still forces another round on its own.
  - _Why:_ sending a disputed finding back once with evidence lets a delegate withdraw it; one that holds it after seeing the evidence will not be persuaded by another round across every delegate, so the user decides. Closing findings against a dropped option stops them from blocking an option no longer proposed.
  - _Why:_ a small, sound change can honestly score below the target; rescoring unchanged work only invites score shopping.
- In the scope-creep bullet, replace "nits" with "could findings" and "the PR size starts to grow meaningfully from review changes" with "the change starts to grow meaningfully from review fixes".
  - _Why:_ it names the optional tier by its label, and a council also reviews branches, working trees and plans with no PR.
- After the scope-creep bullet, add: "When the loop stops, show each held dispute with both sides in two or three lines and let the user decide. If it stops before every delegate is satisfied, also list any fixes made after the last review as not re-reviewed and name each delegate still short of a target."
  - _Why:_ each held dispute is the user's call, and a delegate holding only disputes counts as satisfied, so disputes are shown however the loop stops.
  - _Why:_ the loop can also stop early on a user limit, a stalled target or a growing change; fixes made after the last review were never checked, so the user should know before relying on them.
- In `## Reporting`, replace "Report all results in the thread. If a PR is open, edit the PR description (do not post a comment) to place this table before the final attribution line:" with "Report all results in the thread, with the useful findings, disagreements, and recommended next steps. If the work ends in a pull request, place this table in its description before the final attribution line; if the PR is open, edit the description (do not post a comment):"
  - _Why:_ naming what the thread report holds keeps the summary earlier upstream versions asked for.
  - _Why:_ any council, including one on a design, can explain the decisions behind a PR opened after it, not only one already open.
- In the `## Council review` example, add a `Reviewed:` line after `Rounds:`, show each cell as the delegate's findings by label, then its signed score, such as `0 must, 1 should, 3 could (+0.5)`, and add after the example: "Name what was reviewed. If the user set a target, add `Target: <signed N>` after `Rounds:`. In each cell, count by label the findings the delegate had open in that round, earlier ones it marked open plus new ones, before your fixes, then give its score with its sign."
  - _Why:_ the counts are what end the loop, so a PR reader sees why a delegate was or was not satisfied; the score follows as the delegate's overall view.
  - _Why:_ counting what each delegate's own reply holds open, before fixes, is unambiguous; counts after fixes would mix in the author's judgment.
  - _Why:_ the `Reviewed:` line says whether the council was on code or a design, and the `Target:` line shows why a round ran with no must or should finding open.

### Inherited behavior to preserve

- Address PR comments, fix known issues and run checks before the audit, skipping fixes to code being replaced.
- Run read-only delegates in parallel, verify their findings as results arrive, and keep known fixes out of the files a delegate still reads.
- Keep upstream's test guidance for code-review delegates, inside the brief.
- Run fresh rounds until every delegate is satisfied, or reaches the target of `council N`.
- Fight scope creep: never add tests or helpers solely for optional findings or a higher score, and stop to check with the user when review fixes grow the change meaningfully.
- Report all results in the thread, and put the `## Council review` table in the PR description before the final attribution line, editing an open PR's description rather than posting a comment, and writing `no score` rather than inventing one.

### Diff

Compared with [upstream commit `b4260d887cf2`](https://github.com/t3dotgg/tstack/commit/b4260d887cf22bd26617cdf86847138577d46414). Minus lines are upstream; plus lines are local. The sections above define intended behavior; this snapshot records the implementation and is refreshed during syncing.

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
@@ -8,39 +8,143 @@
 Before auditing, address outstanding PR comments, fix known issues, and run
 checks (skip fixes to code being replaced).
 
-Run three read-only delegates in parallel (one flagship model from each of
-three different providers at high reasoning effort, such as Claude Opus, GPT
-Sol, and Gemini Pro, or whichever models the user names).
+Run read-only delegates in parallel to help with the user's request, usually
+for review or feedback. Seat one strong model from each of up to three model
+families, such as Claude, GPT and Gemini. If the user's instructions name
+council members, use those, with the account, model and effort they name.
+Otherwise pick the most capable model available from each family at high
+reasoning effort.
 
-For code reviews or `council N`, ask each delegate for a score out of 10. Tell
-them to flag low-value or redundant tests and not deduct points for missing
-permanent tests on narrow fixes or UI polish when proof is provided.
+Run with every family you can reach, even one. If a family has no reachable
+model, or a named member is unavailable, report it, quoting the exact error
+message, if there was one, without its stack trace. Leave its seat empty
+rather than giving it to another model from a family already seated.
+
+For a code review, the change spans its merge base with the default branch,
+or the base the user names, through the working tree, untracked files
+included. Confirm the base resolves and the diff is not empty before starting
+any delegate.
+
+For `council N`, N is a target score on the brief's scale, from -1 to 1 in
+steps of 0.25. If N is outside that range or off its steps, ask the user
+before starting any delegate. If several options are compared and none is
+chosen yet, or there is no proposal, say at the start that the target does
+not apply.
+
+Give every delegate the same brief, with each field filled in:
+
+```text
+Request: <what the user asked for>
+Subject: <for code: the diff command and `git status --short` output;
+otherwise: the plan, the proposal, or the options being compared>
+Intent: <what the change or proposal is for>
+Standards: <documents you know the subject must follow, such as AGENTS.md,
+or none>
+Out of scope: <what not to review>
+Checks run: <the checks you ran and their results, or none>
+
+Keep your work read-only.
+
+Check the subject against its intent for missing or partial requirements,
+behavior nobody asked for, and wrong behavior. For code, cover correctness,
+readability, architecture, security and performance, where relevant. A
+finding against a standard names the rule it breaks.
+
+Label each finding:
+- must: the proposal fails its goal (for code: the intended case is wrong)
+- should: a real problem people will hit (for code: a real bug callers will hit)
+- could: everything else
+
+Before reporting a finding, verify it against the evidence available (for
+code: the callers, guards and tests that reach it), and drop it if it does not
+hold. Must and should findings need concrete support; report a concern you
+could not verify as could and say so. Zero findings is a valid result. State
+the concrete impact, quantifying it when evidence permits. Breaking a
+documented standard is could unless it also meets must or should. Label a
+defect the subject did not introduce could and start its claim with
+`pre-existing:`, unless the subject exposes it, makes it worse, or sets out to
+fix it.
+
+Score the net effect of adopting the proposal on its goal (for code: on overall
+code health) from -1 to 1 in steps of 0.25: 1 greatly improves it, 0.5
+improves it, 0 leaves it no better or worse, -0.5 harms it, -1 greatly harms
+it. If several options are compared and none is chosen yet, or there is no
+proposal, write `SCORE: no score` and label each suggestion could.
+
+For code, do not raise findings or lower the score for missing permanent tests
+on narrow fixes, UI polish, or exotic edges when the author provides
+verification proof, and flag low-value or redundant new tests in the diff.
+
+Reply in this format, most important finding first:
+SCORE: <signed score, or no score>
+<id> <must|should|could> <location> - <claim> - <suggested fix>
+The location is file:line for code; otherwise the section or option.
+```
+
+For later rounds, add to the brief:
+
+```text
+Round <n>: review only the changes since round <n-1> and the findings still
+open, but score the whole revised subject. After the SCORE line, write one
+line per earlier finding, `<id> resolved` or `<id> open <label>`, then any new
+findings. Findings against the dropped options <options, or none> are
+resolved. Disputed findings, with the author's evidence: <ids and evidence,
+or none>.
+```
 
 ## Running rounds
 
-- Verify each delegate's findings against the code as results arrive, but do
-  not edit files until all delegates finish the round.
-- Fix real bugs and run fresh rounds until every delegate hits `N/10` (or is
-  satisfied).
-- Fight scope creep: never add tests or helpers just to chase nits or higher
-  scores. If the PR size starts to grow meaningfully from review changes, stop
-  immediately and check with the user.
+- Verify each delegate's findings against the subject as results arrive and
+  decide what to fix while the other delegates run, but do not edit files
+  while a delegate still reviews the same checkout. If the user's
+  instructions mark a delegate as non-blocking, do not wait for it; treat a
+  late result as feedback and do not record it in the table.
+- Fix the findings you agree with and run fresh rounds until every delegate
+  is satisfied, or until a round limit the user's instructions set. Each full
+  review pass counts as one round, including a fresh review after fixes.
+- A delegate is satisfied when none of its must or should findings is still
+  open, other than disputed ones it held after seeing your evidence. Its
+  score does not decide unless the user set a target: then its latest score
+  must also reach N, and a delegate that gives no score has not reached it.
+- Fixes to could findings, comments, docs or formatting, and deleting
+  redundant tests, need no fresh review.
+- If you disagree with a must or should finding, send it back once in the
+  next round with your evidence. If the delegate still holds it open, leave
+  it for the user rather than another round. When you drop an option, its
+  findings close.
+- If a delegate falls short only of the target and no justified fix within
+  scope remains, stop rather than rescore unchanged work.
+- Fight scope creep: never add tests or helpers just to chase could findings
+  or higher scores. If the change starts to grow meaningfully from review
+  fixes, stop immediately and check with the user.
+- When the loop stops, show each held dispute with both sides in two or three
+  lines and let the user decide. If it stops before every delegate is
+  satisfied, also list any fixes made after the last review as not
+  re-reviewed and name each delegate still short of a target.
 
 ## Reporting
 
-Report all results in the thread. If a PR is open, edit the PR description (do
-not post a comment) to place this table before the final attribution line:
+Report all results in the thread, with the useful findings, disagreements,
+and recommended next steps. If the work ends in a pull request, place this
+table in its description before the final attribution line; if the PR is
+open, edit the description (do not post a comment):
 
 ```markdown
 ## Council review
 
 Rounds: 2
+Reviewed: the diff from `main`
 
 | Delegate | Round 1 | Round 2 |
 | --- | --- | --- |
-| Claude Opus | 7/10 | 9/10 |
-| GPT Sol | 8/10 | 10/10 |
-| Gemini Pro | 7/10 | 9/10 |
+| Claude Opus | 1 must, 2 should, 1 could (-0.25) | 0 must, 0 should, 1 could (+0.75) |
+| GPT Sol | 0 must, 1 should, 2 could (+0.25) | 0 must, 0 should, 0 could (+1) |
+| Gemini Pro | 0 must, 2 should, 0 could (+0.5) | 0 must, 0 should, 1 could (+0.75) |
 ```
 
+Name what was reviewed. If the user set a target, add `Target: <signed N>`
+after `Rounds:`. In each cell, count by label the findings the delegate had
+open in that round, earlier ones it marked open plus new ones, before your
+fixes, then give its score with its sign.
+
 Write `no score` if a delegate omits one; never invent a score.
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
