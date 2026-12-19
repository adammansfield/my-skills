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
- After the Invocation section of `SKILL-MECHANICS.md`, add a "Naming" section: name a skill for the way it is usually invoked, in lowercase hyphenated words. A skill the user usually starts by name or trigger phrase takes that phrase cut to its key words; a skill the agent usually selects from the task takes a gerund naming the activity and its object; either way the name says what sets the skill apart from its neighbours. Give `review-code`, `settle-thread`, `writing-for-agents`, `leaving-pr-comments` and "`cross-platform-scripting`, not `scripting`" as examples.
  - _Why:_ upstream gives no naming rule, and this repository mixed imperative and gerund names with no stated reason. The user has to recall the name of a skill they start, so it should be what they say; the agent reads a model-selected skill's name beside its description, so it should label the work.
- After the pointer to `SKILL-MECHANICS.md`, add the paragraph "A document is done when every rule here, and in `SKILL-MECHANICS.md` for a skill, has been applied to the lines you added or changed and to the pointers that reach them."
  - _Why:_ the skill says an all-reference document carries its exhaustiveness bar as "every rule applied" but set none for itself. Claude and GPT reviewers both said that without one they apply only the few levers they notice. Limiting it to changed lines keeps a small edit from becoming a full audit.
- Make "When to split" the one place that lists each split with its conditions. End the Clarity bullet's defence at "split the sequence (see [When to split](#when-to-split))", moving the context-boundary caveat out of it. In "When to split", add "**By branch**: push behind a pointer what only some branches reach (see Progressive disclosure)." The sequence bullet adds "once sharpening its completion criterion has failed and you have observed the rush" and the context-boundary caveat, and ends "Beware the reverse: merging sequences puts each step's post-completion steps in view, inviting premature completion." `SKILL-MECHANICS.md` says "the branch and sequence cuts live in `SKILL.md`".
  - _Why:_ upstream's "When to split", where an agent looks when deciding to split, dropped the conditions that make a sequence split safe, and named no branch split though Progressive disclosure splits by branch. Claude and GPT reviewers both flagged this.
- Replace upstream's description with the one in [Invocation](#invocation).
  - _Why:_ upstream's opening "Writing documents for agents" repeats the skill's name in a pointer loaded every session, and "modifying AGENTS.md or CLAUDE.md" misses creating one. The repository's implicit model-invoked pattern fixes both.
- Cut three sentences: "That tension is the whole decision." after the push-down trade-off in Information hierarchy; "The test: the document should read like documentation written for the agent. Grouped material reads that way; scattered material does not." from Co-location, keeping its parenthetical on duplication; and "Shorter documents are easier to keep relevant." from the relevance bullet.
  - _Why:_ they comment on rules without changing behaviour. Claude and GPT reviewers both called them no-ops for their own model, the Co-location test is circular, and Sprawl already says every extra line is one more to keep relevant.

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
 
@@ -34,11 +36,11 @@
 2. **In-file reference** is consulted on demand. Often a legitimately flat peer-set (every rule of a review on one rung), which is a fine arrangement, not a smell.
 3. **Disclosed reference** is pushed out into a separate file, reached by a context pointer, loaded only when the pointer fires. Spans a sibling file in the same folder through fully external reference that lives anywhere and any document can point at.
 
-Push too little down and the top bloats; push too much and you hide material the agent actually needs. That tension is the whole decision.
+Push too little down and the top bloats; push too much and you hide material the agent actually needs.
 
 **Progressive disclosure** is the move down the ladder (out of the main file and behind a pointer) so the top stays legible. Not primarily a token optimisation: it is how the hierarchy is protected. Branching is the cleanest disclosure test: inline what every branch needs, and push behind a pointer what only some branches reach. When a document has steps, in-file reference that should be disclosed buries them and turns attending to them into a coin-flip: a variance lever, not just a legibility one.
 
-**Co-location** is the within-file companion: where the ladder decides _how far down_ a piece sits, co-location decides _what sits beside it_ once there. Keep a concept's definition, rules, and caveats under one heading rather than scattered, so reading one part brings its neighbours with it. The test: the document should read like documentation written for the agent. Grouped material reads that way; scattered material does not. (Distinct from duplication: that repeats one meaning in two places; scattering fragments one meaning across many.)
+**Co-location** is the within-file companion: where the ladder decides _how far down_ a piece sits, co-location decides _what sits beside it_ once there. Keep a concept's definition, rules, and caveats under one heading rather than scattered, so reading one part brings its neighbours with it. (Distinct from duplication: that repeats one meaning in two places; scattering fragments one meaning across many.)
 
 **Sprawl** is the failure mode here: a document simply too long, even when every line is live and unique. Attention thins across the excess, and every extra line is one more to keep relevant. The cure is the ladder: disclose reference behind pointers, and split by branch or sequence so each path carries only what it needs.
 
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
 
@@ -77,5 +80,5 @@
 
 - Keep each meaning in a **single source of truth**: one authoritative place, so changing the behaviour is a one-place edit. **Duplication** (the same meaning in more than one place) costs maintenance and tokens, and inflates a meaning's prominence on the ladder past its real rank. (The accidental inverse of a leading word, which repeats a token on purpose, never the meaning.)
 - The **environment** is a source of truth too (`package.json` scripts, config files, the directory layout, `--help` output), and a document that restates it is a **cache**: a copy of a lookup, earning its load only when the lookup is expensive. Cache what the agent cannot find by looking: the unwritten convention, the reason behind a choice, the gotcha no config confesses. Leave the one-file, one-command lookups to the environment, where they cannot go stale.
-- Check every line for **relevance**: does it still bear on what the document does? A line loses relevance by never bearing on the task (mere exposition, or a branch that should be disclosed) or by going stale as the behaviour or world it describes changes. Shorter documents are easier to keep relevant. Without a pruning discipline the default fate is **sediment**: stale layers that settle because adding feels safe and removing feels risky, until you must core down through them to find what is still live.
+- Check every line for **relevance**: does it still bear on what the document does? A line loses relevance by never bearing on the task (mere exposition, or a branch that should be disclosed) or by going stale as the behaviour or world it describes changes. Without a pruning discipline the default fate is **sediment**: stale layers that settle because adding feels safe and removing feels risky, until you must core down through them to find what is still live.
 - Hunt **no-ops** sentence by sentence: an instruction the model already obeys by default pays load to say nothing. The test (does it change behaviour versus the default?) is model-relative, not reader-relative: two people disagreeing about a no-op disagree about the default, and settle it by running the document, not by debate. When a sentence fails, delete the whole sentence rather than trim words from it. The test also grades leading words: a word too weak to beat the default (_be thorough_ when the agent is already thorough-ish) is a no-op, and the fix is a stronger word (_relentless_), not a different technique.
````

#### agents/openai.yaml

````diff
````
