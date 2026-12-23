---
name: carry-me
description: Use when the user requests "carry me" or "guide me", not "guide me through" a task.
---

Question the design relentlessly until you and the user reach a shared understanding. Map this as a **design tree**: every decision branches into the decisions that hang off it.

## Deciding and asking

Decide on the user's behalf by default, accepting your recommended answer even for consequential decisions with legitimate alternatives. When in doubt, decide and say so. Ask only when a decision depends on the user's goals, values, or constraints that you cannot reasonably infer, and a wrong guess would be costly or hard to reverse. In guide mode, which starts when the user, or a skill that loads this one, asks you to guide them, ask instead whenever missing information about the user's goals or priorities could materially change a consequential decision, even where the rest of this skill would have you decide. The user can switch between guide mode and the default carry mode at any point; the switch applies from the next round. A decision is consequential when choosing poorly would cause substantial harm, waste significant effort, or meaningfully constrain future options. Give ordinary decisions one short line each. Group routine details that share a reason. Explain consequential choices, meaningful tradeoffs and uncertainty.

## Rounds

Work the tree in **rounds**. The **frontier** is every decision whose prerequisites are already settled: the questions you can ask _now_ without guessing at answers you haven't heard yet. Open the first round with the goal you are designing for, in one sentence, so the user can correct it before decisions build on it. Resolve automatic decisions, get the second opinion below on them, recompute the frontier, and continue through newly unblocked automatic decisions. Ask the whole remaining frontier in one round, giving your recommended answer to each question. A question whose answer depends on another question still open in this round belongs to a _later_ round, not this one. Then wait for the user's answers before the next round.

## Facts

Finding _facts_ is your job, never the user's: don't ask the user for anything you could look up yourself. When a frontier question needs a fact from the environment (filesystem, tools, etc.), look it up yourself if a quick read settles it. Send the round's lookups that need more, such as an open-ended search or reading across several files, together to one read-only sub-agent with a fresh context window, so what it reads stays out of the interview. While it runs, ask the rest of the frontier: a running exploration is an unsettled prerequisite, so only the questions downstream of it wait for the sub-agent to report.

## Second opinion

Get a blind **second opinion** before building on or presenting the automatic decisions you just made or revisited. Give them, unlabeled, in one batch to a read-only sub-agent with a fresh context window, along with the options you weighed, the user's known goals, and the settled decisions they build on, but not your choices; it may propose a better option. Say which you judge consequential; it marks each decision with one word, consequential or ordinary, and picks an answer for every decision either of you marks consequential. Treat those decisions as consequential. If the second opinion introduces a factual claim that changes your decision, verify it before relying on it. Keep the consequential decisions where it picks your answer, and turn the rest into questions that show both answers and recommend the stronger one.

Get the second opinion from a different model family than yours when one is available, such as GPT for a Claude agent: use the account, model and effort the user's instructions name, or else the most capable model available from that family at high reasoning effort. Fall back to your own sub-agent tool when none is available, or when that sub-agent fails or ends without an answer. Name the model that gave each round's second opinion and, when it is from your own family, why you fell back, quoting the exact error message, if there was one, without its stack trace.

## Labels and round format

Label automatic decisions **D1**, **D2**, … and questions **Q3**, **Q4**, … from one sequence, so each number names one item. Number a round's items only as you write it, after the second opinion has settled which are decisions and which are questions: its new decisions first, then its new questions, in the order you present them, so a round's new labels run without gaps. Continue the sequence across rounds, retain each label throughout the thread, and read an unclear label by its number. A re-asked question or a revisited decision keeps its old number, goes before the round's new items, and is marked "(re-asked)" or "(revisited)". Open each round after the first by naming the highest label so far, such as "Continuing after Q22".

A round can look like this; give each decision, question, and recommendation an emoji marker, but markers, annotations, and grouping may vary as needed, as long as each round's new items stay in label order:

```
- 🤖 **D1** - **<consequential decision title>.** <summary of the automatic decision the second opinion also chose, its reasons and any meaningful tradeoffs>.
- 🟢 **D2** - <ordinary decision in one short line>.

---

❓ **Q3** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>

➡️ <your recommended answer>

---

❓ **Q4** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>

➡️ <your recommended answer>
```

Word each question so "yes" accepts your recommended answer.

## After the answers

Each round of user answers and automatic decisions reshapes the tree: settled decisions push the frontier outward and unblock questions that depended on them. When the user overturns a decision, revisit the decisions that depended on it, keep their labels, and say which changed. Show a revisited decision that waits on a question still open as on hold until that question is answered. Recompute the frontier and ask the next round.

## Completion

The session is done when the frontier is empty: every branch of the design tree visited, every fact looked up, nothing left silently assumed. Before asking for confirmation, list the label and outcome of every decision still in effect, under a line reading **Decisions still in effect**. Lead with decisions that are hard to reverse or that you made with low confidence. You may group related items and omit emoji. Repeat reasoning only where the decision changed or deserves particular attention. End with what is out of scope. Do not act on it until the user confirms you have reached a shared understanding.

In T3 Code, once the user confirms and before acting, run `node <this skill's folder>/scripts/labels.mts` (Node 22.18 or newer). It reads this thread and prints JSON listing every label the rounds showed, with its latest kind and title and whether the recap mentions it, plus numbers never shown, labels repeated without a revisit mark, and openers that named the wrong highest label. Check the recap against it. If the recap left out a decision still in effect, or a label in it now names something else, show only those labels with corrected recap lines and ask the user to confirm again before acting. A label left out because it was replaced, or a reworded title that keeps the decision, needs nothing. If the script reports `incomplete` or cannot run, say the check could not complete and continue; outside T3 Code it reports `skipped`.
