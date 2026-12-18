# Writing for Agents

Gives reference for writing any document an agent reads, such as a skill or an `AGENTS.md`, so the agent takes the same process on every run.

## Invocation

Keep upstream's model-invoked description `Writing documents for agents. Use when creating or editing skills, or modifying AGENTS.md or CLAUDE.md.` It is close to the implicit model-invoked pattern in `AGENTS.md`. Keep model invocation enabled, so editing a skill or an agent instruction file selects the skill.

## Upstream

### Sources

Matt Pocock's [writing-for-agents](https://github.com/mattpocock/skills/blob/main/skills/productivity/writing-for-agents/SKILL.md). The accompanying [SKILL-MECHANICS.md](../../skills/writing-for-agents/references/SKILL-MECHANICS.md) comes from the same directory at the baseline. Compare it separately when syncing. The snapshot covers `SKILL.md` and `agents/openai.yaml`.

### Desired differences

- Move upstream's `SKILL-MECHANICS.md` into `references/`. Point both links to it in `SKILL.md` at `references/SKILL-MECHANICS.md`, and its own link back to the skill at `../SKILL.md`. Leave its text otherwise unchanged.
  - _Why:_ the repository keeps each skill's reference files in `references/`.

### Inherited behavior to preserve

- Keep the name `writing-for-agents`, the display name "Writing for Agents" and every instruction verbatim, apart from the links above.
  - _Why:_ the user adopted the skill for upstream's guidance as written.
- Keep the skill-specific material in the separate reference file, reached from `SKILL.md` only when the document being written is a skill.
  - _Why:_ upstream applies its own disclosure rule. Only the skill branch needs the frontmatter, invocation and router guidance.

### Diff

Compared with [upstream commit `349eb107553f`](https://github.com/mattpocock/skills/commit/349eb107553f051004ac8fb48323ba4e0e804193). Minus lines are upstream; plus lines are local. The sections above define intended behavior; this snapshot records the implementation and is refreshed during syncing.

#### SKILL.md

````diff
--- upstream/skills/productivity/writing-for-agents/SKILL.md
+++ skills/writing-for-agents/SKILL.md
@@ -5,7 +5,7 @@
 
 Reference for writing any document an agent consumes: a skill, an `AGENTS.md` / `CLAUDE.md`, a doc reached by a pointer. The packaging differs; the writing does not: the same levers make each one predictable, since the agent takes the same _process_ every run rather than producing the same output.
 
-When the document you're writing is a skill, read [`SKILL-MECHANICS.md`](SKILL-MECHANICS.md) for frontmatter, invocation choice, and router skills.
+When the document you're writing is a skill, read [`SKILL-MECHANICS.md`](references/SKILL-MECHANICS.md) for frontmatter, invocation choice, and router skills.
 
 ## Context pointers
 
@@ -56,7 +56,7 @@
 Splitting one document into two spends one of the two loads, so split only when the cut earns it:
 
 - **By sequence**: split a run of steps where the post-completion steps tempt the agent to rush the one in front of it. Keeping them out of view drives more legwork on the current task. Beware the reverse: merging sequences exposes each step's later steps to what follows, inviting premature completion.
-- **By invocation**, skill-specific: see [`SKILL-MECHANICS.md`](SKILL-MECHANICS.md).
+- **By invocation**, skill-specific: see [`SKILL-MECHANICS.md`](references/SKILL-MECHANICS.md).
 
 ## Leading words
 
````

#### agents/openai.yaml

````diff
````
