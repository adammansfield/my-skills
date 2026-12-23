# My skills

My repository of agent skills for each stage of a development workflow. Many adapt or are influenced by skills in other collections. Its tooling records how each skill differs from its sources, checks those sources for changes and adopts the ones worth keeping.

| Workflow stage | Skill | Description | Builds on |
| --- | --- | --- | --- |
| Understand | [`tutor-me`][tutor-me] | Explain a subsystem or a change plainly and at your pace, with diagrams built up one part at a time. | Lauren Tan's [`teach`][pstack-teach] |
| Design | [`carry-me`][carry-me] | An agent-led design interview that makes nearly every decision itself and asks only when a wrong guess would be costly, or, in guide mode, asks you at the consequential choices. | Matt Pocock's [`grilling`][matt-grilling] (influence) |
| Design | [`carry-with-docs`][carry-with-docs] | `carry-me` with glossary and design decision documentation. | Matt Pocock's [`grill-with-docs`][matt-grill-with-docs] |
| Design | [`domain-modeling`][domain-modeling] | Challenge a project's domain terms as you design, and record them in its glossary and its hard-to-reverse decisions in decision records. | Matt Pocock's [`domain-modeling`][matt-domain-modeling] |
| Design | [`improve-architecture`][improve-architecture] | Survey existing code for structural improvements, then design the ones you pick. | Matt Pocock's [`improve-codebase-architecture`][matt-improve-codebase-architecture] (influence) |
| Build | [`diagnosing-bugs`][diagnosing-bugs] | Diagnose a hard bug or performance regression by building a fast check that fails on it before testing any hypothesis. | Matt Pocock's [`diagnosing-bugs`][matt-diagnosing-bugs] |
| Build | [`implement`][implement] | Turn an agreed design, spec or ticket into checked commits on the current branch, writing a failing test before each testable change. | Matt Pocock's [`implement`][matt-implement] (influence) |
| Review | [`council`][council] | Get review or feedback from strong models in up to three model families, repeated after fixes until they are satisfied. | Theo Browne's [`council`][tstack-council] |
| Review | [`review-code`][review-code] | Get a fresh code review from one reviewer, with a focused follow-up after fixes. | Theo Browne's [`sol-loop`][tstack-sol-loop] (influence) |
| Integrate | [`babysit-pr`][babysit-pr] | Watch a pull request through CI and review, fixing what holds it up, until it is ready or blocked. | Theo Browne's [`babysit-pr`][tstack-babysit-pr] (influence) |
| Integrate | [`file-pr`][file-pr] | Open a concise pull request that leads with the problem and shows how the change was proven. | Theo Browne's [`file-pr`][tstack-file-pr] |
| Integrate | [`leaving-pr-comments`][leaving-pr-comments] | Keep the GitHub comments an agent posts for you short and grounded, each marked with the model that wrote it. | Theo Browne's [`leaving-pr-comments`][tstack-leaving-pr-comments] |
| Wrap up | [`settle-thread`][settle-thread] | Tie off or list a thread's loose ends, then settle the T3 Code thread once none are left. | Theo Browne's [`catch-up`][tstack-catch-up] (influence) |
| Wrap up | [`t3-git-sweep`][t3-git-sweep] | Delete the branches, backup refs and checkpoint refs that settled T3 Code threads leave in a repository. | |
| End to end | [`build-and-hold`][build-and-hold] | Take a task unattended to a change ready to land, as a pull request or a local branch, then hold it for your review. | `build-and-land` |
| End to end | [`build-and-land`][build-and-land] | Take a task to the default branch unattended, through a merged pull request or, where the repository asks for it, a direct push. | Theo Browne's [`full-send`][tstack-full-send] (influence) |
| Support | [`cross-platform-scripting`][cross-platform-scripting] | Pick a language for a cross-platform script that a skill or repository ships, and write it on the standard library with strict checks. | |
| Support | [`unslop`][unslop] | Cut AI tells from any writing. | Lauren Tan's [`unslop`][pstack-unslop] |
| Support | [`writing-for-agents`][writing-for-agents] | Write skills, `AGENTS.md` files and other documents agents read, so the agent follows the same process every run. | Matt Pocock's [`writing-for-agents`][matt-writing-for-agents] |

## Install

```sh
npx skills add adammansfield/my-skills --skill '*'
```

## Development

Work with an agent in this checkout. It follows [AGENTS.md](AGENTS.md).

- **Set up:** install [uv](https://docs.astral.sh/uv/), then run `git config core.hooksPath .githooks` and `npm ci` once per clone. On Windows, turn on Developer Mode and clone with `git clone -c core.symlinks=true` so Claude Code finds the internal skills.
- **Adapt a skill:** ask it to adapt one, as in "adapt unslop from Lauren Tan's pstack". Say "explore upstreams" to look for candidates first.
- **Update from upstream:** say "sync upstreams". Agents also check upstream every 30 days on their own.
- **Check upstream weekly:** in a T3 Code thread in this checkout, say "schedule upstream checks". The agent proposes a day and time, creates the scheduled task, and runs it once. Say it again to change the time.
- **Use your edits locally:** say "link skills".
- **See which skills you use:** say "report skill usage".
- **Assess skill results** by asking to "evaluate skill effectiveness" or to test a skill change before pushing.

[babysit-pr]: https://github.com/adammansfield/my-skills/blob/main/skills/babysit-pr/SKILL.md
[build-and-hold]: https://github.com/adammansfield/my-skills/blob/main/skills/build-and-hold/SKILL.md
[build-and-land]: https://github.com/adammansfield/my-skills/blob/main/skills/build-and-land/SKILL.md
[carry-me]: https://github.com/adammansfield/my-skills/blob/main/skills/carry-me/SKILL.md
[carry-with-docs]: https://github.com/adammansfield/my-skills/blob/main/skills/carry-with-docs/SKILL.md
[council]: https://github.com/adammansfield/my-skills/blob/main/skills/council/SKILL.md
[cross-platform-scripting]: https://github.com/adammansfield/my-skills/blob/main/skills/cross-platform-scripting/SKILL.md
[diagnosing-bugs]: https://github.com/adammansfield/my-skills/blob/main/skills/diagnosing-bugs/SKILL.md
[domain-modeling]: https://github.com/adammansfield/my-skills/blob/main/skills/domain-modeling/SKILL.md
[file-pr]: https://github.com/adammansfield/my-skills/blob/main/skills/file-pr/SKILL.md
[implement]: https://github.com/adammansfield/my-skills/blob/main/skills/implement/SKILL.md
[improve-architecture]: https://github.com/adammansfield/my-skills/blob/main/skills/improve-architecture/SKILL.md
[leaving-pr-comments]: https://github.com/adammansfield/my-skills/blob/main/skills/leaving-pr-comments/SKILL.md
[review-code]: https://github.com/adammansfield/my-skills/blob/main/skills/review-code/SKILL.md
[settle-thread]: https://github.com/adammansfield/my-skills/blob/main/skills/settle-thread/SKILL.md
[t3-git-sweep]: https://github.com/adammansfield/my-skills/blob/main/skills/t3-git-sweep/SKILL.md
[tutor-me]: https://github.com/adammansfield/my-skills/blob/main/skills/tutor-me/SKILL.md
[unslop]: https://github.com/adammansfield/my-skills/blob/main/skills/unslop/SKILL.md
[writing-for-agents]: https://github.com/adammansfield/my-skills/blob/main/skills/writing-for-agents/SKILL.md

[matt-diagnosing-bugs]: https://github.com/mattpocock/skills/blob/main/skills/engineering/diagnosing-bugs/SKILL.md
[matt-domain-modeling]: https://github.com/mattpocock/skills/blob/main/skills/engineering/domain-modeling/SKILL.md
[matt-grill-with-docs]: https://github.com/mattpocock/skills/blob/main/skills/engineering/grill-with-docs/SKILL.md
[matt-grilling]: https://github.com/mattpocock/skills/blob/main/skills/productivity/grilling/SKILL.md
[matt-implement]: https://github.com/mattpocock/skills/blob/main/skills/engineering/implement/SKILL.md
[matt-improve-codebase-architecture]: https://github.com/mattpocock/skills/blob/main/skills/engineering/improve-codebase-architecture/SKILL.md
[matt-writing-for-agents]: https://github.com/mattpocock/skills/blob/main/skills/productivity/writing-for-agents/SKILL.md
[pstack-teach]: https://github.com/cursor/plugins/blob/main/pstack/skills/teach/SKILL.md
[pstack-unslop]: https://github.com/cursor/plugins/blob/main/pstack/skills/unslop/SKILL.md
[tstack-babysit-pr]: https://github.com/t3dotgg/tstack/blob/main/skills/babysit-pr/SKILL.md
[tstack-catch-up]: https://github.com/t3dotgg/tstack/blob/main/skills/catch-up/SKILL.md
[tstack-council]: https://github.com/t3dotgg/tstack/blob/main/skills/council/SKILL.md
[tstack-file-pr]: https://github.com/t3dotgg/tstack/blob/main/skills/file-pr/SKILL.md
[tstack-full-send]: https://github.com/t3dotgg/tstack/blob/main/skills/full-send/SKILL.md
[tstack-leaving-pr-comments]: https://github.com/t3dotgg/tstack/blob/main/skills/leaving-pr-comments/SKILL.md
[tstack-sol-loop]: https://github.com/t3dotgg/tstack/blob/main/skills/sol-loop/SKILL.md
