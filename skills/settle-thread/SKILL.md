---
name: settle-thread
description: Use when the user requests "settle this thread".
---

Check this thread for **loose ends**, tie off what you can, and settle the thread when none are left. A loose end is any item of this thread's work that step 2 does not find clear, however small; settling waits on every one.

## 1. Inventory

- **This thread's work** is what its own history shows it made, started or promised: changes, commits, branches, files, tasks, questions and drafts. In a checkout shared with other sessions, match commits by subject or patch, since history may have been rewritten since the thread made them. Mark anything you cannot attribute "ownership unclear"; the rest belongs to the sessions that made it and stays out of the report unless a proposed action would touch it.
- **Handoff**: when the optional argument names the next thread's work, or the conversation says work continues in a new thread, the items that work covers belong to that thread. Anything still aimed at this one (scheduled tasks, monitors, watched pull requests) stays a loose end until moved or stopped, and the report adds a handoff.
- **A calling skill** that reported earlier in this turn has already run some checks: count those as run in step 2, and keep your report to what its report left out.

Done when every item the thread made, started or promised is listed, with anything unattributable marked "ownership unclear".

## 2. Check

Run every check with a command or tool call during this turn; an item you recall rather than check is unchecked, and an item whose check cannot run or comes back inconclusive is a loose end. An item is **clear** when it is done, explicitly waived by the user anywhere in the thread (quote the waiver), tracked by a durable record outside the thread (a work item, PR or issue whose live state you checked), or left to a cleanup process the project names.

- **Git**: uncommitted changes the thread made, including edits to gitignored files; its commits not on their base, including those awaiting the user's review; its commits on a base that is not pushed; branches, worktrees, stashes and backup refs it made. A worktree that the harness removes once the thread is settled, as T3 Code's Storage cleanup does when its settings show it on, is left to that cleanup process while it holds nothing uncommitted.
- **Running work**: background tasks, monitors, delegated agents and child threads it started; pull requests it watches, even when the pull request is the durable record; scheduled tasks that post into this thread; approval prompts waiting on the user.
- **Conversation**: questions and offers to the user still unanswered; drafts not yet sent; replies, reviews or data the thread is waiting on from someone else.
- **Project finishing steps** that the project's own instructions (`AGENTS.md`, `CLAUDE.md`, its skills) define: the work item, acceptance criteria, handover and deploy.
- **Findings** recorded only in this thread.
- **Temp files** and folders the thread created.
- **Outward actions**: anything the thread published that names branches or commits not yet pushed, such as a handover, PR or message; and pushes, posts or work-item changes it made unasked, for the user to confirm.
- **Failed or blocked actions**, such as a deletion a hook refused, each with the manual step it leaves.

Done when every category is checked and every item is clear or a loose end.

## 3. Tie off

Delete or stop anything, on your own or once approved, by the handle the thread recorded: its path, task ID or branch name, or a PID whose command line you checked, never a port, process name or pattern. Leave shared data and the user's uncommitted edits as they are.

Tie off on your own only what is local and reversible:

- Delete the temp files the thread created that nothing still needs, reporting the space freed.
- Delete the thread's own local branches whose work is on origin: the tip on a remote branch, or every change on the base, squash merges included. Detach a clean worktree of the thread's from its branch first, delete one branch per command, and report each branch with its SHA so it can be restored.
- Wait for the thread's own tasks that will finish within a few minutes.

Every other loose end gets a proposed action for the user to approve: commit, push, send, file, post, delete a branch with work not on origin or a worktree, change a work item, stop or move a task. A push of a base branch names the other sessions' commits it would publish with the thread's own.

Done when every loose end is tied off or carries a proposed action.

## 4. Report and settle

Report only what is not done or was done unasked; the checks themselves record what came back clear.

**Loose ends left**: keep the thread open and lead with one numbered list. Start each loose end with its proposed action, then give the least context the user needs to decide, naming commits by subject and adding hashes only to tell them apart; an item of unclear ownership asks whether it is this thread's. After the list, give one line on what you tied off unasked. Keep waivers, records and cleanup processes for the summary unless one bears on a decision in the list. A terse reply such as "1 yes, 2 skip, 3 done" answers it: take the approved actions, run every check again, and in that same turn settle when they come back clear, or list the loose ends the run turned up. When an answer is unclear, ask once about that item alone and act on the rest. "Settle anyway" is a waiver of every loose end and approves none of the proposed actions: go straight to the summary below, quoting it.

**None left**: open with "No loose ends", then say where the work lives, quote waivers, name the records and cleanup processes items were left to, and give one line on what you tied off unasked. When work continues in a new thread, add the handoff: where the work lives, which base to start from, and what can be deleted. Then settle with `t3_thread_organize`, `action: settle` and no `threadId`, as the last tool call of the turn. Where that tool does not exist, outside T3 Code, give the summary and say the thread is not settled.

Done when the thread is settled, or the reply lists every loose end with its proposed action.
