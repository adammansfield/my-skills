# My Skills

Agent skills maintained in this repository, some adapted from upstream skills.

## Language

**Intent doc**:
The document in `docs/skills/` that states what a skill is for, how it is invoked and, for an adapted or influenced skill, how it relates to its upstream and influences.
_Avoid_: skill doc, design doc

**Invocation pattern**:
How a skill can be started, set by its description and metadata: explicit user-only, implicit user-invoked, implicit user- and model-invoked, implicit model-invoked, or explicit model-invoked. [Skill mechanics](skills/writing-for-agents/references/SKILL-MECHANICS.md#invocation) gives the wording for each.
_Avoid_: request phrase pattern, trigger pattern

**Trigger phrase**:
The quoted words in an implicit user-invoked description that select the skill when the user says them, as in `Use when the user requests "carry me".`
_Avoid_: request phrase, invocation phrase

**Upstream**:
Where an adapted skill comes from: an external GitHub repository, compared at a baseline commit, or an in-repo skill, compared with its current files.
_Avoid_: origin, parent skill

**Influence**:
An external skill that a skill borrowed ideas from, listed in its intent doc's `## Influences` section and pinned to the commit last reviewed. It has no Diff snapshot; syncing reports its changes and moves its pin.
_Avoid_: inspiration, secondary upstream

**Cited file**:
An upstream file other than a `SKILL.md`, such as a playbook, that an intent doc links in prose pinned to a commit. Checks compare it from its pin, and syncs move the pin.
_Avoid_: cited source, linked file

**Upstream candidate**:
A skill suite worth exploring for adaptations or inspiration. A suite can already be an upstream for one skill while remaining a candidate for others.

**Adapted skill**:
A skill derived from an upstream skill, identified by its intent doc's `## Upstream` section.
_Avoid_: upstream-backed skill, forked skill

**In-repo adaptation**:
An adapted skill whose upstream is another skill in this repository.
_Avoid_: local fork, derived skill

**Baseline**:
The external upstream commit an adapted skill was last compared with. In-repo upstreams have none.
_Avoid_: base, upstream version

**Diff snapshot**:
The recorded difference between an adapted skill's upstream source and the local skill. An external upstream's source is read at its baseline; an in-repo upstream's source is read from the working tree, or from staged files in the pre-commit check.
_Avoid_: patch, diff section

**Check record**:
The note, local to the clone and shared by its worktrees, of when each external repository was last compared, at which commit, and each skill, source and baseline or pin that comparison covered. A successful check or full sync of the repository's latest commit writes it.
_Avoid_: freshness state, sync log

**Upstream cache**:
The full bare clone of each external upstream that the snapshot tool fetches into the clone's Git common directory, shared by its worktrees, never tracked, and safe to delete.
_Avoid_: upstream checkout, upstream dir

**Skill catalog**:
Every skill, internal skill and intent doc in a tree, parsed once.
_Avoid_: inventory, registry

**Internal skill**:
A skill kept in `.agents/skills/` for every agent that works in this repository, rather than published for installation. Claude Code reaches it through the `.claude/skills` symlink to that folder.
_Avoid_: shared skill, maintenance skill, agents skill

**Workflow stage**:
The part of the development workflow that a skill serves, given in the README's Workflow stage column: Understand, Design, Build, Review, Integrate, Wrap up, End to end or Support. Skills are grouped by the work they do, not by a role or persona that does it.
_Avoid_: role, persona, phase

**Workflow step**:
A finer division of a workflow stage, used by the [skill roadmap](docs/skill-roadmap.md#workflow-comparison) to compare collections. Each step is written after its stage, as in "Design / Clarify the goal".
_Avoid_: substage

**Landing method**:
How `build-and-land` or `build-and-hold` gets a finished change onto the default branch: a pull request, the default, or a direct push, chosen by the user or the repository's agent instructions.
_Avoid_: merge mode, delivery mode
