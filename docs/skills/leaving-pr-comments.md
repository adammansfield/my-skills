# Leaving PR Comments

Formats every comment an agent posts on GitHub on the user's behalf so readers can see which model wrote it, and keeps the comment itself short and grounded.

## Invocation

Follow the implicit model-invoked pattern in [skill mechanics](../../skills/writing-for-agents/references/SKILL-MECHANICS.md#invocation), with the description `Use when the user wants to leave or reply to comments on GitHub.` Keep model invocation enabled: `file-pr`, `babysit-pr`, `build-and-land` and `build-and-hold` call it by name whenever they post, and a user can ask for a reply to a review without any of them.

## Upstream

### Sources

Theo Browne's [leaving-pr-comments](https://github.com/t3dotgg/tstack/blob/main/skills/leaving-pr-comments/SKILL.md) in tstack, with its `agents/openai.yaml`.

### Desired differences

- Use the description quoted in `## Invocation`.
  - _Why:_ upstream's "Use whenever leaving comments on GitHub." names no user request, so it follows none of this repository's description patterns. The calling skills name it, so the narrower user-facing description loses no reach.

### Inherited behavior to preserve

- Keep the name `leaving-pr-comments`, the title, `agents/openai.yaml`, and every rule verbatim: the note callout with the robot emoji, the model and user names, the secrets check, where the format applies and where it does not, the direct style, previewing before posting, and resolving a thread only after its reply posted.
  - _Why:_ the skill is adopted for its attribution format as written, which the roadmap asks for: make clear who wrote replies on the user's behalf.

### Diff

Compared with [upstream commit `b4260d887cf2`](https://github.com/t3dotgg/tstack/commit/b4260d887cf22bd26617cdf86847138577d46414). Minus lines are upstream; plus lines are local. The sections above define intended behavior; this snapshot records the implementation and is refreshed during syncing.

#### SKILL.md

````diff
--- upstream/skills/leaving-pr-comments/SKILL.md
+++ skills/leaving-pr-comments/SKILL.md
@@ -1,6 +1,6 @@
 ---
 name: leaving-pr-comments
-description: Use whenever leaving comments on GitHub.
+description: Use when the user wants to leave or reply to comments on GitHub.
 ---
 
 # Leaving PR Comments
````

#### agents/openai.yaml

````diff
````
