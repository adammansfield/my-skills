---
name: babysit-pr
description: Use when the user requests "babysit the PR" or wants to watch a pull request through CI and review.
---

# Babysit PR

Watch one pull request through CI and review until it is ready to merge, then report its readiness. Merge it only when the user or a calling skill explicitly asked for that.

## Waiting

Never write your own polling or `sleep` loop. Use one watcher per PR, and judge readiness with this skill's watcher script.

Run `<skill dir>/scripts/pr_wait.py <PR URL> [--until ready|green|any-change] [--bot NAME ...] [--no-ci] [--once]` by its full path, with `python3` on macOS and Linux and `py` on Windows (`python` where `py` is absent). Pass the PR's URL, not its number, so the watcher cannot pick up another repository from the working directory. Name each review bot the repository runs with `--bot` and part of its login, judged from its bot configuration (such as `.coderabbit.yaml`) and the reviewers on its recently merged PRs, so `ready` waits for a bot that has not posted yet. Pass `--no-ci` when the repository runs no CI on this change: no workflows in `.github/workflows` and no other CI service, or only workflows whose path filters skip the changed files. Without it, a head that shows no check for a minute stops the watcher with exit 1, so you can decide. The watcher prints one line per event. Exit 0 means the condition was met or the PR merged, 1 that it needs action, 2 bad input or another watcher already on the PR, and 3, with `--once` only, that the condition is not met yet; still act on the event lines printed before the last line, and on a last line that asks you to rerun with `--no-ci` or to run again after GitHub was unreachable. A `waiting for approval` line means only a required approval is missing.

- **In T3 Code:** run the watcher script with `--once`, which polls and exits, and handle the current checks and comments. Then call `watch_pull_request`, with `until: "merged"` when you will merge and `"checks"` otherwise, and end your turn. On each wake, run the script with `--once` again and act on its result. The first run for a PR records what already exists; every later run, even in a new session, reports what arrived since the previous run, so check whether an older event is already handled. Call `unwatch_pull_request` before handing off, blocking or asking the user a question.
- **Elsewhere, with a monitor that wakes you on each line a command prints**, such as Claude Code's Monitor tool: run the watcher script without `--once` under the monitor. On a `waiting for approval` line it keeps running until a review arrives.
- **Without either:** run the watcher script with `--until green` in the foreground, then reread the reviews, unresolved review threads and mergeability yourself. Report that reviews posted after that were not watched.

If watching fails on GitHub rate limits, check `gh api rate_limit --jq .resources.graphql` and use REST endpoints (`gh api repos/<owner>/<repo>/pulls/<n>` and `.../commits/<sha>/check-runs`) while GraphQL is low.

If a wake needs no action, end your turn without posting that you are still waiting. On every wake, carry forward what you were asked to deliver, the proof gathered so far and the work that remains.

## Reviews and CI

- Act on checks and comments newer than the latest push, and on findings from earlier pushes that are still unresolved. Verify every bot finding against the code before changing anything, and separate real breaks from CI flakes.
- Fix what holds up. Dismiss false positives and low-value asks with a written reason, using `leaving-pr-comments`, and resolve the thread only after the reply posts. A human reviewer's request for changes stays open until that reviewer withdraws it; a new push does not answer it.
- Keep the PR small: prove each fix before pushing, keep a permanent test only if it clears the repository's testing bar, and prefer deleting or narrowing code. If review fixes start growing the PR meaningfully, stop and check with the user.

## Base branch

- Fetch the base branch before assessing readiness. Rebase if GitHub reports the PR `BEHIND` or `DIRTY`, or if new base commits touch this PR's files, push with `--force-with-lease`, and prove the change again.
- If another PR makes this one obsolete, stop watching, report it and ask before closing it unless closing was authorized.

## Readiness

Assess the latest head commit. The PR is ready when all of these hold:

- Proof covers every change in the diff, including fixes made during review.
- The checks the repository requires are green; if it requires none, every check that ran is green.
- Review bots the repository runs have finished on the head, and each finding is fixed or dismissed with a reason. Ignore a bot's "needs human review" stamp when you are confident.
- No human review still requests changes, and every approval the repository requires is present.
- The PR is not a draft, and the branch is up to date with its base and mergeable.

Report one state, with the PR link, the head SHA you assessed and the evidence for each condition:

- **ready**: every condition holds.
- **waiting for approval**: only a required human approval is missing.
- **blocked**: a condition cannot pass without the user, for example the change cannot be proven, a human requested changes, a check fails for reasons outside the PR, the goal is ambiguous or the PR is obsolete.

Assess again after every push. If merging was requested and only approval is missing, keep watching while the watcher wakes on reviews. Otherwise stop watching when you report.

## Merging

Merge only when the user or a calling skill explicitly asked for it, and only when the PR is ready:

- Use the repository's usual merge method, never an admin bypass.
- Tie the merge to the head SHA you assessed, with `gh pr merge --match-head-commit <sha>`, or in T3 Code `pull_request_merge` with `expectedHeadSha`, so that a commit pushed after the assessment stops it. If the merge is refused, assess again.
- With a merge queue or auto-merge, wait until GitHub shows the PR merged.
- Report the merge commit GitHub created.

Without a merge request, stop watching and report that the PR is ready.
