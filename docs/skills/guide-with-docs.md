# Guide With Docs

A guided design interview that develops a glossary and records consequential design decisions.

## Invocation

Follow the explicit model-invoked pattern in [skill mechanics](../../skills/writing-for-agents/references/SKILL-MECHANICS.md#invocation), with the description `Use only when called by the improve-architecture skill.` [Improve Architecture](improve-architecture.md) loads it when the user names it for designing the candidates they picked, and the user can still start it by name. The description advertises no trigger phrase, so ordinary design requests keep going to [Guide Me](guide-me.md).

## Upstream

### Sources

[grill-with-docs](https://github.com/mattpocock/skills/blob/main/skills/engineering/grill-with-docs/SKILL.md).

### Desired differences

- Use the name `guide-with-docs`, the description quoted in `## Invocation`, the display name "Guide With Docs", and the short description "Guide design decisions and document the domain model".
  - _Why:_ Guide Me decides by default instead of questioning the user on every choice, so upstream's relentless interview no longer describes it.
- Remove `disable-model-invocation: true` and the `policy` block in `agents/openai.yaml`.
  - _Why:_ upstream's explicit-only metadata would stop Improve Architecture from loading it.
- Compose `guide-me` with `domain-modeling`, replacing upstream's `grilling` dependency.
  - _Why:_ this carries Guide Me's automatic-decision behavior into the documented interview.
- Replace upstream's body, "Call the Skill tool twice, for "grilling" and "domain-modeling".", with:
  ```
  Before starting the interview, check that both the "guide-me" and "domain-modeling" skills can be loaded. If either is unavailable, show the install command for each missing one, then stop:

  - "guide-me": `npx skills add adammansfield/my-skills --skill guide-me`
  - "domain-modeling": `npx skills add adammansfield/my-skills --skill domain-modeling`

  Leave setup to the user: do not substitute another workflow or install skills automatically.

  Once both dependencies are available, load and apply them together.
  ```
  - _Why:_ "load and apply them together" is agent-neutral, so the workflow works in Codex and Claude Code without naming a host-specific tool.
  - _Why:_ checking first shows every missing install command at once, and the user stays in control of setup.
- Point the `domain-modeling` install command at this collection, whose [Domain Modeling](domain-modeling.md) adapts upstream's.
  - _Why:_ the user wants the documented interviews to depend only on skills they maintain, with upstream changes adopted through syncing.
- Add this line last, after "Once both dependencies are available, load and apply them together.":
  > During the interview, apply "domain-modeling" in conversation only; write its glossary updates and decision records once the user confirms the shared understanding.
  - _Why:_ upstream records as the interview goes. Guide Me settles many decisions without the user, and later rounds can overturn earlier ones, so waiting means only the confirmed design is written.
  - _Why:_ "in conversation only" keeps `domain-modeling` challenging terms, sharpening wording, and cross-referencing the code during the interview; only the writing waits. The accepted tradeoff is that a session abandoned before confirmation records nothing.

### Inherited behavior to preserve

- Apply both dependencies together: `guide-me` handles the interview; `domain-modeling` develops the glossary and records consequential design decisions.
- Keep `domain-modeling` a separate, model-callable skill with its supporting files.
- Keep this skill a small composition entry point, with no workflow beyond the dependency check, loading, and the recording rule.
  - _Why:_ the dependencies own their detailed workflows; Guide Me's interview and final-confirmation requirements still apply.

### Diff

Compared with [upstream commit `6634aff3416b`](https://github.com/mattpocock/skills/commit/6634aff3416b6cd9cc6ac825ab68349096ff35eb). Minus lines are upstream; plus lines are local. The sections above define intended behavior; this snapshot records the implementation and is refreshed during syncing.

#### SKILL.md

````diff
--- upstream/skills/engineering/grill-with-docs/SKILL.md
+++ skills/guide-with-docs/SKILL.md
@@ -1,7 +1,15 @@
 ---
-name: grill-with-docs
-description: A relentless interview to sharpen a plan or design, which also creates docs (ADR's and glossary) as we go.
-disable-model-invocation: true
+name: guide-with-docs
+description: Use only when called by the improve-architecture skill.
 ---
 
-Call the Skill tool twice, for "grilling" and "domain-modeling".
+Before starting the interview, check that both the "guide-me" and "domain-modeling" skills can be loaded. If either is unavailable, show the install command for each missing one, then stop:
+
+- "guide-me": `npx skills add adammansfield/my-skills --skill guide-me`
+- "domain-modeling": `npx skills add adammansfield/my-skills --skill domain-modeling`
+
+Leave setup to the user: do not substitute another workflow or install skills automatically.
+
+Once both dependencies are available, load and apply them together.
+
+During the interview, apply "domain-modeling" in conversation only; write its glossary updates and decision records once the user confirms the shared understanding.
````

#### agents/openai.yaml

````diff
--- upstream/skills/engineering/grill-with-docs/agents/openai.yaml
+++ skills/guide-with-docs/agents/openai.yaml
@@ -1,5 +1,3 @@
 interface:
-  display_name: "Grill with Docs"
-  short_description: "Grill a design and write its docs"
-policy:
-  allow_implicit_invocation: false
+  display_name: "Guide With Docs"
+  short_description: "Guide design decisions and document the domain model"
````
