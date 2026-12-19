# Writing for Agents

Gives reference for writing any document an agent reads, such as a skill or an `AGENTS.md`, so the agent takes the same process on every run.

## Invocation

Follow the implicit model-invoked pattern in [skill mechanics](../../skills/writing-for-agents/references/SKILL-MECHANICS.md#invocation), with the description `Use when the user wants to write or edit a skill, an AGENTS.md or a CLAUDE.md.` Keep model invocation enabled, so editing a skill or an agent instruction file selects the skill.

## Upstream

### Sources

Matt Pocock's [writing-for-agents](https://github.com/mattpocock/skills/blob/main/skills/productivity/writing-for-agents/SKILL.md). The accompanying [SKILL-MECHANICS.md](../../skills/writing-for-agents/references/SKILL-MECHANICS.md) comes from the same directory at the baseline. Compare it separately when syncing. The snapshot covers `SKILL.md` and `agents/openai.yaml`.

### Desired differences

- Move upstream's `SKILL-MECHANICS.md` into `references/`. Point both links to it in `SKILL.md` at `references/SKILL-MECHANICS.md`, and its own link back to the skill at `../SKILL.md`.
  - _Why:_ the repository keeps each skill's reference files in `references/`.
- Replace the two-choice Invocation section of `SKILL-MECHANICS.md` with this repository's description patterns: the five-pattern table and the bullets on exclusions, metadata, model-callable patterns and callers. Follow them with "When several skills need the same reference, point each at one shared file. Make it a skill only when it needs reach of its own; an explicit user-invoked skill cannot hold it, since no other skill can invoke it." Use the patterns' terms in "Splitting by invocation" and "Router skills": a split-off skill gets "its own implicit pattern" triggered by "a phrase the user actually types", and a router skill is an explicit user-invoked skill that "only the user can invoke". Name the file's scope "frontmatter, invocation patterns, and router skills" in its opening and in the pointer to it in `SKILL.md`. `AGENTS.md` points to this section for the patterns.
  - _Why:_ the user defines user- and model-invoked by what triggers a skill, not by whether the agent can see its description. Upstream's advice to make a skill that fires only by hand user-invoked contradicts the implicit user-invoked pattern, and its claim that user-invoked skills have no description contradicts the human-facing summary they keep.
  - _Why:_ only the skill branch needs the patterns, so they load with this file instead of with `AGENTS.md`, and they travel with the skill to other repositories.
- After the pointer to `SKILL-MECHANICS.md`, add the paragraph "A document is done when every rule here, and in `SKILL-MECHANICS.md` for a skill, has been applied to the lines you added or changed and to the pointers that reach them."
  - _Why:_ the skill says an all-reference document carries its exhaustiveness bar as "every rule applied" but set none for itself. Claude and GPT reviewers both said that without one they apply only the few levers they notice. Limiting it to changed lines keeps a small edit from becoming a full audit.
- Make "When to split" the one place that lists each split with its conditions. End the Clarity bullet's defence at "split the sequence (see [When to split](#when-to-split))", moving the context-boundary caveat out of it. In "When to split", add "**By branch**: push behind a pointer what only some branches reach (see Progressive disclosure)." The sequence bullet adds "once sharpening its completion criterion has failed and you have observed the rush" and the context-boundary caveat, and ends "Beware the reverse: merging sequences puts each step's post-completion steps in view, inviting premature completion." `SKILL-MECHANICS.md` says "the branch and sequence cuts live in `SKILL.md`".
  - _Why:_ upstream's "When to split", where an agent looks when deciding to split, dropped the conditions that make a sequence split safe, and named no branch split though Progressive disclosure splits by branch. Claude and GPT reviewers both flagged this.
- Replace upstream's description with the one in [Invocation](#invocation).
  - _Why:_ upstream's opening "Writing documents for agents" repeats the skill's name in a pointer loaded every session, and "modifying AGENTS.md or CLAUDE.md" misses creating one. The repository's implicit model-invoked pattern fixes both.

### Inherited behavior to preserve

- Keep the name `writing-for-agents`, the display name "Writing for Agents" and every other instruction verbatim.
  - _Why:_ the user adopted the skill for upstream's guidance as written.
- Keep the skill-specific material in the separate reference file, reached from `SKILL.md` only when the document being written is a skill.
  - _Why:_ upstream applies its own disclosure rule. Only the skill branch needs the frontmatter, invocation and router guidance.

### Diff

Compared with [upstream commit `349eb107553f`](https://github.com/mattpocock/skills/commit/349eb107553f051004ac8fb48323ba4e0e804193). Minus lines are upstream; plus lines are local. The sections above define intended behavior; this snapshot records the implementation and is refreshed during syncing.

#### SKILL.md

````diff
--- upstream/skills/productivity/writing-for-agents/SKILL.md
+++ skills/writing-for-agents/SKILL.md
@@ -1,11 +1,13 @@
 ---
 name: writing-for-agents
-description: Writing documents for agents. Use when creating or editing skills, or modifying AGENTS.md or CLAUDE.md.
+description: Use when the user wants to write or edit a skill, an AGENTS.md or a CLAUDE.md.
 ---
 
 Reference for writing any document an agent consumes: a skill, an `AGENTS.md` / `CLAUDE.md`, a doc reached by a pointer. The packaging differs; the writing does not: the same levers make each one predictable, since the agent takes the same _process_ every run rather than producing the same output.
 
-When the document you're writing is a skill, read [`SKILL-MECHANICS.md`](SKILL-MECHANICS.md) for frontmatter, invocation choice, and router skills.
+When the document you're writing is a skill, read [`SKILL-MECHANICS.md`](references/SKILL-MECHANICS.md) for frontmatter, invocation patterns, and router skills.
+
+A document is done when every rule here, and in `SKILL-MECHANICS.md` for a skill, has been applied to the lines you added or changed and to the pointers that reach them.
 
 ## Context pointers
 
@@ -46,7 +48,7 @@
 
 Every step ends on a **completion criterion**, the condition that tells the agent the work is done. Two properties make it a lever:
 
-- **Clarity**: can the agent tell done from not-done? A vague bound ("understanding reached") invites **premature completion**: ending the step before it is genuinely done, attention slipping to _being done_. The visible steps still ahead (the **post-completion steps**) supply the pull; the criterion's clarity is the resistance. Defend in order: **sharpen the bound first** (local and cheap); only if it is irreducibly fuzzy _and_ you observe the rush, hide the later steps by splitting the sequence. Hiding only works across a real context boundary (a hand-off or a subagent dispatch; an inline call leaves the later steps in context and clears nothing).
+- **Clarity**: can the agent tell done from not-done? A vague bound ("understanding reached") invites **premature completion**: ending the step before it is genuinely done, attention slipping to _being done_. The visible steps still ahead (the **post-completion steps**) supply the pull; the criterion's clarity is the resistance. Defend in order: **sharpen the bound first** (local and cheap); only if it is irreducibly fuzzy _and_ you observe the rush, split the sequence (see [When to split](#when-to-split)).
 - **Demand**: how much it requires. "Every modified model accounted for" forces thorough work where "produce a change list" does not. Demand drives **legwork** (the digging the agent does within the work, latent in the wording rather than written as its own step), and it is not step-bound: "every rule applied" binds a body of flat reference just as "every step done" binds a sequence, which is how an all-reference document still carries an exhaustiveness bar.
 
 The strongest criteria are both checkable and exhaustive.
@@ -55,8 +57,9 @@
 
 Splitting one document into two spends one of the two loads, so split only when the cut earns it:
 
-- **By sequence**: split a run of steps where the post-completion steps tempt the agent to rush the one in front of it. Keeping them out of view drives more legwork on the current task. Beware the reverse: merging sequences exposes each step's later steps to what follows, inviting premature completion.
-- **By invocation**, skill-specific: see [`SKILL-MECHANICS.md`](SKILL-MECHANICS.md).
+- **By branch**: push behind a pointer what only some branches reach (see Progressive disclosure).
+- **By sequence**: split a run of steps where the post-completion steps tempt the agent to rush the one in front of it, once sharpening its completion criterion has failed and you have observed the rush. Keeping them out of view drives more legwork on the current task. Hiding only works across a real context boundary (a hand-off or a subagent dispatch; an inline call leaves the later steps in context and clears nothing). Beware the reverse: merging sequences puts each step's post-completion steps in view, inviting premature completion.
+- **By invocation**, skill-specific: see [`SKILL-MECHANICS.md`](references/SKILL-MECHANICS.md).
 
 ## Leading words
 
````

#### agents/openai.yaml

````diff
````
