# Unslop

Edits a piece of writing to remove the patterns that mark it as AI-written, keeping its meaning and intended tone.

## Invocation

Follow the implicit user-invoked pattern in [skill mechanics](../../skills/writing-for-agents/references/SKILL-MECHANICS.md#invocation), with the description `Use when the user requests "unslop".` Keep model invocation enabled so the word "unslop" in a request selects the skill.

## Upstream

### Sources

Lauren Tan's [unslop](https://github.com/cursor/plugins/blob/main/pstack/skills/unslop/SKILL.md) in pstack. Upstream has no `agents/openai.yaml`.

### Desired differences

- Use the description quoted in `## Invocation`, the display name "Unslop", and the short description "Cut AI tells from any writing". Drop `disable-model-invocation`.
  - _Why:_ upstream is explicit-only, so its description never selects it. Here the user triggers it by writing "unslop" in a request, which needs the description to match.
  - _Why:_ the short description keeps upstream's description.

### Inherited behavior to preserve

- Keep the name `unslop`, the title, the opening instruction to scan for the patterns and then rewrite while preserving meaning and tone, and every rule verbatim.
  - _Why:_ the user adopted the skill for upstream's rules as written and wants no other changes.
- Keep the rule numbers and their gaps, with the note that they are stable ids other skills cite.
  - _Why:_ pstack skills cite rules by number, and [Tutor Me](tutor-me.md) draws on them.

### Diff

Compared with [upstream commit `37a77f767cd0`](https://github.com/cursor/plugins/commit/37a77f767cd0a409a746e00bff005f6a9166d218). Minus lines are upstream; plus lines are local. The sections above define intended behavior; this snapshot records the implementation and is refreshed during syncing.

#### SKILL.md

````diff
--- upstream/pstack/skills/unslop/SKILL.md
+++ skills/unslop/SKILL.md
@@ -1,7 +1,6 @@
 ---
 name: unslop
-description: Cut AI tells from any writing.
-disable-model-invocation: true
+description: Use when the user requests "unslop".
 ---
 
 # Unslop
````

#### agents/openai.yaml

````diff
--- /dev/null
+++ skills/unslop/agents/openai.yaml
@@ -0,0 +1,3 @@
+interface:
+  display_name: "Unslop"
+  short_description: "Cut AI tells from any writing"
````
