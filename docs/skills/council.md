# Council

Review or feedback from one strong model in each of up to three model families, repeated after fixes until they are satisfied or three rounds have run, so a change or idea is checked by models that share few of its author's blind spots.

## Invocation

Follow the implicit user-invoked pattern in `AGENTS.md`, with the description `Use when the user requests "council".` Keep model invocation enabled so the natural-language phrase can select the skill. The description carries no broader "review" trigger: a council starts up to three costly delegates, so the model reaches it only when asked.

## Influences

- [sol-loop](https://github.com/t3dotgg/tstack/blob/1b7c50ecfdd85154180fa0282a75a7f635ea451e/skills/sol-loop/SKILL.md): the code-review scope, the three severity tiers, the three-round budget, and narrowing later rounds to new changes and open findings.
- [code-review](https://github.com/mattpocock/skills/blob/7dd7987c1ed67ba8703b93955830fc755546ec21/skills/engineering/code-review/SKILL.md): checking the base and diff before starting any reviewer, and, from its Spec and Standards axes, checking the subject against its intent and against named standards.
- [code-review-and-quality](https://github.com/addyosmani/agent-skills/blob/57d90c8b288b6d87787e6451f24af6e095ef4488/skills/code-review-and-quality/SKILL.md): scoring code on overall code health, the five review dimensions, verifying findings before reporting them, accepting zero findings, ordering findings by importance, stating concrete impact, and keeping pre-existing defects apart.

## Upstream

### Sources

[council](https://github.com/t3dotgg/tstack/blob/main/skills/council/SKILL.md).

### Desired differences

- Use the description quoted in `## Invocation`, the display name "Council", and the short description "Get review or feedback from models in up to three families". Upstream ships no `agents/openai.yaml`, so its Diff records the whole file as added.
  - _Why:_ the description follows this repository's implicit user-invoked pattern; upstream's "Trigger this if the user says 'council'." names the same phrase.
- Replace "Bring in three delegates" with "Bring in delegates", and replace upstream's provider and flagship sentences with: "Seat one strong model from each of up to three model families, such as Claude, GPT and Gemini. If the user's instructions name council members, use those, with the account, model and effort they name. Otherwise pick the most capable model available from each family at high reasoning effort."
  - _Why:_ the limit of three appears once, on the seats, where it applies.
  - _Why:_ "Seat" rather than upstream's "Use", so an unreachable family reads as an empty seat in the next paragraph.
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
- In the paragraph on acting as results arrive, replace "check its findings against the code" with "check its findings against the subject".
  - _Why:_ every council has a subject, which is code only for a code review; the word matches the brief's Subject field.
- Replace "For a code review, ask each delegate for a score out of 10." and upstream's test-guidance sentence with a code-review scope paragraph, a brief for every delegate, and a later-round add-on:
  > For a code review, the change spans its merge base with the default branch, or the base the user names, through the working tree, untracked files included. Confirm the base resolves and the diff is not empty before starting any delegate.

  The brief, in a `text` fence after "Give every delegate the same brief, with each field filled in:", has these parts:
  - Fields: Request; Subject ("for code: the diff command and `git status --short` output; otherwise: the plan, the proposal, or the options being compared"); Intent; Standards ("documents you know the subject must follow, such as AGENTS.md, or none"); Out of scope; Checks run.
  - "Keep your work read-only."
  - "Check the subject against its intent for missing or partial requirements, behavior nobody asked for, and wrong behavior. For code, cover correctness, readability, architecture, security and performance, where relevant. A finding against a standard names the rule it breaks."
  - The labels: "must: the proposal fails its goal (for code: the intended case is wrong)", "should: a real problem people will hit (for code: a real bug callers will hit)", "could: everything else".
  - One paragraph after the labels: "Before reporting a finding, verify it against the evidence available (for code: the callers, guards and tests that reach it), and drop it if it does not hold. Must and should findings need concrete support; report a concern you could not verify as could and say so. Zero findings is a valid result. State the concrete impact, quantifying it when evidence permits. Breaking a documented standard is could unless it also meets must or should. Label a defect the subject did not introduce could and start its claim with `pre-existing:`, unless the subject exposes it, makes it worse, or sets out to fix it."
  - The score: "the net effect of adopting the proposal on its goal (for code: on overall code health) from -1 to 1 in steps of 0.25: 1 greatly improves it, 0.5 improves it, 0 leaves it no better or worse, -0.5 harms it, -1 greatly harms it." Then: "If several options are compared and none is chosen yet, or there is no proposal, write `SCORE: no score` and label each suggestion could."
  - Upstream's test guidance, prefixed "For code," with "deduct points" replaced by "raise findings or lower the score".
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
  - _Why:_ one brief for every council, not only code review, because upstream serves review and exploring ideas alike, and a single brief and reply format give every council the same stop rule and table. Writing the brief out, rather than listing what to give delegates, keeps each round's request identical across model families.
  - _Why:_ must, should and could rather than sol-loop's blocker, should and nit: three modal verbs read as one scale that models know from MoSCoW and RFC 2119, where should means fix unless there is a good reason not to, as this loop treats it. "Could" covers rare paths and small costs, which "nit" undersells as style.
  - _Why:_ general definitions with the code case in parentheses, rather than code-only ones, so a plan or design review uses the same labels. The code cases, file:line locations and the code-health score stay so a code reviewer cannot promote a maintainability preference to should and hold the loop open.
  - _Why:_ a score from -1 to 1 rather than out of 10, because unanchored ten-point scores read like school grades: reviews bunch at 7 to 9 and anything under 6 reads as a failure. The sign gives zero a meaning, no net change, which is this skill's own calibration; scoring code on overall code health follows Addy Osmani's [code-review-and-quality](https://github.com/addyosmani/agent-skills/blob/main/skills/code-review-and-quality/SKILL.md), which, following Google, approves a change only when the change definitely improves code health. Steps of 0.25 give nine labelled points, as fine as delegates from different families grade consistently; steps of 0.1 would be a ten-point scale renamed.
  - _Why:_ the score measures the net value of what is being adopted, which the findings, a list of what is wrong, do not. With no chosen option there is nothing being adopted, and per-option scores would complicate the reply format and the table. Brainstormed suggestions labelled could end the loop after one round under the existing stop rule, so brainstorming needs no separate path.
  - _Why:_ a fixed reply format lets the author count findings by label for the table and track ids across rounds.
  - _Why:_ the test guidance moves into the brief because delegates, not the author, act on it.
  - _Why:_ one skill keeps the brief, reply format and stop rule common to every council. Revisit a split if code review needs its own invocation, or develops a distinct review process that the shared brief can no longer express clearly, such as its own standing checklist, evidence-gathering procedure or reply format. Before giving code review its own trigger, settle which requests justify starting costly cross-family reviews, and avoid colliding with an installed `code-review` skill.
- In the `## Council review` example, add a `Reviewed:` line after `Rounds:`, show each cell as the delegate's findings by label, then its signed score, such as `0 must, 1 should, 3 could (+0.5)`, and add after the example: "Name what was reviewed. In each cell, count by label the findings the delegate had open in that round, earlier ones it marked open plus new ones, before your fixes, then give its score with its sign." Replace "do not record its score" with "do not record it in the table". Keep upstream's "If the work ends in a pull request" for every council.
  - _Why:_ the counts are what end the loop, so a PR reader sees why a delegate was or was not satisfied; the score follows as the delegate's overall view.
  - _Why:_ counting what each delegate's own reply holds open, before fixes, is unambiguous; counts after fixes would mix in the author's judgment.
  - _Why:_ any council, including one on a design, can explain the decisions behind a PR, and the `Reviewed:` line says which it was.
- Replace "optional nits" in upstream's scope-creep paragraph with "could findings".
  - _Why:_ it names the optional tier by its label.
- Delete "Give each delegate the request and relevant context. For review or feedback, keep their work read-only.", and begin the next sentence "Collect the delegates' responses" rather than "Collect their responses".
  - _Why:_ the brief carries the request, the context and an unconditional read-only rule, so these sentences would say it twice. "The delegates'" restores the referent the deleted sentence supplied.
- Extend "Continue this process until all delegates are satisfied with the outcome" with ", for at most three rounds unless the user's instructions set another limit", then add: "Each full review pass counts as one round, including a fresh review after fixes. A delegate is satisfied when none of its must or should findings is still open; its score does not decide. Fixes to could findings, comments or docs need no fresh review. If you disagree with a must or should finding, send it back in the next round with your evidence. When you drop an option, its findings close. When the rounds run out, list any fixes made after the last review as not re-reviewed, show each open disagreement with both sides in two or three lines, and let the user decide."
  - _Why:_ the round definition replaces upstream's standalone "Count each full review pass as one round." and "A fresh review after fixes starts a new round.", keeping both statements beside the limit they define instead of separated from it by the table.
  - _Why:_ upstream never defines satisfied or bounds the loop. With three delegates, one often raises something each round, so the severity labels, not a delegate's overall verdict, decide: a delegate that wants changes only for could findings does not start another round. No verdict is requested, since it would not decide anything.
  - _Why:_ the score stays a report, not a stop rule, matching upstream's ban on chasing a higher score; one flow with both a score and a round limit, rather than a mode for each, because they answer different questions.
  - _Why:_ three rounds follows sol-loop's default budget; a dispute that outlasts it is the user's call. The user's instructions can set another limit, such as more rounds for risky work, instead of the skill encoding sol-loop's extension to five rounds for security, data loss or concurrency.
  - _Why:_ skipping a fresh review for could, comment or doc fixes, and narrowing later rounds to new changes and open findings by id, follow sol-loop. A council pays for each round once per delegate, so narrowing saves more here.
  - _Why:_ sending a disputed finding back with evidence lets a delegate withdraw it instead of holding the loop open; closing findings against a dropped option stops them from blocking an option no longer proposed.
  - _Why:_ fixes made after the last review were never checked, so the user should know before relying on them.

### Inherited behavior to preserve

- Fix known issues, address PR comments and run checks before the audit, except for code the user wants to discard.
- Give delegates the request and context through the brief, keep review work read-only, and summarize useful findings, disagreements and next steps.
- Act on each result as it arrives without editing a checkout a delegate still reviews, and treat a non-blocking delegate's late result as feedback.
- Keep upstream's test guidance for code-review delegates, its "Do not…" wording, the round counting, and the `## Council review` table in an open PR's description, writing `no score` rather than inventing one.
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
@@ -10,33 +10,92 @@
 fixes until reviews return. If the user wants to discard the implementation
 and explore new ideas, skip fixes to code being replaced.
 
-Bring in three delegates to help with the user's request, usually for review
-or feedback. Use one strong model from each of three different providers, at
-high reasoning effort. If the user's instructions name council members, use
-those. Otherwise pick the latest flagship model from each provider, for
-example Claude Opus, GPT Sol, and Gemini Pro.
+Bring in delegates to help with the user's request, usually for review or
+feedback. Seat one strong model from each of up to three model families, such
+as Claude, GPT and Gemini. If the user's instructions name council members,
+use those, with the account, model and effort they name. Otherwise pick the
+most capable model available from each family at high reasoning effort.
 
-In T3 Code, use `orchestrator_capabilities` to resolve the models, then
-`delegate_task` to start one delegate per model in parallel. Elsewhere, use
-the harness's subagent tools. If you cannot reach three providers, or a named
-member is unavailable, report it instead of substituting.
+Start one delegate per model in parallel, and run with every family you can
+reach, even one. If a family has no reachable model, or a named member is
+unavailable, report it, quoting the exact error message, if there was one,
+without its stack trace. Leave its seat empty rather than giving it to another
+model from a family already seated.
 
-Give each delegate the request and relevant context. For review or feedback,
-keep their work read-only. Collect their responses and summarize the useful
-findings, disagreements, and recommended next steps.
+Collect the delegates' responses and summarize the useful findings,
+disagreements, and recommended next steps.
 
-Do not wait idle. When a result arrives, check its findings against the code
+Do not wait idle. When a result arrives, check its findings against the subject
 at once and decide what to fix while the other delegates run. Do not edit
 files while a delegate still reviews the same checkout. If the user's
 instructions mark a delegate as non-blocking, do not wait for it; treat a
-late result as feedback and do not record its score.
+late result as feedback and do not record it in the table.
 
-For a code review, ask each delegate for a score out of 10.
-Tell code-review delegates not to deduct points for missing permanent tests on
-narrow fixes, UI polish, or exotic edges when the author provides verification
-proof, and to flag low-value or redundant new tests in the diff.
-Count each full review pass as one round.
-A fresh review after fixes starts a new round.
+For a code review, the change spans its merge base with the default branch,
+or the base the user names, through the working tree, untracked files
+included. Confirm the base resolves and the diff is not empty before starting
+any delegate.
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
 
 If the work ends in a pull request, put the results in the PR description.
 Put this section before the model and harness line at the end:
@@ -45,13 +104,18 @@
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
+
+Name what was reviewed. In each cell, count by label the findings the delegate
+had open in that round, earlier ones it marked open plus new ones, before your
+fixes, then give its score with its sign.
 
 If a delegate gives no score, write `no score`. Do not invent one.
 If the PR is open, edit the description. Do not post a comment for this.
@@ -59,8 +123,16 @@
 
 If you agree with their recommendations, make the changes and request a fresh
 review after. Continue this process until all delegates are satisfied with the
-outcome.
+outcome, for at most three rounds unless the user's instructions set another
+limit. Each full review pass counts as one round, including a fresh review
+after fixes. A delegate is satisfied when none of its must or should findings is
+still open; its score does not decide. Fixes to could findings, comments or
+docs need no fresh review. If you disagree with a must or should finding, send
+it back in the next round with your evidence. When you drop an option, its
+findings close. When the rounds run out, list any fixes made after the last
+review as not re-reviewed, show each open disagreement with both sides in two
+or three lines, and let the user decide.
 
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
