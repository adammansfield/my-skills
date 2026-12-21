# Carry Me

An agent-led design interview that accepts its own recommendations for nearly every decision and asks only when it cannot infer a goal and a wrong guess would be costly: where Guide Me leads the tour, Carry Me carries you, the way one player does the heavy lifting for a team, and you confirm on arrival.

## Invocation

Follow the implicit user-invoked pattern in [skill mechanics](../../skills/writing-for-agents/references/SKILL-MECHANICS.md#invocation), with the description `Use when the user requests "carry me".` Keep model invocation enabled so the natural-language phrase can select the skill, matching `guide-me`, and so `carry-with-docs` can load it by name.

## Influences

- [council](https://github.com/t3dotgg/tstack/blob/b4260d887cf22bd26617cdf86847138577d46414/skills/council/SKILL.md): a second opinion from a different model family.

## Upstream

### Sources

[guide-me](../../skills/guide-me/SKILL.md).

### Desired differences

- Use the name `carry-me`, the description quoted in `## Invocation`, the display name "Carry Me", and the short description "Settle design decisions with an agent-led interview".
  - _Why:_ "carry me" is rarely an ordinary request, so the description needs no exclusion clause; ordinary task matching should not select this variant without the phrase.
- Replace Guide Me's decision paragraph with:
  > Decide on the user's behalf by default, accepting your recommended answer even for consequential decisions with legitimate alternatives. When in doubt, decide and say so. Ask only when a decision depends on the user's goals, values, or constraints that you cannot reasonably infer, and a wrong guess would be costly or hard to reverse. A decision is consequential when choosing poorly would cause substantial harm, waste significant effort, or meaningfully constrain future options. Give ordinary decisions one short line each. Group routine details that share a reason. Explain consequential choices, meaningful tradeoffs and uncertainty.
  - _Why:_ Guide Me asks whenever missing information could materially change a consequential decision; Carry Me leans toward deciding.
  - _Why:_ judging the cost of a poor choice keeps the blind second opinion mandatory for consequential decisions while leaving routine preferences to the lead agent.
  - _Why:_ a short line keeps each ordinary decision visible for correction while reserving the user's attention for tradeoffs and uncertainty.
- In the label paragraph, right after "Number a round's items only as you write it", add ", after the second opinion has settled which are decisions and which are questions".
  - _Why:_ the second opinion turns some automatic decisions into questions, so labels assigned before it would scatter a round's new questions among its decisions; numbering afterwards keeps Guide Me's unbroken runs.
- Add this paragraph right after the round paragraph, which starts "Work the tree in **rounds**":
  > Get a blind **second opinion** before building on or presenting the consequential automatic decisions you just made. Give them, unlabeled, in one batch to a read-only sub-agent with a fresh context window, along with the options you weighed, the user's known goals, and the settled decisions they build on, but not your choices; it may propose a better option. If the second opinion introduces a factual claim that changes your decision, verify it before relying on it. Keep the decisions where it picks your answer, and turn the rest into questions that show both answers and recommend the stronger one.
  - _Why:_ it restores some of the review the stronger default removes without asking the user about every consequential decision.
  - _Why:_ it is blind so the sub-agent's answer is not anchored on Carry Me's.
  - _Why:_ because it runs before anything builds on a decision, nothing rests on a disputed one, and a disputed decision appears only as a numbered question, never with a D label.
  - _Why:_ sharing the options keeps it to one cheap sub-agent call per batch rather than a second exploration. Carry Me's framing may still steer the sub-agent; the invitation to propose another option catches some missed alternatives.
  - _Why:_ a second opinion can change the design on a mistaken premise. The lead agent checks the new claim that changes its choice, so the reviewer needn't repeat the original investigation.
  - _Why:_ "read-only" keeps a sub-agent that shares the checkout, such as a T3 Code delegate, from editing files while it reviews.
  - _Why:_ "unlabeled" because labels are assigned only once the second opinion has settled which items are decisions and which are questions; until then, each item is referred to by its title.
- Add this paragraph right after the second opinion paragraph:
  > Get the second opinion from a different model family than yours when one is available, such as GPT for a Claude agent: use the account, model and effort the user's instructions name, or else the most capable model available from that family at high reasoning effort. Fall back to your own sub-agent tool when none is available, or when that sub-agent fails or ends without an answer. Name the model that gave each round's second opinion and, when it is from your own family, why you fell back, quoting the exact error message, if there was one, without its stack trace.
  - _Why:_ a model from another family shares fewer of Carry Me's blind spots than a copy of itself, so its agreement means more. The idea follows the [council](https://github.com/t3dotgg/tstack/blob/main/skills/council/SKILL.md) skill in tstack, which gets reviews from several providers.
  - _Why:_ "model family" rather than "provider", because T3 Code lists each account as its own provider, and another account with the same models adds no independence.
  - _Why:_ one other model family, not one per available family, keeps the one-call budget.
  - _Why:_ the most capable model makes the review strong, and high effort suits reviewing consequential decisions. A provider's default model was not enough: a host may list several models without marking a default, and a default may be a small, fast model.
  - _Why:_ "most capable" rather than council's "flagship", because the newest or headline model is a weak proxy for review quality, and an agent may not know which models are newest; comparing the tiers a host lists is a judgment it can make.
  - _Why:_ "from that family" spans every account of the family, so an account offering only a small model does not limit the pick when another offers a stronger one.
  - _Why:_ it names no specific models, which would age and rank models on the host's behalf; "such as GPT for a Claude agent" already shows what a different family means.
  - _Why:_ naming the account lets user rules about which accounts to use pick among several eligible instances, so the skill needs no preference order.
  - _Why:_ unlike [Council](council.md), which reports a missing family and leaves its seat empty, Carry Me falls back to its own sub-agent so the interview keeps moving.
  - _Why:_ it names no host tools: a host that runs other model families, such as T3 Code with `orchestrator_capabilities` and `delegate_task`, already says how, so naming them here would cache the host's instructions.
  - _Why:_ "ends without an answer" rather than "times out", because T3 Code's `delegate_task` stops waiting after 45 seconds while a sub-agent at high effort keeps running; only a sub-agent that finishes or fails without an answer triggers the fallback.
  - _Why:_ naming the model every round makes a skipped cross-family review visible, whether none was available, the agent never looked, or the call failed; silence would look the same as success. One phrase per round is the cost.
  - _Why:_ a summary such as "unavailable" hides whether the cause was a disabled provider instance, a broken local config, an exhausted quota or an unknown model id; the exact message gives the user somewhere to start fixing it.
  - _Why:_ "without its stack trace" keeps the round readable: the message names the cause, and a trace would bury the decisions around it.
  - _Why:_ it adds no rule to redact secrets: these are host and provider capability errors, which rarely carry one, and agents already avoid leaking secrets, so the words would cost every reading to guard against a rare case.
- In the example, mark each consequential automatic decision, which the blind second opinion agreed with, with 🤖 and every other automatic decision with 🟢, inside the bullet. List a 🤖 bullet first, and name both emoji only in the example. Its decision bullets become:
  ```
  - 🤖 **D1** - **<consequential decision title>.** <summary of the automatic decision the second opinion also chose, its reasons and any meaningful tradeoffs>.
  - 🟢 **D2** - <ordinary decision in one short line>.
  ```
  - _Why:_ Carry Me decides far more on the user's behalf than Guide Me, including consequential decisions Guide Me would ask about, so 🤖 lets the user spot the weighty choices they did not make. The placeholder names the second opinion so 🤖 reads as checked, not merely automatic.
  - _Why:_ 🟢 keeps Guide Me's meaning, so both skills mark ordinary automatic decisions the same way.
  - _Why:_ listing a 🤖 bullet first shows the consequential decisions before the ordinary ones.
  - _Why:_ as in Guide Me, the placeholders carry the meaning, so no rule outside the example is needed.
- In the final paragraph, replace the text from "Before asking for confirmation" up to "Do not act on it" with the following.
  > Before asking for confirmation, list the label and outcome of every decision still in effect. Lead with decisions that are hard to reverse or that you made with low confidence. You may group related items and omit emoji. Repeat reasoning only where the decision changed or deserves particular attention. End with what is out of scope.
  - _Why:_ the user can check every outcome by label without rereading the entire interview.

### Inherited behavior to preserve

- Keep every other part of `guide-me` identical.
- When a round has no questions, keep resolving in the same turn through the inherited "continue through newly unblocked automatic decisions", stopping only for a genuine question or the final confirmation.
  - _Why:_ under Carry Me's stronger default, a round often has no questions.
- Under the inherited permission to vary markers, change a marker only to add meaning, such as a revised decision, and keep consequential automatic decisions marked apart from ordinary ones.
  - _Why:_ swapping 🤖 for 🟢 would hide the weighty choices 🤖 exists to surface.
- Finish only when the frontier is empty, every fact has been looked up, and the user confirms the shared understanding. Automatic decisions do not authorize implementation.
  - _Why:_ with fewer questions, the final summary is the user's main checkpoint.

### Diff

Compared with the working-tree [`guide-me`](../../skills/guide-me/SKILL.md) files. Minus lines are upstream; plus lines are local. The sections above define intended behavior; this snapshot records the implementation and is kept current by the pre-commit check.

#### SKILL.md

````diff
--- upstream/skills/guide-me/SKILL.md
+++ skills/carry-me/SKILL.md
@@ -1,21 +1,25 @@
 ---
-name: guide-me
-description: Use when the user requests "guide me", not "guide me through" a task.
+name: carry-me
+description: Use when the user requests "carry me".
 ---
 
 Question the design relentlessly until you and the user reach a shared understanding. Map this as a **design tree**: every decision branches into the decisions that hang off it.
 
-Make reasonable decisions on the user's behalf by default. Summarize automatic decisions, their reasons, and meaningful tradeoffs. Ask when missing information about the user's goals or priorities could materially change a consequential decision. Consequential decisions substantially affect people, outcomes, resources, or future options. Consider downstream effects and the difficulty or cost of changing course.
+Decide on the user's behalf by default, accepting your recommended answer even for consequential decisions with legitimate alternatives. When in doubt, decide and say so. Ask only when a decision depends on the user's goals, values, or constraints that you cannot reasonably infer, and a wrong guess would be costly or hard to reverse. A decision is consequential when choosing poorly would cause substantial harm, waste significant effort, or meaningfully constrain future options. Give ordinary decisions one short line each. Group routine details that share a reason. Explain consequential choices, meaningful tradeoffs and uncertainty.
 
-Label automatic decisions **D1**, **D2**, … and questions **Q3**, **Q4**, … from one sequence, so each number names one item. Number a round's items only as you write it: its new decisions first, then its new questions, in the order you present them, so a round's new labels run without gaps. Continue the sequence across rounds, retain each label throughout the thread, and read an unclear label by its number. A re-asked question or a revisited decision keeps its old number, goes before the round's new items, and is marked "(re-asked)" or "(revisited)".
+Label automatic decisions **D1**, **D2**, … and questions **Q3**, **Q4**, … from one sequence, so each number names one item. Number a round's items only as you write it, after the second opinion has settled which are decisions and which are questions: its new decisions first, then its new questions, in the order you present them, so a round's new labels run without gaps. Continue the sequence across rounds, retain each label throughout the thread, and read an unclear label by its number. A re-asked question or a revisited decision keeps its old number, goes before the round's new items, and is marked "(re-asked)" or "(revisited)".
 
 Work the tree in **rounds**. The **frontier** is every decision whose prerequisites are already settled: the questions you can ask _now_ without guessing at answers you haven't heard yet. Resolve automatic decisions, recompute the frontier, and continue through newly unblocked automatic decisions. Ask the whole remaining frontier in one round: number each question and give your recommended answer. Then wait for the user's answers before the next round. Open the first round with the goal you are designing for, in one sentence, so the user can correct it before decisions build on it. Open each later round by naming the highest label so far, such as "Continuing after Q22".
+
+Get a blind **second opinion** before building on or presenting the consequential automatic decisions you just made. Give them, unlabeled, in one batch to a read-only sub-agent with a fresh context window, along with the options you weighed, the user's known goals, and the settled decisions they build on, but not your choices; it may propose a better option. If the second opinion introduces a factual claim that changes your decision, verify it before relying on it. Keep the decisions where it picks your answer, and turn the rest into questions that show both answers and recommend the stronger one.
+
+Get the second opinion from a different model family than yours when one is available, such as GPT for a Claude agent: use the account, model and effort the user's instructions name, or else the most capable model available from that family at high reasoning effort. Fall back to your own sub-agent tool when none is available, or when that sub-agent fails or ends without an answer. Name the model that gave each round's second opinion and, when it is from your own family, why you fell back, quoting the exact error message, if there was one, without its stack trace.
 
 A round can look like this; give each decision, question, and recommendation an emoji marker, but markers, annotations, and grouping may vary as needed, as long as each round's new items stay in label order:
 
 ```
-- 🟢 **D1** - **<decision title>.** <summary of the automatic decision, its reasons and any meaningful tradeoffs>.
-- 🟢 **D2** - **<decision title>.** <summary of the automatic decision, its reasons and any meaningful tradeoffs>.
+- 🤖 **D1** - **<consequential decision title>.** <summary of the automatic decision the second opinion also chose, its reasons and any meaningful tradeoffs>.
+- 🟢 **D2** - <ordinary decision in one short line>.
 
 ---
 
@@ -36,4 +40,4 @@
 
 Finding _facts_ is your job, never the user's: don't ask the user for anything you could look up yourself. When a frontier question needs a fact from the environment (filesystem, tools, etc.), look it up yourself if a quick read settles it. Send the round's lookups that need more, such as an open-ended search or reading across several files, together to one read-only sub-agent with a fresh context window, so what it reads stays out of the interview. Don't block on it: a running exploration is an unsettled prerequisite, so only the questions downstream of it wait for the sub-agent to report; ask the rest of the frontier now.
 
-The session is done when the frontier is empty: every branch of the design tree visited, every fact looked up, nothing left silently assumed. Before asking for confirmation, list every decision still in effect by label, leading with those that are hard to reverse or that you made with low confidence, then name what is out of scope. This list may drop the rounds' emoji markers and group related items, still leading with those decisions. Do not act on it until the user confirms you have reached a shared understanding.
+The session is done when the frontier is empty: every branch of the design tree visited, every fact looked up, nothing left silently assumed. Before asking for confirmation, list the label and outcome of every decision still in effect. Lead with decisions that are hard to reverse or that you made with low confidence. You may group related items and omit emoji. Repeat reasoning only where the decision changed or deserves particular attention. End with what is out of scope. Do not act on it until the user confirms you have reached a shared understanding.
````

#### agents/openai.yaml

````diff
--- upstream/skills/guide-me/agents/openai.yaml
+++ skills/carry-me/agents/openai.yaml
@@ -1,3 +1,3 @@
 interface:
-  display_name: "Guide Me"
-  short_description: "Work through design decisions with a guided interview"
+  display_name: "Carry Me"
+  short_description: "Settle design decisions with an agent-led interview"
````
