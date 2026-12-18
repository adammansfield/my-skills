# My skills

- **Guide Me** (`guide-me`): a guided design interview that makes reasonable decisions by default and asks when missing goals or priorities could change a consequential choice.
- **Guide With Docs** (`guide-with-docs`): Guide Me with glossary and design decision documentation. Requires Matt Pocock's separately installed [`domain-modeling`](https://github.com/mattpocock/skills) skill.
- **Carry Me** (`carry-me`): an agent-led design interview that accepts its own recommendations for nearly every decision and asks only when it cannot infer a goal and a wrong guess would be costly.
- **Carry With Docs** (`carry-with-docs`): Carry Me with glossary and design decision documentation. Requires Matt Pocock's separately installed [`domain-modeling`](https://github.com/mattpocock/skills) skill.
- **TDD** (`tdd`): build features and fix bugs one behavior at a time, with a failing test before each change and a passing test afterward.
- **Review Code** (`review-code`): get a fresh code review from one reviewer and a focused follow-up after fixes. Falls back to self-review if delegation is unavailable.
- **Implement** (`implement`): turn an agreed design, spec or ticket into checked commits on the current branch. Uses `tdd` for testable behavior and `review-code` for the completed change.
- **Council** (`council`): review or feedback from one strong model in each of up to three model families, repeated after fixes until they are satisfied.
- **Scripting** (`scripting`): choose Python, TypeScript, Go, Rust or C# for a cross-platform script that a skill or repository ships, then write it on the standard library and pass a strict check before it runs.
- **Tutor Me** (`tutor-me`): explain a subsystem or a change plainly, at your pace: what it is, how it works and why, with diagrams built up one part at a time.
- **Settle Thread** (`settle-thread`): an end-of-thread check that ties off or lists the thread's loose ends and settles the T3 Code thread once none are left.
- **Unslop** (`unslop`): cut AI tells from any writing.

## Install

```sh
npx skills add adammansfield/my-skills --skill '*'
npx skills add mattpocock/skills --skill domain-modeling
```
