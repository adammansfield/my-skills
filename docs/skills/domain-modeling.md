# Domain Modeling

Challenges and sharpens a project's domain terms as you design, and records them in its glossary and its hard-to-reverse design decisions in decision records.

## Invocation

Follow the implicit model-invoked pattern in [skill mechanics](../../skills/writing-for-agents/references/SKILL-MECHANICS.md#invocation), with the description `Use when the user wants to define or refine a project's domain terms, maintain its glossary, or record or revise a design decision.` Keep model invocation enabled: [Guide With Docs](guide-with-docs.md) and [Carry With Docs](carry-with-docs.md) load it by name, and [Improve Architecture](improve-architecture.md) checks that it is available before choosing Carry With Docs.

## Influences

- [documentation-and-adrs](https://github.com/addyosmani/agent-skills/blob/6d9652ef3c1d10676d2bd61284e66c86cd3c6b41/skills/documentation-and-adrs/SKILL.md): matching the project's existing decision-record convention before falling back to a default location, numbering and template.

## Upstream

### Sources

Matt Pocock's [domain-modeling](https://github.com/mattpocock/skills/blob/main/skills/engineering/domain-modeling/SKILL.md). The accompanying [GLOSSARY-FORMAT.md](../../skills/domain-modeling/references/GLOSSARY-FORMAT.md) and [ADR-FORMAT.md](../../skills/domain-modeling/references/ADR-FORMAT.md) come from the same directory at the baseline. Compare them separately when syncing; only `ADR-FORMAT.md` differs from upstream. The snapshot covers `SKILL.md` and `agents/openai.yaml`.

### Desired differences

- Move upstream's `GLOSSARY-FORMAT.md` and `ADR-FORMAT.md` into `references/`, and point the links in `SKILL.md` at `references/GLOSSARY-FORMAT.md` and `references/ADR-FORMAT.md`.
  - _Why:_ the repository keeps each skill's reference files in `references/`.
- Replace upstream's description with the one in [Invocation](#invocation).
  - _Why:_ the repository's implicit model-invoked pattern names the task the user wants done; upstream's names a file.
- Open "During the session" with "When a calling skill, or a skill loaded alongside this one, says when to write or which questions to put to the user, follow it over this skill's guidance."
  - _Why:_ Guide With Docs and Carry With Docs write the glossary and decision records only once the user confirms, and the interview skills they load alongside this one decide most questions without the user. Upstream's "Don't batch these up" and its ask-the-user examples would otherwise contradict them.
  - _Why:_ "this skill's guidance", not "the guidance below", so the deference also covers lazy file creation above it and the ADR bar in `ADR-FORMAT.md`.
  - _Why:_ on its own, the skill keeps upstream's inline writing, since a direct request to edit the glossary already authorizes it.
- Start `ADR-FORMAT.md` with a paragraph that looks for the project's decision-record convention (existing records, its agent instructions, and ADR tooling such as an `.adr-dir` file), matches its location, file format, filename pattern and section headings, continues its numbering "in place of the location, template and numbering below", and raises conflicting evidence "instead of adding another scheme". Matching stops there: a superseded ADR is still deleted, even where the project's convention keeps old records marked superseded. Begin upstream's location sentence with "Otherwise,". In `SKILL.md`, replace "If no `docs/adr/` exists, create it when the first ADR is needed." with "If the project keeps no decision records yet, create `docs/adr/` when the first ADR is needed."
  - _Why:_ projects this skill works in may already keep records elsewhere, such as `docs/decisions/`, and a second scheme would split them. Adapted from Addy Osmani's `documentation-and-adrs`.
  - _Why:_ the user chose upstream's lifecycle over keeping superseded records.

### Inherited behavior to preserve

- Keep the name `domain-modeling`, the display name "Domain Modeling" and every other instruction verbatim.
  - _Why:_ the user adopted upstream's workflow as written, and the shared name lets this skill stand in wherever upstream's is named.
- Keep the ADR lifecycle: when the code moves on from an ADR, write a new one listing the old approach under Considered Options, delete the old one, and delete any ADR that fails the three-part bar.
  - _Why:_ the user chose upstream's lifecycle over keeping superseded records, because Git keeps the history.
- Keep `GLOSSARY.md` free of implementation details, with the format in `GLOSSARY-FORMAT.md`.
  - _Why:_ this repository's `GLOSSARY.md` follows that format, and the skills that read it expect it.

### Diff

Compared with [upstream commit `6634aff3416b`](https://github.com/mattpocock/skills/commit/6634aff3416b6cd9cc6ac825ab68349096ff35eb). Minus lines are upstream; plus lines are local. The sections above define intended behavior; this snapshot records the implementation and is refreshed during syncing.

#### SKILL.md

````diff
--- upstream/skills/engineering/domain-modeling/SKILL.md
+++ skills/domain-modeling/SKILL.md
@@ -1,6 +1,6 @@
 ---
 name: domain-modeling
-description: Build and sharpen a project's domain model. Use when discussing codebase terminology, writing or editing a GLOSSARY.md, or recording or editing an ADR.
+description: Use when the user wants to define or refine a project's domain terms, maintain its glossary, or record or revise a design decision.
 ---
 
 # Domain Modeling
@@ -37,9 +37,11 @@
 │       └── docs/adr/
 ```
 
-Create files lazily: only when you have something to write. If no `GLOSSARY.md` exists, create one when the first term is resolved. If no `docs/adr/` exists, create it when the first ADR is needed.
+Create files lazily: only when you have something to write. If no `GLOSSARY.md` exists, create one when the first term is resolved. If the project keeps no decision records yet, create `docs/adr/` when the first ADR is needed.
 
 ## During the session
+
+When a calling skill, or a skill loaded alongside this one, says when to write or which questions to put to the user, follow it over this skill's guidance.
 
 ### Challenge against the glossary
 
@@ -59,7 +61,7 @@
 
 ### Update GLOSSARY.md inline
 
-When a term is resolved, update `GLOSSARY.md` right there. Don't batch these up: capture them as they happen. Use the format in [GLOSSARY-FORMAT.md](./GLOSSARY-FORMAT.md).
+When a term is resolved, update `GLOSSARY.md` right there. Don't batch these up: capture them as they happen. Use the format in [GLOSSARY-FORMAT.md](references/GLOSSARY-FORMAT.md).
 
 `GLOSSARY.md` should be totally devoid of implementation details. Do not treat `GLOSSARY.md` as a spec, a scratch pad, or a repository for implementation decisions. It is a glossary and nothing else.
 
@@ -71,4 +73,4 @@
 2. **Surprising without context**: a future reader will wonder "why did they do it this way?"
 3. **The result of a real trade-off**: there were genuine alternatives and you picked one for specific reasons
 
-If any of the three is missing, skip the ADR. Use the format in [ADR-FORMAT.md](./ADR-FORMAT.md).
+If any of the three is missing, skip the ADR. Use the format in [ADR-FORMAT.md](references/ADR-FORMAT.md).
````

#### agents/openai.yaml

````diff
````
