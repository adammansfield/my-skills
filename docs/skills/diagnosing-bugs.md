# Diagnosing Bugs

Diagnoses a hard bug or performance regression by first building a fast check that fails on it, then reproducing, testing ranked hypotheses, fixing with a regression test and cleaning up.

## Invocation

Keep upstream's model-invoked description `Diagnosis loop for hard bugs and performance regressions. Use when the user says "diagnose"/"debug this", or reports something broken/throwing/failing/slow.` It is close to the implicit user- and model-invoked pattern in `AGENTS.md`. Keep model invocation enabled, so a report of broken, failing or slow behavior selects the skill, and other skills can call `diagnosing-bugs` by name.

## Upstream

### Sources

Matt Pocock's [diagnosing-bugs](https://github.com/mattpocock/skills/blob/main/skills/engineering/diagnosing-bugs/SKILL.md). The accompanying [hitl-loop.template.sh](../../skills/diagnosing-bugs/scripts/hitl-loop.template.sh) comes unchanged from the same directory at the baseline. Compare it separately when syncing. The snapshot covers `SKILL.md` and `agents/openai.yaml`.

### Desired differences

- None yet. The skill is adopted unchanged so that later local changes start from a recorded baseline.
  - _Why:_ the user relies on the skill as upstream wrote it and wants it versioned with the other skills, safe from global reinstalls.

### Inherited behavior to preserve

- Keep the name `diagnosing-bugs`, the display name "Diagnosing Bugs", the six phases in order and every instruction verbatim.
  - _Why:_ the user adopted the skill for upstream's discipline as written.
- Keep the Phase 1 gate: no hypothesis work until one command that is red-capable, deterministic, fast and agent-runnable has been run and shown.
  - _Why:_ agents otherwise read code and jump to a theory, which is the failure the skill exists to prevent.
- Keep showing the ranked, falsifiable hypotheses to the user before testing, the tagged debug logs and their removal, and writing the regression test before the fix only at a correct seam.
  - _Why:_ these are the steps a capable agent skips by default.
- Keep the human-in-the-loop script at `scripts/hitl-loop.template.sh` and the instruction to drive a human through it.
  - _Why:_ Phase 1 names it as the last-resort loop when a human must act.

### Diff

Compared with [upstream commit `349eb107553f`](https://github.com/mattpocock/skills/commit/349eb107553f051004ac8fb48323ba4e0e804193). Minus lines are upstream; plus lines are local. The sections above define intended behavior; this snapshot records the implementation and is refreshed during syncing.

#### SKILL.md

````diff
````

#### agents/openai.yaml

````diff
````
