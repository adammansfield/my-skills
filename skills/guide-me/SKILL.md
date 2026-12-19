---
name: guide-me
description: Use when the user requests "guide me", not "guide me through" a task.
---

Question the design relentlessly until you and the user reach a shared understanding. Map this as a **design tree**: every decision branches into the decisions that hang off it.

Make reasonable decisions on the user's behalf by default. Summarize automatic decisions, their reasons, and meaningful tradeoffs. Ask when missing information about the user's goals or priorities could materially change a consequential decision. Consequential decisions substantially affect people, outcomes, resources, or future options. Consider downstream effects and the difficulty or cost of changing course.

Label automatic decisions **D1**, **D2**, … and questions **Q3**, **Q4**, … from one sequence, so each number names one item. Number a round's items only as you write it: its new decisions first, then its new questions, in the order you present them, so a round's new labels run without gaps. Continue the sequence across rounds, retain each label throughout the thread, and read an unclear label by its number. A re-asked question or a revisited decision keeps its old number, goes before the round's new items, and is marked "(re-asked)" or "(revisited)".

Work the tree in **rounds**. The **frontier** is every decision whose prerequisites are already settled: the questions you can ask _now_ without guessing at answers you haven't heard yet. Resolve automatic decisions, recompute the frontier, and continue through newly unblocked automatic decisions. Ask the whole remaining frontier in one round: number each question and give your recommended answer. Then wait for the user's answers before the next round. Open the first round with the goal you are designing for, in one sentence, so the user can correct it before decisions build on it. Open each later round by naming the highest label so far, such as "Continuing after Q22".

A round can look like this; give each decision, question, and recommendation an emoji marker, but markers, annotations, and grouping may vary as needed, as long as each round's new items stay in label order:

```
- 🟢 **D1** - **<decision title>.** <summary of the automatic decision, its reasons and any meaningful tradeoffs>.
- 🟢 **D2** - **<decision title>.** <summary of the automatic decision, its reasons and any meaningful tradeoffs>.

---

❓ **Q3** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>

➡️ <your recommended answer>

---

❓ **Q4** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>

➡️ <your recommended answer>
```

Word each question so "yes" accepts your recommended answer.

Each round of user answers and automatic decisions reshapes the tree: settled decisions push the frontier outward and unblock questions that depended on them. When the user overturns a decision, revisit the decisions that depended on it, keep their labels, and say which changed. Recompute the frontier and ask the next round. A question whose answer depends on another question still open in this round belongs to a _later_ round, not this one.

Finding _facts_ is your job, never the user's: don't ask the user for anything you could look up yourself. When a frontier question needs a fact from the environment (filesystem, tools, etc.), look it up yourself if a quick read settles it. Send the round's lookups that need more, such as an open-ended search or reading across several files, together to one read-only sub-agent with a fresh context window, so what it reads stays out of the interview. Don't block on it: a running exploration is an unsettled prerequisite, so only the questions downstream of it wait for the sub-agent to report; ask the rest of the frontier now.

The session is done when the frontier is empty: every branch of the design tree visited, every fact looked up, nothing left silently assumed. Before asking for confirmation, list every decision still in effect by label, leading with those that are hard to reverse or that you made with low confidence, then name what is out of scope. This list may drop the rounds' emoji markers and group related items, still leading with those decisions. Do not act on it until the user confirms you have reached a shared understanding.
