# Diagnosing Bugs

Diagnoses a hard bug or performance regression by first building a fast check that fails on it, then reproducing, testing ranked hypotheses, fixing with a regression test and cleaning up.

## Invocation

Keep upstream's model-invoked description `Diagnosis loop for hard bugs and performance regressions. Use when the user says "diagnose"/"debug this", or reports something broken/throwing/failing/slow.` It is close to the implicit user- and model-invoked pattern in [skill mechanics](../../skills/writing-for-agents/references/SKILL-MECHANICS.md#invocation). Keep model invocation enabled, so a report of broken, failing or slow behavior selects the skill, and other skills can call `diagnosing-bugs` by name.

## Upstream

### Sources

Matt Pocock's [diagnosing-bugs](https://github.com/mattpocock/skills/blob/main/skills/engineering/diagnosing-bugs/SKILL.md). Upstream's `scripts/hitl-loop.template.sh` in the same directory is the source of the local [hitl-loop.template.py](../../skills/diagnosing-bugs/scripts/hitl-loop.template.py). Compare it separately when syncing. The snapshot covers `SKILL.md` and `agents/openai.yaml`.

### Desired differences

- Replace upstream's bash `scripts/hitl-loop.template.sh` with a Python `scripts/hitl-loop.template.py` written by [Cross-Platform Scripting](cross-platform-scripting.md). Keep its two helpers, `step` to show an instruction and wait for Enter and `capture` to store an answer under a key, its example steps between the edit markers, and its warning to capture observations only. Send prompts to stderr and print the captured answers to stdout as one JSON object. When input ends or the user stops early, print what was captured and exit 1.
  - _Why:_ bash does not run on Windows without extra tools, and the repository ships helper scripts written with Cross-Platform Scripting. JSON gives the agent output it can parse whatever the answers contain.
- In Phase 1, name the Python script in the HITL step and the agent-runnable criterion, call the step "HITL script", and give the commands that run a copy: `python3 hitl-loop.py` on macOS and Linux, `py hitl-loop.py` on Windows. Say the captured output returns as one JSON object on stdout.
  - _Why:_ Cross-Platform Scripting requires the exact command for each operating system in the instructions of a skill that ships a script.

### Inherited behavior to preserve

- Keep the name `diagnosing-bugs`, the display name "Diagnosing Bugs", the six phases in order and every other instruction verbatim.
  - _Why:_ the user adopted the skill for upstream's discipline as written.
- Keep the Phase 1 gate: no hypothesis work until one command that is red-capable, deterministic, fast and agent-runnable has been run and shown.
  - _Why:_ agents otherwise read code and jump to a theory, which is the failure the skill exists to prevent.
- Keep showing the ranked, falsifiable hypotheses to the user before testing, the tagged debug logs and their removal, and writing the regression test before the fix only at a correct seam.
  - _Why:_ these are the steps a capable agent skips by default.
- Keep a human-in-the-loop template script in `scripts/` and the instruction to drive a human through a copy of it.
  - _Why:_ Phase 1 names it as the last-resort loop when a human must act.

### Diff

Compared with [upstream commit `349eb107553f`](https://github.com/mattpocock/skills/commit/349eb107553f051004ac8fb48323ba4e0e804193). Minus lines are upstream; plus lines are local. The sections above define intended behavior; this snapshot records the implementation and is refreshed during syncing.

#### SKILL.md

````diff
--- upstream/skills/engineering/diagnosing-bugs/SKILL.md
+++ skills/diagnosing-bugs/SKILL.md
@@ -32,7 +32,7 @@
 7. **Property / fuzz loop.** If the bug is "sometimes wrong output", run 1000 random inputs and look for the failure mode.
 8. **Bisection harness.** If the bug appeared between two known states (commit, dataset, version), automate "boot at state X, check, repeat" so you can `git bisect run` it.
 9. **Differential loop.** Run the same input through old-version vs new-version (or two configs) and diff outputs.
-10. **HITL bash script.** Last resort. If a human must click, drive _them_ with `scripts/hitl-loop.template.sh` so the loop is still structured. Captured output feeds back to you.
+10. **HITL script.** Last resort. If a human must click, drive _them_ with a copy of `scripts/hitl-loop.template.py` so the loop is still structured. They run it in a terminal: `python3 hitl-loop.py` on macOS and Linux, `py hitl-loop.py` on Windows. Captured output feeds back to you as one JSON object on stdout.
 
 Build the right feedback loop, and the bug is 90% fixed.
 
@@ -61,7 +61,7 @@
 - [ ] **Red-capable**: it drives the actual bug code path and asserts the **user's exact symptom**, so it can go red on this bug and green once fixed. Not "runs without erroring"; it must be able to _catch this specific bug_.
 - [ ] **Deterministic**: same verdict every run (flaky bugs: a pinned, high reproduction rate, per above).
 - [ ] **Fast**: seconds, not minutes.
-- [ ] **Agent-runnable**: you can run it unattended; a human in the loop only via `scripts/hitl-loop.template.sh`.
+- [ ] **Agent-runnable**: you can run it unattended; a human in the loop only via `scripts/hitl-loop.template.py`.
 
 If you catch yourself reading code to build a theory before this command exists, **stop: jumping straight to a hypothesis is the exact failure this skill prevents.** No red-capable command, no Phase 2.
 
````

#### agents/openai.yaml

````diff
````
