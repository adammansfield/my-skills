# Settle Thread

An end-of-thread check that ties off or lists the thread's loose ends and settles the T3 Code thread once none are left, so "is anything left undone here? If not, settle" gets the same answer every time.

## Invocation

Follow the implicit user-invoked pattern in [skill mechanics](../../skills/writing-for-agents/references/SKILL-MECHANICS.md#invocation), with the description `Use when the user requests "settle this thread".` Keep model invocation enabled so a project's own skills, such as one that lands a branch, can run it by name at their end. The description carries no broader "wrap up" trigger, so the model reaches it only when asked to settle.

## Behavior

- Settle only when every item of the thread's work is done, explicitly waived by the user, tracked by a durable record outside the thread, or left to a cleanup process the project names; every other item is a loose end, however small.
  - _Why:_ without a definition each agent judged for itself: threads settled while calling unpushed commits, undeleted temp folders, a scheduled task still posting into the thread, and findings whose only record was the thread "not blocking". The one thread that held back drew item-by-item answers and finished cleanly.
- Count the thread's own commits on an unpushed base as a loose end, offering to push.
  - _Why:_ pushes were wanted right after settles that skipped them, and "settle anyway" costs little when commits stay local on purpose.
- Check by command or tool call during the turn, not from memory; checks a calling skill ran earlier in the turn count as run.
  - _Why:_ one thread reported a clean worktree and nothing running without running anything. A skill that ends by settling, such as one that lands a branch, has just run the git checks and reported them.
- Claim only what the thread's history shows it made, matching commits by subject or patch, and list anything unattributable as "ownership unclear".
  - _Why:_ checkouts can be shared by concurrent sessions, and rebases and rewords change hashes.
- Tie off only local, reversible cleanup unasked, reporting the space deleted temp files freed; propose every commit, push, send, filing, post, deletion of branches or worktrees, work-item change, and task stop or move. "Settle anyway" waives loose ends and approves none of these.
  - _Why:_ publishing actions and commits are the user's call, and a settle request is not approval for them. Temp folders can run to gigabytes, and one thread reported 1.8 GB without deleting it.
- Answer open loose ends with one numbered list a terse reply can resolve, then act, re-run every check, and settle in the same turn, asking once more only about an unclear answer.
  - _Why:_ users answer such lists item by item ("push", "1. yes, remove", "I sent it"), and the list is what lets a short reply finish the thread.
- Leave project specifics to the project's own instructions: one generic check covers its work item, acceptance criteria, handover and deploy steps.
  - _Why:_ the skill is public; employer-specific trackers and pipelines belong in the project that uses them.
- When work continues in a new thread, named by the optional argument or in the conversation, leave that work to it, block on anything still aimed at this thread, and add a handoff: where the work lives, which base to start from, and what can be deleted.
  - _Why:_ users announce the next thread in plain words rather than by argument, and a daily scheduled task kept posting into a thread settled after its work moved on.
- Settle with `t3_thread_organize` as the last tool call; outside T3 Code, give the summary and say the thread is not settled.
  - _Why:_ settling applies when the turn ends.
