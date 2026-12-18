# My skills

- `guide-me`: a guided design interview that makes reasonable decisions by default and asks when missing goals or priorities could change a consequential choice. Adapted from Matt Pocock's [`grilling`](https://github.com/mattpocock/skills/blob/main/skills/productivity/grilling/SKILL.md).
- `guide-with-docs`: `guide-me` with glossary and design decision documentation. Adapted from Matt Pocock's [`grill-with-docs`](https://github.com/mattpocock/skills/blob/main/skills/engineering/grill-with-docs/SKILL.md).
- `carry-me`: an agent-led design interview that accepts its own recommendations for nearly every decision and asks only when it cannot infer a goal and a wrong guess would be costly. Adapted from `guide-me`.
- `carry-with-docs`: `carry-me` with glossary and design decision documentation. Adapted from `guide-with-docs`.
- `tdd`: build features and fix bugs one behavior at a time, with a failing test before each change and a passing test afterward. Adapted from Matt Pocock's [`tdd`](https://github.com/mattpocock/skills/blob/main/skills/engineering/tdd/SKILL.md).
- `review-code`: get a fresh code review from one reviewer and a focused follow-up after fixes. Falls back to self-review if delegation is unavailable.
- `implement`: turn an agreed design, spec or ticket into checked commits on the current branch. Uses `tdd` for testable behavior and `review-code` for the completed change.
- `council`: review or feedback from one strong model in each of up to three model families, repeated after fixes until they are satisfied. Adapted from Theo Browne's [`council`](https://github.com/t3dotgg/tstack/blob/main/skills/council/SKILL.md).
- `scripting`: choose Python, TypeScript, Go, Rust or C# for a cross-platform script that a skill or repository ships, then write it on the standard library and pass a strict check before it runs.
- `tutor-me`: explain a subsystem or a change plainly, at your pace: what it is, how it works and why, with diagrams built up one part at a time. Adapted from Lauren Tan's [`teach`](https://github.com/cursor/plugins/blob/main/pstack/skills/teach/SKILL.md).
- `settle-thread`: an end-of-thread check that ties off or lists the thread's loose ends and settles the T3 Code thread once none are left.
- `unslop`: cut AI tells from any writing. Adapted from Lauren Tan's [`unslop`](https://github.com/cursor/plugins/blob/main/pstack/skills/unslop/SKILL.md).

## Install

```sh
npx skills add adammansfield/my-skills --skill '*'
```
