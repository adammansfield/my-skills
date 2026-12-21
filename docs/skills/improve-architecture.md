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
- **Deepening is the core.** Shallow modules come first. State with several owners, code to delete, and names that disagree with the glossary count too. Dependency upgrades, test coverage and general documentation are out of scope.
  - _Why:_ those signals came out of the user's own refactors, which shallow modules alone would have missed, and all of them are fixed by changing structure.
- **A candidate must earn its place.** It removes branches, invalid states or concepts, gathers a change made in several places into one, or corrects a name that misleads a reader. An empty result is a valid result, and the report names what is already well structured.
  - _Why:_ a survey that always finds something invites refactors that only move complexity.
- **Carry the vocabulary.** The skill explains module, interface, depth, locality and the deletion test itself instead of requiring Matt's `codebase-design`.
  - _Why:_ the survey needs only enough to recognize an opportunity, and a separate install is one more thing that can be missing.
- **Explore small scopes directly.** The agent reads a small scope itself and sends one read-only sub-agent for a larger one.
  - _Why:_ the sub-agent keeps a long read out of the interview that follows, as in [Guide Me](guide-me.md), but briefing one for a few files costs more than it saves.
- **Constraints before ranking.** Find the limits that could reorder or rule out candidates and name their sources.
  - _Why:_ in an earlier survey the user had to supply a stack budget, which reordered the ranking and dropped a candidate.
- **Check, count, label.** The agent opens the cited code for every candidate and labels what it did not count as an estimate. It may run code in a scratch copy, which keeps the survey read-only for the checkout.
  - _Why:_ an earlier report predicted about 25 tests could move; six did.
- **Order for taking them all.** The numbered list is in the order to tackle the candidates, with their dependencies, and the user may take one, several or all. The order follows dependencies, so a strong candidate can come last; the closing recommendation names the ones most worth designing and what they depend on.
  - _Why:_ in all five surveys with Matt's skill the user explored every candidate. His skill asks for one.
- **Words in the reply, diagrams on a page.** The reply always carries the numbered list, so the user can answer by number when dictating. Where the harness can show HTML in the conversation, a page holds only the before-and-after diagrams, drawn with Mermaid's classic build, side by side from 600 px and stacked below that. The agent checks both widths, then shows the page. `mermaid` code blocks are the fallback, then text diagrams.
  - _Why:_ the user found before and after hard to read in one `mermaid` code block, because both share one shrunken picture. Matt's report also switches layout by width, but at 768 px, and a page in a T3 Code thread is 728 px wide on desktop. His diagrams were missing from previews in three threads because T3 Code captured the page before Mermaid's module build had drawn; the classic build draws in time. In a trial, one agent previewed its page but never showed it. Keeping the wording out of the page avoids saying everything twice.
- **Follow the repository's habits for the interview.** Load the skill the user names. Otherwise load [Carry With Docs](carry-with-docs.md) when the project keeps a glossary or decision records and `domain-modeling` is installed, and [Carry Me](carry-me.md) when not. Announce the choice with the list.
  - _Why:_ a redesign may change the terms and decisions those files record. Without them, documentation is a step the user did not ask for.
- **Re-check when the code moves.** Record the surveyed commit, then check the picks again before the interview, the design once it is agreed, and the design again before building. The agreed design names the commit and any uncommitted work it was checked against, so a build in a later session can tell whether the code moved.
  - _Why:_ the user asked for a re-check in three of five surveys because other work had landed in between.

## Influences

- [improve-codebase-architecture](https://github.com/mattpocock/skills/blob/6634aff3416b6cd9cc6ac825ab68349096ff35eb/skills/engineering/improve-codebase-architecture/SKILL.md) supplies the survey: scoping by a named area or by hot spots, a sub-agent that walks the code, the friction to look for, reading the glossary and decision records first, before-and-after diagrams, strength ratings, and holding interfaces back until the interview.
- [codebase-design](https://github.com/mattpocock/skills/blob/6634aff3416b6cd9cc6ac825ab68349096ff35eb/skills/engineering/codebase-design/SKILL.md) supplies module, interface, depth, locality and the deletion test.
- [correct](https://github.com/cursor/plugins/blob/37a77f767cd0a409a746e00bff005f6a9166d218/pstack/skills/correct/SKILL.md) informs one owner for each piece of state and one supported way to do each task. Its suite's [refactoring playbook](https://github.com/cursor/plugins/blob/37a77f767cd0a409a746e00bff005f6a9166d218/pstack/skills/poteto-mode/playbooks/refactoring.md) informs requiring a reshape to delete branches or invalid states.
- [code-review-and-quality](https://github.com/addyosmani/agent-skills/blob/6d9652ef3c1d10676d2bd61284e66c86cd3c6b41/skills/code-review-and-quality/SKILL.md) informs asking whether a refactor reduces complexity or relocates it, by counting concepts.
- [code-simplification](https://github.com/addyosmani/agent-skills/blob/6d9652ef3c1d10676d2bd61284e66c86cd3c6b41/skills/code-simplification/SKILL.md) informs reading the history for why code exists before proposing to remove it.
