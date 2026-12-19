# Skill mechanics

The skill-specific branch of [`writing-for-agents`](../SKILL.md): what changes when the document is a skill (frontmatter, invocation patterns, and router skills). Everything else about writing it is the universal reference in `SKILL.md`.

## Invocation

These are authoring patterns; description-based matching is a convention, not an enforced boundary.

| Pattern | Description |
|---|---|
| Explicit user-invoked | A human-facing summary; metadata requires explicit invocation. |
| Implicit user-invoked | `Use when the user requests "trigger phrase".` |
| Implicit user- and model-invoked | `Use when the user requests "trigger phrase" or wants to <task>.` |
| Implicit model-invoked | `Use when the user wants to <task>.` |
| Explicit model-invoked | `Use only when called by the <caller> skill.` |

- When a trigger phrase has a common everyday meaning, an implicit pattern may add `, not "<phrase>" <context>` to exclude it, as in `Use when the user requests "show me", not "show me how" to do a task.` The exclusion is a matching hint, not enforcement.
- Explicit user-only skills set `disable-model-invocation: true` in `SKILL.md` and `policy.allow_implicit_invocation: false` in `agents/openai.yaml`.
- The other patterns remain model-callable and can still be invoked explicitly.
- Skills called by other skills must remain model-callable. Name dependencies in the caller's instructions; list callers in a dependency's description when expressing a restricted calling convention. Explicit model invocation means the caller names the skill, not that metadata enforces a caller whitelist.

When several skills need the same reference, point each at one shared file. Make it a skill only when it needs reach of its own; an explicit user-invoked skill cannot hold it, since no other skill can invoke it.

## Naming

Name a skill for the way it is usually invoked, in lowercase words joined by hyphens:

- A skill the user usually starts by name or trigger phrase takes that phrase, cut to its key words: `review-code` for "review code", `settle-thread` for "settle this thread". The user has to recall it, so the name is what they say.
- A skill the agent usually selects from the task takes a gerund naming the activity and its object: `writing-for-agents`, `leaving-pr-comments`. Nobody types it; the agent reads it beside the description, so it labels the work.
- Either way, name what sets the skill apart from its neighbours, not only its broad activity: `cross-platform-scripting`, not `scripting`.

## Splitting by invocation

The invocation cut of splitting (the branch and sequence cuts live in `SKILL.md`): split off a skill with its own implicit pattern when a distinct leading word should trigger it on its own (a phrase the user actually types), or another skill must reach it. You pay context load for the new always-loaded description, so that independent reach has to be worth it.

## Router skills

When explicit user-invoked skills multiply past what the user can remember, that piled-up cognitive load is cured by a **router skill**: one explicit user-invoked skill that names the others and when to reach for each, so the user has one skill to remember instead of many. It can only hint, never fire them: only the user can invoke an explicit user-invoked skill.
