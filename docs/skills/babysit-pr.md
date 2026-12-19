# Babysit PR

Watches one pull request through CI and review, fixing what holds up, until it can report the PR ready, waiting for approval or blocked, and merges it only when explicitly asked.

## Invocation

Follow the implicit user- and model-invoked pattern in [skill mechanics](../../skills/writing-for-agents/references/SKILL-MECHANICS.md#invocation), with the description `Use when the user requests "babysit the PR" or wants to watch a pull request through CI and review.` Keep model invocation enabled so `build-and-land` can call it by name and a plain request to watch a PR selects it.

## Responsibilities

- **One readiness gate.** The skill owns the definition of ready, so `build-and-land`, which merges, and a later `build-and-hold`, which stops for the user's review, agree on when a change is safe to merge. The gate is Theo's full-send merge gate made repository-driven: the repository's own required checks, approvals and review bots decide, rather than the bots tstack names.
  - _Why:_ the roadmap asks both delivery paths to reuse one set of readiness checks. Putting the gate here, rather than in each delivery skill, means neither can drift.
- **Three reported states.** Ready, waiting for approval, or blocked, with the PR link, the head SHA assessed and the evidence for each condition. The caller decides whether to merge or hand off.
  - _Why:_ full-stop's handoff names these states; a caller that stops for review needs to say which one it stopped at.
- **Merging only on request.** A standalone run never merges. When the user or a calling skill asked for a merge, the merge is tied to the assessed head SHA, so a commit pushed after the assessment refuses it, and success is reported only after GitHub shows the PR merged.
  - _Why:_ squash and rebase merges create new commits on the base, but the check compares the PR's head before merging, so it works with any merge method.
- **Human objections stay open.** A request for changes from a human reviewer is not answered by a new push; only that reviewer withdrawing it, or the user, clears it.
- **Waiting without loops.** Use the harness's pull request watcher when it has one; this skill names none, because a host with one already says how to use it. Elsewhere, run `scripts/pr_wait.py` by full path under a monitor that wakes the agent on each line it prints, passing the PR's URL and a `--bot` for each review bot the repository runs. With no monitor either, run it until checks are green, reread reviews and mergeability, and say that later reviews were not watched.
  - _Why:_ installed skills are often links into another checkout, so a bare PR number resolved from the skill's directory would name the wrong repository.
- **`scripts/pr_wait.py` is a cross-platform port of Theo's `pr-wait`.** It keeps the events, exit codes, baseline and the rule that a second watcher on the same PR exits. It changes these things:
  - It locks with `msvcrt` on Windows and `fcntl` elsewhere, and keeps its state in `%LOCALAPPDATA%\pr_wait` on Windows and `$XDG_STATE_HOME/pr_wait` or `~/.local/state/pr_wait` elsewhere. It hashes bot summaries with SHA-256 and keys a failed check by its whole line.
    - _Why:_ upstream imports `fcntl` unconditionally, so it cannot start on Windows. The directory differs from upstream's `pr-wait` because the state format does, so running both never replays events.
  - `--until ready` follows the readiness gate above: required checks green, every expected review bot finished on the head, no unresolved thread, no review requesting changes, not a draft, not behind, and GitHub allowing the merge. Greptile and Macroscope are expected once they post; a bot named with `--bot` is expected from the start, and naming CodeRabbit makes it gate. A name that contains a known bot's name, or is part of one, means that bot, so `coderabbitai` and `rabbit` both name CodeRabbit. Any other named bot is recognized only by reviews and comments from an account GitHub marks as a bot, never by check names. A missing required approval prints one `waiting for approval` line per head and keeps watching. A `BLOCKED` merge state is blocked by a branch rule once it lasts three polls on one head in which every other condition holds; an `UNKNOWN` one is waited out. Requested changes name the reviewers and mark bots.
    - _Why:_ upstream's ready waits for Greptile or Macroscope even in a repository that runs neither, so it never ends there, and it never waits for any other bot. Only the agent can tell which bots a repository runs, so it names them. Matching a name by substring against check names or human logins would let a CI job such as `copilot-setup-steps` stand in for Copilot's review. Keeping the watcher alive on a missing approval lets a requested merge proceed when the approval arrives. Without the merge-state rules, a branch rule would leave the PR "ready" while every merge is refused; waiting three polls rides out the moments when GitHub reports `BLOCKED` while a late check or a fresh approval registers. GitHub also reports `BLOCKED` throughout a wait for CI or approval, so counting those polls would use up the grace before it is needed. Mapping a full login such as `coderabbitai` to the known bot keeps the skill's "part of its login" advice from naming a bot that never matches.
  - A head with no CI check at all counts as green once two minutes pass with none, with one event saying so.
    - _Why:_ upstream needs at least one check, so in a repository without CI it never reports green and prints nothing. Two minutes leave time for late-registering checks whatever the poll interval.
  - It exits with a message on stdout below Python 3.11.
    - _Why:_ the `py` launcher can pick an older interpreter, whose import error a monitor would never show.
  - It runs `gh` by full path with a timeout, reads text as UTF-8, and narrows GitHub's JSON field by field, treating a missing or mistyped field as empty.
    - _Why:_ these are the [Scripting](scripting.md) rules for scripts that skills ship; strict Pyright cannot check untyped JSON.
  - It is a `.py` file named `pr_wait.py`.
    - _Why:_ Windows runs scripts by extension, and Ruff rejects a hyphen in a module name. Its tests live in `tools/test_pr_wait.py` so the repository's test suite runs them; they skip below Python 3.11, the script's floor.

## Influences

- [babysit-pr](https://github.com/t3dotgg/tstack/blob/b4260d887cf22bd26617cdf86847138577d46414/skills/babysit-pr/SKILL.md): its `scripts/pr-wait` watcher, which `scripts/pr_wait.py` ports, the GitHub rate-limit fallback, one watcher per PR and no polling loops, ending a wake that needs no action silently, acting only on checks and comments newer than the latest push, verifying bot findings and separating flakes, dismissing findings with a written reason through `leaving-pr-comments`, keeping the PR small, rebasing when `BEHIND` or `DIRTY` or when base commits touch the PR's files, asking before closing an obsolete PR, and merging only when requested. Its Macroscope and CodeRabbit rules give way to the repository's configured bots.
- [full-send](https://github.com/t3dotgg/tstack/blob/b4260d887cf22bd26617cdf86847138577d46414/skills/full-send/SKILL.md): the merge gate's conditions, the usual merge method without `--admin`, and waiting until GitHub shows the PR merged under a merge queue or auto-merge.
- [full-stop](https://github.com/t3dotgg/tstack/blob/b4260d887cf22bd26617cdf86847138577d46414/skills/full-stop/SKILL.md): reporting readiness as ready, waiting on human approval or blocked, with the head SHA and evidence.
