# My skills

| Skill | Description | Adapted from |
| --- | --- | --- |
| `guide-me` | A guided design interview that makes reasonable decisions by default and asks when missing goals or priorities could change a consequential choice. | Matt Pocock's [`grilling`][matt-grilling] |
| `guide-with-docs` | `guide-me` with glossary and design decision documentation. | Matt Pocock's [`grill-with-docs`][matt-grill-with-docs] |
| `carry-me` | An agent-led design interview that accepts its own recommendations for nearly every decision and asks only when it cannot infer a goal and a wrong guess would be costly. | `guide-me` |
| `carry-with-docs` | `carry-me` with glossary and design decision documentation. | `guide-with-docs` |
| `tdd` | Build features and fix bugs one behavior at a time, with a failing test before each change and a passing test afterward. | Matt Pocock's [`tdd`][matt-tdd] |
| `review-code` | Get a fresh code review from one reviewer and a focused follow-up after fixes. Falls back to self-review if delegation is unavailable. | |
| `implement` | Turn an agreed design, spec or ticket into checked commits on the current branch. Uses `tdd` for testable behavior and `review-code` for the completed change. | |
| `council` | Review or feedback from one strong model in each of up to three model families, repeated after fixes until they are satisfied. | Theo Browne's [`council`][tstack-council] |
| `scripting` | Choose Python, TypeScript, Go, Rust or C# for a cross-platform script that a skill or repository ships, then write it on the standard library and pass a strict check before it runs. | |
| `tutor-me` | Explain a subsystem or a change plainly, at your pace: what it is, how it works and why, with diagrams built up one part at a time. | Lauren Tan's [`teach`][pstack-teach] |
| `settle-thread` | An end-of-thread check that ties off or lists the thread's loose ends and settles the T3 Code thread once none are left. | |
| `unslop` | Cut AI tells from any writing. | Lauren Tan's [`unslop`][pstack-unslop] |

## Install

```sh
npx skills add adammansfield/my-skills --skill '*'
```

[matt-grill-with-docs]: https://github.com/mattpocock/skills/blob/main/skills/engineering/grill-with-docs/SKILL.md
[matt-grilling]: https://github.com/mattpocock/skills/blob/main/skills/productivity/grilling/SKILL.md
[matt-tdd]: https://github.com/mattpocock/skills/blob/main/skills/engineering/tdd/SKILL.md
[pstack-teach]: https://github.com/cursor/plugins/blob/main/pstack/skills/teach/SKILL.md
[pstack-unslop]: https://github.com/cursor/plugins/blob/main/pstack/skills/unslop/SKILL.md
[tstack-council]: https://github.com/t3dotgg/tstack/blob/main/skills/council/SKILL.md
