---
name: improve-architecture
description: Use when the user requests "improve architecture" or wants to find structural improvements in existing code.
---

# Improve Architecture

Survey existing code for structural improvements, present ranked **candidates**, then design the ones the user picks. The survey is read-only; code changes wait for an agreed design.

## What makes a candidate

A module is anything with an interface and an implementation, from a function to a package. Its interface is everything a caller must know to use it, including call order, invariants and error modes. Judge structure by three ideas:

- **Depth.** A deep module puts a lot of behavior behind a small interface. A shallow one has an interface nearly as complex as its implementation.
- **Locality.** A change, a bug or a fact about the system lives in one place instead of spreading across callers.
- **The deletion test.** Imagine the module gone. If its complexity would reappear in every caller, it earns its keep. If little would be lost, it only passes things through.

Look for:

- Shallow modules: one concept takes many small files to follow, or functions were split out for testing while the bugs sit in how they are called.
- Leaks: callers depend on a module's internals, or behavior cannot be tested through its interface.
- State with more than one owner, or one task with several supported ways to do it.
- Code to delete: pass-throughs, dead paths, and support for cases that no longer occur. Read the history for why it exists before proposing to remove it.
- Names that disagree with the glossary or with what the code now does.

A candidate must remove branches, invalid states or concepts a reader has to hold, bring a change now made in several places into one, or correct a name that misleads a reader. Moving the same complexity elsewhere does not count. Leave out dependency upgrades, missing tests and general documentation.

## Survey

1. **Scope.** Take the area the user named. Otherwise find the hot spots, the files that keep recurring in recent commits, because easier changes pay off most where changes keep landing. Record the current commit and any uncommitted work in scope.
2. **Find the hard constraints.** Read the project's agent instructions, glossary, and the decision records and docs for that area. List every limit that could reorder or rule out a candidate, such as a memory or stack budget, a performance target, or a compatibility promise, with its source.
3. **Explore.** Read a small scope yourself. For a larger one, send one read-only sub-agent with a fresh context window to walk the code, so what it reads stays out of the interview. Give it the scope, the constraints and the section above, and ask for candidates with file and line evidence and for the parts that are already deep.
4. **Check every candidate against the code.** Open the cited lines yourself and drop any candidate whose problem does not hold. Where running code would settle a claim, test it in a scratch copy outside the checkout. Count what you can count, and label the rest as estimates. Keep a candidate that contradicts a decision record only when the problem justifies reopening that decision, and name the record.
5. **Rank and order.** Weigh the benefit against the cost, risk and constraints, then work out which candidates depend on, overlap with or replace others. The order must work if the user takes all of them.

## Present

Put the candidates in the reply as a numbered list, in the order to tackle them. Give each one:

- a short title and a strength: strong, worth exploring or speculative
- the files, and the problem with its evidence
- the change in plain words, leaving exact interfaces to the interview
- the benefit, and what it depends on

Around the list, state the scope, the surveyed commit with any uncommitted work, and the constraints that affected the ranking, and name the parts that are already well structured and should stay as they are. If nothing is worth changing, say so and stop there.

Draw a small before-and-after diagram for each candidate where structure is easier seen than described. If your harness can show an HTML page in the conversation, put the diagrams there, labelled with the candidates' numbers, and leave the wording to the list. Draw before and after as two separate Mermaid diagrams, side by side when the page is at least 600 px wide and stacked, before above after, when it is narrower. Load Mermaid's classic script build (`mermaid.min.js`), because a preview can be captured before the module build has drawn. Check the page at desktop and phone width, then show it, because the user can't see your preview. If you can't show a page or it fails to render, use `mermaid` code blocks in the list if your harness draws them, or text diagrams if not. Write a report file only when asked.

End by recommending which candidates are most worth designing, with any they depend on, and asking which to design: one, several or all. Name the interview skill you will use, so the user can choose another in the same reply.

## Design the picks

1. **Re-check first.** If the code in scope changed since the survey, check the picked candidates against the new code and say what changed.
2. **Interview.** Load the interview skill the user named. If they named none, load `carry-with-docs` when the project keeps a glossary or decision records and both it and `domain-modeling` are available, and `carry-me` otherwise. If it is missing, say so and stop, with `npx skills add adammansfield/my-skills --skill <name>` for a skill from this collection. Cover all the picks in one interview, in their order, starting from the evidence and constraints already found.
3. **Re-check before building.** Once the design is agreed, check it against any code in scope that changed during the interview and raise any decision it affects. State in the design the commit, and any uncommitted work, it was checked against. Building is a separate request: when it comes, if the code in scope changed since then, check the design again first.
