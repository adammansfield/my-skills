# My skills

My repository of agent skills for each stage of a development workflow. Many adapt or are influenced by skills in other collections. Its tooling records how each skill differs from its sources, checks those sources for changes and adopts the ones worth keeping.

| Workflow stage | Skill | Description | Builds on |
| --- | --- | --- | --- |
| Understand | `tutor-me` | Explain a subsystem or a change plainly, at your pace: what it is, how it works and why, with diagrams built up one part at a time. | Lauren Tan's [`teach`][pstack-teach] |
| Design | `carry-me` | An agent-led design interview that accepts its own recommendations for nearly every decision and asks only when it cannot infer a goal and a wrong guess would be costly. | `guide-me` |
| Design | `carry-with-docs` | `carry-me` with glossary and design decision documentation. | `guide-with-docs` |
| Design | `guide-me` | A guided design interview that makes reasonable decisions by default and asks when missing goals or priorities could change a consequential choice. | Matt Pocock's [`grilling`][matt-grilling] |
| Design | `guide-with-docs` | `guide-me` with glossary and design decision documentation. | Matt Pocock's [`grill-with-docs`][matt-grill-with-docs] |
| Build | `diagnosing-bugs` | Diagnose a hard bug or performance regression by building a fast check that fails on it before testing any hypothesis. | Matt Pocock's [`diagnosing-bugs`][matt-diagnosing-bugs] |
| Build | `implement` | Turn an agreed design, spec or ticket into checked commits on the current branch. Uses `tdd` for testable behavior and `review-code` for the completed change. | Matt Pocock's [`implement`][matt-implement] (influence) |
| Build | `tdd` | Build features and fix bugs one behavior at a time, with a failing test before each change and a passing test afterward. | Matt Pocock's [`tdd`][matt-tdd] (influence) |
| Review | `council` | Review or feedback from one strong model in each of up to three model families, repeated after fixes until they are satisfied. | Theo Browne's [`council`][tstack-council] |
| Review | `review-code` | Get a fresh code review from one reviewer and a focused follow-up after fixes. Falls back to self-review if delegation is unavailable. | Theo Browne's [`sol-loop`][tstack-sol-loop] (influence) |
| Integrate | `babysit-pr` | Watch a pull request through CI and review, fixing what holds up, until it is ready, waiting for approval or blocked. Merges only when asked. | Theo Browne's [`babysit-pr`][tstack-babysit-pr] (influence) |
| Integrate | `file-pr` | Open a concise pull request that leads with the problem and shows how the change was proven. | Theo Browne's [`file-pr`][tstack-file-pr] |
| Integrate | `leaving-pr-comments` | Mark each comment an agent posts on GitHub with the model that wrote it on your behalf, and keep the comment short and grounded. | Theo Browne's [`leaving-pr-comments`][tstack-leaving-pr-comments] |
| Wrap up | `settle-thread` | An end-of-thread check that ties off or lists the thread's loose ends and settles the T3 Code thread once none are left. | |
| End to end | `build-and-land` | Say "build and land", "cook and land" or "take it all the way" to take a task to a merged pull request unattended: `carry-me` if the scope is open, then `implement`, `file-pr`, `babysit-pr`, the merge and `settle-thread`. | Theo Browne's [`full-send`][tstack-full-send] (influence) |
| Support | `cross-platform-scripting` | Choose Python, TypeScript, Go, Rust or C# for a cross-platform script that a skill or repository ships, then write it on the standard library and pass a strict check before it runs. | |
| Support | `unslop` | Cut AI tells from any writing. | Lauren Tan's [`unslop`][pstack-unslop] |
| Support | `writing-for-agents` | Write skills, `AGENTS.md` files and other documents agents read, so the agent follows the same process every run. | Matt Pocock's [`writing-for-agents`][matt-writing-for-agents] |

## Install

```sh
npx skills add adammansfield/my-skills --skill '*'
```

## Development

Work with an agent in this checkout. It follows [AGENTS.md](AGENTS.md).

- **Set up:** run `git config core.hooksPath .githooks` once per clone. On Windows, turn on Developer Mode and clone with `git clone -c core.symlinks=true` so Claude Code finds the internal skills.
- **Adapt a skill:** ask it to adapt one, as in "adapt unslop from Lauren Tan's pstack". Say "explore upstreams" to look for candidates first.
- **Update from upstream:** say "sync upstreams". Agents also check upstream every 30 days on their own.
- **Check upstream weekly:** in a T3 Code thread in this checkout, say "schedule upstream checks". The agent proposes a day and time, creates the scheduled task, and runs it once. Say it again to change the time.
- **Use your edits locally:** say "link skills".
- **See which skills you use:** say "report skill usage".

[matt-diagnosing-bugs]: https://github.com/mattpocock/skills/blob/main/skills/engineering/diagnosing-bugs/SKILL.md
[matt-grill-with-docs]: https://github.com/mattpocock/skills/blob/main/skills/engineering/grill-with-docs/SKILL.md
[matt-grilling]: https://github.com/mattpocock/skills/blob/main/skills/productivity/grilling/SKILL.md
[matt-implement]: https://github.com/mattpocock/skills/blob/main/skills/engineering/implement/SKILL.md
[matt-tdd]: https://github.com/mattpocock/skills/blob/main/skills/engineering/tdd/SKILL.md
[matt-writing-for-agents]: https://github.com/mattpocock/skills/blob/main/skills/productivity/writing-for-agents/SKILL.md
[pstack-teach]: https://github.com/cursor/plugins/blob/main/pstack/skills/teach/SKILL.md
[pstack-unslop]: https://github.com/cursor/plugins/blob/main/pstack/skills/unslop/SKILL.md
[tstack-babysit-pr]: https://github.com/t3dotgg/tstack/blob/main/skills/babysit-pr/SKILL.md
[tstack-council]: https://github.com/t3dotgg/tstack/blob/main/skills/council/SKILL.md
[tstack-file-pr]: https://github.com/t3dotgg/tstack/blob/main/skills/file-pr/SKILL.md
[tstack-full-send]: https://github.com/t3dotgg/tstack/blob/main/skills/full-send/SKILL.md
[tstack-leaving-pr-comments]: https://github.com/t3dotgg/tstack/blob/main/skills/leaving-pr-comments/SKILL.md
[tstack-sol-loop]: https://github.com/t3dotgg/tstack/blob/main/skills/sol-loop/SKILL.md
