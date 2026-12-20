# Guide Me

A guided design interview that makes reasonable decisions by default and asks when missing goals or priorities could change a consequential choice, working like a tour guide: it handles the route and asks you to choose at the forks that matter.

## Invocation

Follow the implicit user-invoked pattern in [skill mechanics](../../skills/writing-for-agents/references/SKILL-MECHANICS.md#invocation), with the description `Use when the user requests "guide me", not "guide me through" a task.` Keep model invocation enabled so the natural-language phrase, including a spoken "Guide me?" opener, can select the skill, and so `guide-with-docs` can load it by name. The exclusion keeps the common request for step-by-step instructions from starting an interview for users who never meant to invoke it.

## Influences

- [interview-me](https://github.com/addyosmani/agent-skills/blob/6d9652ef3c1d10676d2bd61284e66c86cd3c6b41/skills/interview-me/SKILL.md): stating the goal being designed for before asking anything, and naming what is out of scope in the final restate.

## Upstream

### Sources

[grilling](https://github.com/mattpocock/skills/blob/main/skills/productivity/grilling/SKILL.md).

### Desired differences

- Use the name `guide-me`, the description quoted in `## Invocation`, the display name "Guide Me", and the short description "Work through design decisions with a guided interview".
  - _Why:_ ordinary task matching should not select this variant without the phrase.
- Hold the interview in this skill rather than in a separate workflow skill.
  - _Why:_ upstream splits it into explicit-only `grill-me`, which only calls `grilling`, because its commands may not call other commands. Here `guide-me` stays model-callable, so `guide-with-docs` loads it directly, as `AGENTS.md` allows for skills called by other skills.
- Replace the opening sentence "Interview the user relentlessly until you reach a shared understanding." with "Question the design relentlessly until you and the user reach a shared understanding."
  - _Why:_ questioning stays relentless but targets the design rather than the user; the decision paragraph decides who answers each question. Upstream's "Interview the user" pulls toward asking, against deciding by default.
- Add this decision paragraph right after the opening paragraph:
  > Make reasonable decisions on the user's behalf by default. Summarize automatic decisions, their reasons, and meaningful tradeoffs. Ask when missing information about the user's goals or priorities could materially change a consequential decision. Consequential decisions substantially affect people, outcomes, resources, or future options. Consider downstream effects and the difficulty or cost of changing course.
  - _Why:_ deciding by default is inherent to the workflow, so it needs no sign of indifference or delegation phrase from the user; asking is reserved for consequential decisions that depend on goals the user has not shared.
- Remove the last sentence of the paragraph starting "Finding _facts_", "The _decisions_ are the user's: put each to them and wait."
  - _Why:_ it contradicts deciding by default.
- In the paragraph starting "Finding _facts_", replace its first two sentences, "Finding _facts_ is your job, never the user's. When a frontier question needs a fact from the environment (filesystem, tools, etc.), dispatch a sub-agent with a fresh context window to find it; don't ask the user for anything you could look up yourself." with "Finding _facts_ is your job, never the user's: don't ask the user for anything you could look up yourself. When a frontier question needs a fact from the environment (filesystem, tools, etc.), look it up yourself if a quick read settles it. Send the round's lookups that need more, such as an open-ended search or reading across several files, together to one read-only sub-agent with a fresh context window, so what it reads stays out of the interview."
  - _Why:_ a sub-agent keeps the files and search output of a bigger lookup out of an interview that runs for many rounds, where settled decisions have to last until the final list.
  - _Why:_ a quick read costs less done directly than briefing a sub-agent and waiting for it, and adds little to the thread. Each lookup is classed on its own, so several quick reads stay inline rather than being batched.
  - _Why:_ sending a round's bigger lookups together to one sub-agent avoids starting several at once.
  - _Why:_ "read-only" keeps a sub-agent that shares the checkout, such as a T3 Code delegate, from editing files while it explores.
- End the paragraph starting "Finding _facts_" with "Don't block on it: a running exploration is an unsettled prerequisite, so only the questions downstream of it wait for the sub-agent to report; ask the rest of the frontier now."
  - _Why:_ questions that don't depend on a running lookup can be answered while it runs, so the user isn't kept waiting. Upstream removed this sentence in 72188b2 ("stop asking questions while sub-agents explore"); the "every fact looked up" completion criterion, added upstream in 1fffdf0, still keeps the interview from ending before every lookup has reported.
- Add this label paragraph right after the decision paragraph, and renumber the example's questions **Q3** and **Q4**:
  > Label automatic decisions **D1**, **D2**, … and questions **Q3**, **Q4**, … from one sequence, so each number names one item. Number a round's items only as you write it: its new decisions first, then its new questions, in the order you present them, so a round's new labels run without gaps. Continue the sequence across rounds, retain each label throughout the thread, and read an unclear label by its number. A re-asked question or a revisited decision keeps its old number, goes before the round's new items, and is marked "(re-asked)" or "(revisited)".
  - _Why:_ the D prefix tells objections to decisions apart from answers to questions at a glance, and questions keep upstream's **Q** format; only their numbers come from the shared sequence.
  - _Why:_ numbered labels survive voice dictation, which garbles single letters: B, D, E, G, P, T and V sound alike, and a lone "T" comes out as "tea" or "the".
  - _Why:_ one sequence means each number names one item, so a misheard prefix, such as "T3" or "the 3" for D3, still identifies it, and "read an unclear label by its number" makes that explicit. Separate D and Q sequences would make a bare number ambiguous; numbers without prefixes would lose the at-a-glance difference.
  - _Why:_ the reading rule covers only unclear labels and gives no transcription examples, so an ordinary number in a reply is not taken as a reference.
  - _Why:_ the cost is that a round's questions rarely start at Q1; the example starts its questions at Q3 so this does not read as missing questions.
  - _Why:_ numbering a round only as it is written means no item is labelled before its kind is settled, so nothing is renumbered and retaining labels cannot leave a question with a stray earlier number among the round's decisions.
  - _Why:_ new decisions first, then new questions, in the order shown, gives each its own unbroken run, such as D12-D16 then Q17-Q22, so a gap in a round's new labels always means a missing item.
  - _Why:_ "new" means not yet shown to the user. A re-asked or revisited item keeps its old number, so references to it from earlier rounds still hold; listing it before the new run keeps that run unbroken, and the "(re-asked)" or "(revisited)" tag explains why its number is out of sequence. The tag stays when the emoji marker changes, such as to 🔁.
  - _Why:_ "number" rather than "label", because a revisited decision may come back as a question: its prefix then follows its new kind, such as D7 becoming Q7, so a question never carries a D label, and the shared sequence keeps the number free of clashes.
- In the paragraph starting "Work the tree in **rounds**", between the frontier definition and the instruction to ask the frontier, add "Resolve automatic decisions, recompute the frontier, and continue through newly unblocked automatic decisions.", and change "Ask the whole frontier" to "Ask the whole remaining frontier". End the paragraph with:
  > Open the first round with the goal you are designing for, in one sentence, so the user can correct it before decisions build on it. Open each later round by naming the highest label so far, such as "Continuing after Q22".
  - _Why:_ automatic decisions unblock others, so a round asks only what is left after deciding everything it can.
  - _Why:_ naming the highest label keeps the counter in view, so the sequence continues correctly even after older rounds have been summarized out of a long thread. "Highest" rather than "last", because a round that only re-asks or revisits items ends on an old label, and continuing after it would reuse a number.
  - _Why:_ every automatic decision rests on the goal the agent inferred, so stating it once, before decisions build on it, lets the user catch a wrong inference at the cheapest point. Interview-me's confidence number is left out: the stated goal is what the user can correct.
- Replace "Format a round like so:" with "A round can look like this; give each decision, question, and recommendation an emoji marker, but markers, annotations, and grouping may vary as needed, as long as each round's new items stay in label order:", and start the example with these automatic decision bullets, each beginning with 🟢 inside the bullet, and a separator before the first question. Name the emoji only in the example, as with ❓ and ➡️:
  ```
  - 🟢 **D1** - **<decision title>.** <summary of the automatic decision, its reasons and any meaningful tradeoffs>.
  - 🟢 **D2** - **<decision title>.** <summary of the automatic decision, its reasons and any meaningful tradeoffs>.

  ---
  ```
  - _Why:_ rounds keep the example's general shape of new decisions before new questions, after any re-asked or revisited items, but may annotate, group, or order items within each run where that conveys a quicker understanding.
  - _Why:_ the label-order condition stops that freedom from scattering a round's labels on screen, which an unconditional "ordering may vary" allowed.
  - _Why:_ "can look like" stays, and only the marker clause is firm, so the example reads as a shape to adapt rather than a template to copy; a stricter opener such as "Format every round like this" would make the shape rigid too.
  - _Why:_ a model read "can look like" and "may vary" as making the emoji optional and omitted them from the first round, so every item must carry a marker. Which marker may vary, so a revised decision can show 🔁 alone rather than beside 🟢.
  - _Why:_ the green 🟢 marks a settled decision apart from the red ❓ of an open question at a glance, and reads as "going ahead" rather than as approval the user has not yet given.
  - _Why:_ inside a bullet, long decisions wrap aligned with their text rather than under the marker.
- Replace the opening "Each round the user answers reshapes the tree" with "Each round of user answers and automatic decisions reshapes the tree", and right after its first sentence add: when the user overturns a decision, revisit the decisions that depended on it, keep their labels, and say which changed.
  - _Why:_ automatic decisions settle prerequisites just as answers do, so they also push the frontier outward.
  - _Why:_ revisiting dependants means later decisions never rest on a rejected one.
- In the paragraph starting "The session is done", right before "Do not act on it", add: before asking for confirmation, list every decision still in effect by label, leading with those that are hard to reverse or that you made with low confidence, then name what is out of scope. Follow it with "This list may drop the rounds' emoji markers and group related items, still leading with those decisions."
  - _Why:_ review lands where it matters, and the record survives long threads.
  - _Why:_ naming what is out of scope surfaces exclusions the agent assumed silently, which no decision label shows; interview-me finds that silent disagreement about non-goals causes much of the misalignment.
  - _Why:_ the recap comes right before a confirmation question, so a model may format it as one more round; markers on every item would overwhelm it, and grouping related items, such as a decision with the question it answered, can read more clearly.
  - _Why:_ the recap is not a round, so the rounds' label order does not bind it: it leads with the decisions that are hard to reverse or made with low confidence. "still leading with those decisions" names the ordering it keeps; "keeping that order" could be read as label order, which would forbid that grouping.

### Inherited behavior to preserve

- Organize the interview as a design tree and work through its frontier in rounds. Dependent questions wait until their prerequisites are settled.
- Ask the whole unresolved frontier together, using upstream question formatting and recommendations, and keep `Word each question so "yes" accepts your recommended answer.` right after the example.
- Find each environmental fact yourself, by a quick read or through a sub-agent, rather than asking the user to look it up.
- Finish only when the frontier is empty, every fact has been looked up, and the user confirms the shared understanding. Automatic decisions do not replace that final confirmation or authorize implementation.

### Diff

Compared with [upstream commit `6634aff3416b`](https://github.com/mattpocock/skills/commit/6634aff3416b6cd9cc6ac825ab68349096ff35eb). Minus lines are upstream; plus lines are local. The sections above define intended behavior; this snapshot records the implementation and is refreshed during syncing.

#### SKILL.md

````diff
--- upstream/skills/productivity/grilling/SKILL.md
+++ skills/guide-me/SKILL.md
@@ -1,30 +1,39 @@
 ---
-name: grilling
-description: Grill the user relentlessly about a plan, decision, or idea. Use when the user wants to stress-test their thinking, or uses any 'grill' trigger phrases.
+name: guide-me
+description: Use when the user requests "guide me", not "guide me through" a task.
 ---
 
-Interview the user relentlessly until you reach a shared understanding. Map this as a **design tree**: every decision branches into the decisions that hang off it.
+Question the design relentlessly until you and the user reach a shared understanding. Map this as a **design tree**: every decision branches into the decisions that hang off it.
 
-Work the tree in **rounds**. The **frontier** is every decision whose prerequisites are already settled: the questions you can ask _now_ without guessing at answers you haven't heard yet. Ask the whole frontier in one round: number each question and give your recommended answer. Then wait for the user's answers before the next round.
+Make reasonable decisions on the user's behalf by default. Summarize automatic decisions, their reasons, and meaningful tradeoffs. Ask when missing information about the user's goals or priorities could materially change a consequential decision. Consequential decisions substantially affect people, outcomes, resources, or future options. Consider downstream effects and the difficulty or cost of changing course.
 
-Format a round like so:
+Label automatic decisions **D1**, **D2**, … and questions **Q3**, **Q4**, … from one sequence, so each number names one item. Number a round's items only as you write it: its new decisions first, then its new questions, in the order you present them, so a round's new labels run without gaps. Continue the sequence across rounds, retain each label throughout the thread, and read an unclear label by its number. A re-asked question or a revisited decision keeps its old number, goes before the round's new items, and is marked "(re-asked)" or "(revisited)".
+
+Work the tree in **rounds**. The **frontier** is every decision whose prerequisites are already settled: the questions you can ask _now_ without guessing at answers you haven't heard yet. Resolve automatic decisions, recompute the frontier, and continue through newly unblocked automatic decisions. Ask the whole remaining frontier in one round: number each question and give your recommended answer. Then wait for the user's answers before the next round. Open the first round with the goal you are designing for, in one sentence, so the user can correct it before decisions build on it. Open each later round by naming the highest label so far, such as "Continuing after Q22".
+
+A round can look like this; give each decision, question, and recommendation an emoji marker, but markers, annotations, and grouping may vary as needed, as long as each round's new items stay in label order:
 
 ```
-❓ **Q1** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>
+- 🟢 **D1** - **<decision title>.** <summary of the automatic decision, its reasons and any meaningful tradeoffs>.
+- 🟢 **D2** - **<decision title>.** <summary of the automatic decision, its reasons and any meaningful tradeoffs>.
+
+---
+
+❓ **Q3** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>
 
 ➡️ <your recommended answer>
 
 ---
 
-❓ **Q2** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>
+❓ **Q4** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>
 
 ➡️ <your recommended answer>
 ```
 
 Word each question so "yes" accepts your recommended answer.
 
-Each round the user answers reshapes the tree: settled decisions push the frontier outward and unblock questions that depended on them. Recompute the frontier and ask the next round. A question whose answer depends on another question still open in this round belongs to a _later_ round, not this one.
+Each round of user answers and automatic decisions reshapes the tree: settled decisions push the frontier outward and unblock questions that depended on them. When the user overturns a decision, revisit the decisions that depended on it, keep their labels, and say which changed. Recompute the frontier and ask the next round. A question whose answer depends on another question still open in this round belongs to a _later_ round, not this one.
 
-Finding _facts_ is your job, never the user's. When a frontier question needs a fact from the environment (filesystem, tools, etc.), dispatch a sub-agent with a fresh context window to find it; don't ask the user for anything you could look up yourself. The _decisions_ are the user's: put each to them and wait.
+Finding _facts_ is your job, never the user's: don't ask the user for anything you could look up yourself. When a frontier question needs a fact from the environment (filesystem, tools, etc.), look it up yourself if a quick read settles it. Send the round's lookups that need more, such as an open-ended search or reading across several files, together to one read-only sub-agent with a fresh context window, so what it reads stays out of the interview. Don't block on it: a running exploration is an unsettled prerequisite, so only the questions downstream of it wait for the sub-agent to report; ask the rest of the frontier now.
 
-The session is done when the frontier is empty: every branch of the design tree visited, every fact looked up, nothing left silently assumed. Do not act on it until the user confirms you have reached a shared understanding.
+The session is done when the frontier is empty: every branch of the design tree visited, every fact looked up, nothing left silently assumed. Before asking for confirmation, list every decision still in effect by label, leading with those that are hard to reverse or that you made with low confidence, then name what is out of scope. This list may drop the rounds' emoji markers and group related items, still leading with those decisions. Do not act on it until the user confirms you have reached a shared understanding.
````

#### agents/openai.yaml

````diff
--- upstream/skills/productivity/grilling/agents/openai.yaml
+++ skills/guide-me/agents/openai.yaml
@@ -1,3 +1,3 @@
 interface:
-  display_name: "Grilling"
-  short_description: "Stress-test thinking a round of questions at a time"
+  display_name: "Guide Me"
+  short_description: "Work through design decisions with a guided interview"
````
