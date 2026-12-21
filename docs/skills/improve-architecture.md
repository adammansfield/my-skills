# Improve Architecture

Surveys existing code for structural improvements, presents ranked candidates, and takes the ones the user picks into a design interview.

## Invocation

Follow the implicit user- and model-invoked pattern in [skill mechanics](../../skills/writing-for-agents/references/SKILL-MECHANICS.md#invocation), with the description `Use when the user requests "improve architecture" or wants to find structural improvements in existing code.` The display name is "Improve Architecture" and the short description is "Find structural improvements and design your picks".

- The task half of the description covers requests that never say "architecture", such as which parts of the code are getting messy. A request about one named change, such as refactoring a function or reviewing a diff, belongs elsewhere.
  - _Why:_ "find what to restructure, refactor or rename" was tried and rejected as too wide, since those words describe everyday edits. The cost is that "Should anything here be refactored or renamed to better match the current state of the code?" did not start the skill in four fresh sessions; say "improve architecture" for that.
- "Improve" is the word the user reaches for; "survey" was rejected as less clear. Because "improve" can sound like permission to edit, the skill says up front that the survey is read-only and that code changes wait for an agreed design.
- "Codebase" is left out of the name, which is said aloud, because the description supplies it. The name also cannot clash with Matt's skill when both collections are installed.

## Responsibilities

- **Survey, then design.** The skill owns finding, checking, ranking and presenting candidates. An interview skill owns the design, and building is a separate request. No interfaces are proposed during the survey.
- **Aim at the reader.** The goal is code a person can understand and change by knowing its modules' interfaces and how they interact, leaving the insides to an agent. Candidates are ranked by how far they bring the code toward that. A bug counts only as evidence of a structural problem, and a serious unrelated one gets a brief mention apart from the candidates.
  - _Why:_ the user does architecture work for human understanding, and finding bugs is a different job.
- **Deepening is the core.** Shallow modules come first. One file doing several jobs, leaks between modules, state or rules with several owners or the wrong one, several ways to do one task, code to delete, and misleading names count too. Dependency upgrades, test coverage and general documentation are out of scope.
  - _Why:_ those signals came out of the user's own refactors and out of what earlier surveys missed. Each is fixed by changing structure.
- **Keep the search guidance.** "What makes a candidate" spells out what to look for, and the survey notes what each part owns, what its callers must know and what it relies on, one job at a time, including the parts it would leave alone.
  - _Why:_ a version that cut this to one sentence was trialled against the full text with the same layout, one survey each on two codebases, huey and tomlkit. Two blind judges from different providers preferred the full text both times. On tomlkit the short version missed a set of rules spread over several parts of the code. The trial does not show which lines matter.
- **A candidate must earn its place.** It removes branches, invalid states or concepts, gathers a change made in several places into one, gives a job, state or a rule its proper owner, or corrects a name that misleads a reader. A split or move counts when the survey can name what a reader could then use or change without understanding the rest. An empty result is a valid result.
  - _Why:_ a survey that always finds something invites refactors that only move complexity, and a shorter file alone is not easier to understand.
- **Carry the vocabulary.** The skill explains module, interface, depth, locality and the deletion test itself instead of requiring Matt's `codebase-design`.
  - _Why:_ the survey needs only enough to recognize an opportunity, and a separate install is one more thing that can be missing.
- **Cover the whole codebase by default.** With no area named, the survey reads all of it. If that is too much, it maps the main parts, then follows the files that change most and what they touch.
  - _Why:_ the map has to show how the parts fit together, which the most-changed files alone cannot.
- **The agent reads the code itself.** The skill gives no instruction to send a sub-agent.
  - _Why:_ the agent has to understand the code to draw the map and check it. The cost is that a long read stays in the context of the interview that follows; bring a sub-agent back if that crowds it.
- **Constraints before ranking.** Find the limits that could reorder or rule out candidates and name their sources. A candidate may contradict a decision record only when the problem justifies reopening it.
  - _Why:_ in an earlier survey the user had to supply a stack budget, which reordered the ranking and dropped a candidate.
- **Check, count, label.** The agent checks every claim against the code, including the connections it draws and the parts it calls sound, and labels what it did not count as an estimate. It may run code in a scratch copy, which keeps the survey read-only for the checkout.
  - _Why:_ an earlier report predicted about 25 tests could move; six did.
- **Order for taking them all.** Changes are numbered in the order to tackle them, and the user may take one, several or all. Each change worth doing alone gets its own number, and small independent ones come first unless a larger one would make them unnecessary. A change depends on another only when it cannot be built without it, and a dependency is mentioned only when there is one. A strong candidate can come late; the closing recommendation names the ones most worth designing.
  - _Why:_ in all five surveys with Matt's skill the user explored every candidate. His skill asks for one. "Depends on: nothing" on nearly every change was noise.
- **Map, changes, result.** The page opens with a map of today's modules, a Mermaid diagram with a short table of what each owns and what others must know, kept to about eight parts. Changes follow, grouped by the part they affect, with one before-and-after pair per group, so numbers may jump between groups. The same map after all changes comes last. Parts to leave alone are mentioned only where that affects a choice.
  - _Why:_ the user compared two unlabelled pages with the same findings and preferred this one to a page of separate diagrams beside a list. It shows how the parts fit together before asking for a judgement on any change.
- **The survey on a page, the choice in the reply.** Where the harness can show HTML in the conversation, the page holds the whole survey. The reply ends with the numbered list, one line per change, then the recommendation and the question. Without a page, the survey goes in the reply with `mermaid` code blocks, or text diagrams.
  - _Why:_ diagrams and the words that explain them belong together, and the list in the reply lets the user answer by number when dictating.
- **Diagrams that can be read.** Before and after are two separate diagrams drawn with Mermaid's classic build, side by side from 600 px and stacked below that, and every diagram stays narrow. The agent checks both widths, then shows the page.
  - _Why:_ the user found before and after hard to read in one `mermaid` code block, because both share one shrunken picture, and a wide map shrinks the same way on a phone. Matt's report also switches layout by width, but at 768 px, and a page in a T3 Code thread is 728 px wide on desktop. His diagrams were missing from previews in three threads because T3 Code captured the page before Mermaid's module build had drawn; the classic build draws in time. In a trial, one agent previewed its page but never showed it.
- **Follow the repository's habits for the interview.** Load the skill the user names. Otherwise load [Carry With Docs](carry-with-docs.md) when the project keeps a glossary or decision records and `domain-modeling` is installed, and [Carry Me](carry-me.md) when not. Announce the choice with the list.
  - _Why:_ a redesign may change the terms and decisions those files record. Without them, documentation is a step the user did not ask for.
- **Re-check when the code moves.** Record the surveyed commit, then check the picks again before the interview, the design once it is agreed, and the design again before building. The agreed design names the commit and any uncommitted work it was checked against, so a build in a later session can tell whether the code moved.
  - _Why:_ the user asked for a re-check in three of five surveys because other work had landed in between.

## Influences

- [improve-codebase-architecture](https://github.com/mattpocock/skills/blob/6634aff3416b6cd9cc6ac825ab68349096ff35eb/skills/engineering/improve-codebase-architecture/SKILL.md) supplies the survey: scoping by a named area, falling back on hot spots, the friction to look for, reading the glossary and decision records first, before-and-after diagrams, strength ratings, and holding interfaces back until the interview.
- [codebase-design](https://github.com/mattpocock/skills/blob/6634aff3416b6cd9cc6ac825ab68349096ff35eb/skills/engineering/codebase-design/SKILL.md) supplies module, interface, depth, locality and the deletion test.
- [correct](https://github.com/cursor/plugins/blob/37a77f767cd0a409a746e00bff005f6a9166d218/pstack/skills/correct/SKILL.md) informs one owner for each piece of state and one supported way to do each task. Its suite's [refactoring playbook](https://github.com/cursor/plugins/blob/37a77f767cd0a409a746e00bff005f6a9166d218/pstack/skills/poteto-mode/playbooks/refactoring.md) informs requiring a reshape to delete branches or invalid states.
- [code-review-and-quality](https://github.com/addyosmani/agent-skills/blob/6d9652ef3c1d10676d2bd61284e66c86cd3c6b41/skills/code-review-and-quality/SKILL.md) informs asking whether a refactor reduces complexity or relocates it, by counting concepts.
- [code-simplification](https://github.com/addyosmani/agent-skills/blob/6d9652ef3c1d10676d2bd61284e66c86cd3c6b41/skills/code-simplification/SKILL.md) informs reading the history for why code exists before proposing to remove it.
