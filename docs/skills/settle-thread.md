# Settle Thread

An end-of-thread check that ties off or lists the thread's loose ends and settles the T3 Code thread once none are left, so "is anything left undone here? If not, settle" gets the same answer every time.

## Invocation

Follow the implicit user-invoked pattern in [skill mechanics](../../skills/writing-for-agents/references/SKILL-MECHANICS.md#invocation), with the description `Use when the user requests "settle this thread".` Keep model invocation enabled so a project's own skills, such as one that lands a branch, can run it by name at their end. The description carries no broader "wrap up" trigger, so the model reaches it only when asked to settle.

## Behavior

- Settle only when every item of the thread's work is done, explicitly waived by the user, tracked by a durable record outside the thread, or left to a cleanup process the project names; every other item is a loose end, however small.
  - _Why:_ without a definition each agent judged for itself: threads settled while calling unpushed commits, undeleted temp folders, a scheduled task still posting into the thread, and findings whose only record was the thread "not blocking". The one thread that held back drew item-by-item answers and finished cleanly.
- Count the thread's own commits on an unpushed base as a loose end, offering to push.
  - _Why:_ pushes were wanted right after settles that skipped them, and "settle anyway" costs little when commits stay local on purpose.
- Check by command or tool call during the turn, not from memory; checks a calling skill ran earlier in the turn count as run. A check that cannot run or comes back inconclusive leaves its item a loose end.
  - _Why:_ one thread reported a clean worktree and nothing running without running anything. A skill that ends by settling, such as one that lands a branch, has just run the git checks and reported them.
- Count a PR or issue as an item's durable record only after checking its live state, and keep a watch on a PR a loose end even when that PR is the record.
  - _Why:_ a PR closed unmerged since the thread opened it records nothing, and a watch keeps posting into the thread whatever the PR's state.
- Claim only what the thread's history shows it made, matching commits by subject or patch. Ask about each item of unclear ownership in the numbered list, and leave other sessions' work out of the report unless a proposed action would touch it.
  - _Why:_ checkouts can be shared by concurrent sessions, and rebases and rewords change hashes. One report listed another session's worktree among the items found clear.
- Tie off only local, reversible cleanup unasked, reporting the space deleted temp files freed; propose every commit, push, send, filing, post, deletion of a branch with work not on origin or of a worktree, work-item change, and task stop or move. "Settle anyway" waives loose ends and approves none of these.
  - _Why:_ publishing actions and commits are the user's call, and a settle request is not approval for them. Temp folders can run to gigabytes, and one thread reported 1.8 GB without deleting it.
- Delete the thread's own local branches whose work is on origin unasked, the tip on a remote branch or every change on the base, squash merges included: detach a clean worktree of the thread's from its branch first, delete one branch per command, and report each branch with its SHA.
  - _Why:_ in one day, four of six threads that built a target asked the user to delete merged branches; the user approved every time, or ran the command handed to them when a hook refused it. A deleted branch is restored from its SHA, and a command-guard hook may allow one deletion per command only.
- Leave a worktree the harness removes once the thread is settled, such as by T3 Code's Storage cleanup when its settings show it on, to that cleanup process while it holds nothing uncommitted.
  - _Why:_ the thread's session runs inside its own worktree and cannot remove it, so the report handed the user a removal command that the setting would have run a day later anyway. The cleanup leaves the branch, which the branch rule above covers.
- Delete or stop anything, unasked or approved, by the handle the thread recorded (path, task ID, branch name, or a PID whose command line was checked), "never a port, process name or pattern", leaving shared data and the user's uncommitted edits as they are. This goes at the start of the tie-off step.
  - _Why:_ in a checkout shared by concurrent sessions, a port, process name or pattern can match another session's work.
- Report only what is not done or was done unasked: loose ends, items left undone by waiver, record or cleanup process, and what the agent tied off on its own. Leave items that are simply done out of both reports; the tool calls show the checks ran.
  - _Why:_ the user skimmed past an "Already clear" section listing commits, local installs, subagents, temp files and another session's worktree, and a list of categories checked would be skimmed the same way.
- Answer open loose ends with one numbered list a terse reply can resolve, then act, re-run every check, and settle in the same turn, asking once more only about an unclear answer. Lead the reply with the list; start each item with its proposed action, then the least context needed to decide, naming commits by subject with hashes only to tell them apart. Follow it with one line on what was tied off unasked, and keep waivers, records and cleanup processes for the settled summary unless one bears on a decision in the list. The settled summary opens with "No loose ends".
  - _Why:_ users answer such lists item by item ("push", "1. yes, remove", "I sent it"), and the list is what lets a short reply finish the thread. Leading with the decision lets the user answer from a scan.
- Leave project specifics to the project's own instructions: one generic check covers its work item, acceptance criteria, handover and deploy steps.
  - _Why:_ the skill is public; employer-specific trackers and pipelines belong in the project that uses them.
- When work continues in a new thread, named by the optional argument or in the conversation, leave that work to it, block on anything still aimed at this thread, and add a handoff: where the work lives, which base to start from, and what can be deleted.
  - _Why:_ users announce the next thread in plain words rather than by argument, and a daily scheduled task kept posting into a thread settled after its work moved on.
- Settle with `t3_thread_organize` as the last tool call; outside T3 Code, give the summary and say the thread is not settled.
  - _Why:_ settling applies when the turn ends.

## Influences

- [catch-up](https://github.com/t3dotgg/tstack/blob/b4260d887cf22bd26617cdf86847138577d46414/skills/catch-up/SKILL.md): a report the user can scan, with the recommended action first and no commit logs; cleanup strictly by recorded handle, leaving shared data and the user's edits alone; and checking a PR's live state before relying on it. Its drop-or-continue triage stays out, as does its rule that the request itself authorizes closing PRs, posting comments and force-pushing.
