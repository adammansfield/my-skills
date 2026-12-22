---
name: improve-architecture
description: Use when the user requests "improve architecture" or wants to find structural improvements in existing code.
---

# Improve Architecture

Survey existing code for changes that make it easier for a person to understand, then design the ones the user picks. The survey is read-only, and building is a separate request.

## What makes a candidate

Aim for code a person can understand and change by knowing its modules' interfaces and how they interact, leaving the insides to an agent. A bug counts only as evidence of a structural problem; mention a serious unrelated one briefly, apart from the candidates.

A module is anything with an interface and an implementation, from a function to a package. Its interface is everything a caller must know to use it, including call order, invariants and error modes. Judge structure by three ideas:

- **Depth.** A deep module puts a lot of behavior behind a small interface. A shallow one has an interface nearly as complex as its implementation.
- **Locality.** A change, a bug or a fact about the system lives in one place instead of spreading across callers.
- **The deletion test.** Imagine the module gone. If its complexity would reappear in every caller, it earns its keep. If little would be lost, it only passes things through.

Look for:

- Shallow modules: one concept takes many places to follow, or functions were split out for testing while the bugs sit in how they are called.
- One file or module doing several jobs.
- Leaks: modules depend on each other's internals or call each other in a circle, or behavior cannot be tested through its interface.
- State or rules with several owners or the wrong one, including rules reimplemented in tests or left for every caller to check.
- One task with several supported ways to do it.
- Code to delete: pass-throughs, dead paths, and support for cases that no longer occur.
- Names that disagree with the glossary or with what the code now does.

A candidate must remove branches, invalid states or concepts a reader has to hold, bring a change now made in several places into one, give a job, state or a rule its proper owner, or correct a name that misleads a reader. A split or move counts when you can name what a reader could then use or change without understanding the rest; a shorter file alone does not. Leave out dependency upgrades, missing tests and general documentation.

## Survey

1. **Read the limits first.** Read the project's agent instructions, glossary and decision records, and the docs for the area surveyed. Note every limit that could rule out or reorder a change, such as a memory budget or a compatibility promise, with its source.
2. **Read the code.** Cover the area the user named, or else the whole codebase. If that is too much to read, map its main parts, then follow the files that change most and what they touch. Record what you covered, the commit and any uncommitted work.
3. **Find candidates** as described above. For each part, note what it owns, what its callers must know and what it relies on, listing each job in a file separately. Check the parts you would leave alone the same way, one job at a time.
4. **Check every claim against the code**, including each connection you draw and each part you call sound. Read the history for why code exists before proposing to delete it. Count what you can and label estimates. Where running code would settle a claim, run it in a scratch copy outside the checkout. Keep a candidate that contradicts a decision record only when the problem justifies reopening that decision, and name the record.
5. **Rate, then number the changes.** Set each one's strength by weighing how far it brings the code toward the aim above against the cost, risk and limits. Then number them in the order to tackle them. Give each change worth doing alone its own number, and put small independent ones first unless a larger one would make them unnecessary. A change depends on another only when it cannot be built without it. The order must work if the user takes them all.

## Present

Put the survey on an HTML page if your harness can show one in the conversation:

1. **Today.** The scope, the commit with any uncommitted work, and the limits that shaped the order, then a map of the modules: a Mermaid diagram of how they connect, and a short table of what each owns and what others must know to use it. Show separate jobs in one file separately. Keep the map to about eight parts by grouping. If nothing is worth changing, say so and end the page and the reply there.
2. **Changes**, grouped by the part of the map they affect, with the groups ordered by their lowest number. For each, give its number, a title, a strength (strong, worth exploring or speculative), the problem with file and line evidence, the change in plain words, leaving exact interfaces to the interview, and what a reader can then ignore or change in one place. Name a dependency only when there is one. Say what should stay as it is, or what you decided against, only where that affects a choice. Draw one before-and-after pair per group, labelled with the numbers, and another for any change that pair leaves unclear.
3. **After all changes.** The same diagram with every change made and the changed parts marked by number. Skip it only when a single pair already shows the whole map.

Draw before and after as two separate diagrams, side by side when the page is at least 600 px wide and stacked, before above after, when it is narrower. Load Mermaid's classic script build (`mermaid.min.js`), because a preview can be captured before the module build has drawn. Keep every diagram narrow enough to read its labels on a phone, top-down or left-to-right, whichever is narrower, with the same direction for diagrams meant to be compared. Check the page at desktop and phone width, then show it, because the user can't see your preview. If you can't show a page or it fails to render, put the survey in the reply, with `mermaid` code blocks if your harness draws them, or text diagrams if not. Write a report file only when asked.

End the reply with a numbered list of the changes in order, one line each, with any dependency. Recommend which are most worth designing, and ask which to design: one, several or all. Name the interview skill you will use, so the user can choose another in the same reply.

## Design the picks

1. **Re-check first.** If the code in scope changed since the survey, check the picked candidates against the new code and say what changed.
2. **Interview.** Load the interview skill the user named. If they named none, load `carry-with-docs` when the project keeps a glossary or decision records and both it and `domain-modeling` are available, and `carry-me` otherwise. Run the interview in guide mode if they asked to be guided. If that skill is missing, say so and stop, with `npx skills add adammansfield/my-skills --skill <name>` for a skill from this collection. Cover all the picks in one interview, in their order, starting from the evidence and constraints already found.
3. **Re-check before building.** Once the design is agreed, check it against any code in scope that changed during the interview and raise any decision it affects. State in the design the commit, and any uncommitted work, it was checked against. Building is a separate request: when it comes, if the code in scope changed since then, check the design again first.
