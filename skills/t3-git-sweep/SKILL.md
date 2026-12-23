---
name: t3-git-sweep
description: Delete the branches, backup refs and checkpoint refs that settled T3 Code threads leave in a repository, after a dry run you review.
disable-model-invocation: true
---

# T3 Git Sweep

`/t3-git-sweep [apply] [approve <item>@<sha>...]` clears what T3 Code threads leave behind in the repository of the working directory once they are settled: their branches whose work is on origin, those branches' `refs/backup/<branch>` refs, and T3's checkpoint refs. The script `scripts/sweep.mts` beside this file makes every decision, from Git and a read-only look at T3's database; you run it, recommend on what it skipped, report, and relay the user's answers.

- No argument: a **dry run**, which deletes nothing.
- `apply`: delete, and record each skipped item. An item an earlier apply run reported, in the same state, is **kept**: listed after the new ones with the date it was first reported.
- `approve <item>@<sha>...`: the user's **approval** of skipped items, each named as the report printed it. Implies `apply`. It deletes that item only while its tip is still that commit.

A reply to a report in this thread is an answer (step 4), whether `yes`, `yes, but 3 keep`, or `approve feature/fix-login@1a2b3c4d5e`.

## 1. Run

From the repository, as a command of its own, with a 10-minute timeout:

```
node <this skill's folder>/scripts/sweep.mts [--apply] [--approve <item>@<sha>]...
```

The command is the same on Windows, macOS and Linux. It needs Node 22.18 or newer; `bun` 1.4 or newer runs it too. Add `--t3-db <path>` when T3's database is not at `~/.t3/userdata/statev2.sqlite`.

Exit 1 means it stopped (the fetch failed, or T3's database changed shape): report its message and go no further. Exit 2 is a usage error in your command. An apply run also writes its output to `t3-git-sweep.txt` in the repository's Git directory.

## 2. Recommend

Each `skip <n>.` line is an item an approval can delete. Recommend **Delete** or **Keep** for each, in one line on what it holds and what decides it.

Each `kept <n>.` line is an item the user has seen: it stands at Keep. Check whether its work has since landed on origin reworked, which the script's merge test misses when the rework conflicts: search origin for its commits' subjects and any issue or work-item number in them, since its first-reported date (`git log --remotes=origin --since=<date> --grep=<…>`). A hit makes it a `skip` line to judge below, under its own number; no hit leaves it in Kept as printed.

- **Commits not on origin** (`N commits not on origin/<base>`, or no base): list them with `git log origin/<base>..<branch>`, and `git cherry origin/<base> <branch>` names those whose patch landed. Search origin for each remaining commit's subject and issue number: commits are often reworded, amended or squashed as they land, so the same work may sit there under another hash. Where a reworked version landed, `git diff <branch> origin/<base> -- <the files the branch changed>` shows what the branch has that origin lacks. Delete when origin holds every change in some form; Keep when a change is on no origin branch.
- **Backup ref no T3 thread recorded**: something other than T3 made it. Keep, unless its commit is on an origin branch (`git branch -r --contains <sha>`).

Mark each recommendation with how sure it is:

- 🤖 a blind second opinion chose the same answer. Only a Delete that loses commits on no origin branch gets one.
- 🟢 a Keep, or a Delete whose work origin holds.
- ❓ the answer hinges on what the user wants, which neither the commits nor origin show, or the second opinion chose the other answer (show both). Either way, ➡️ names the stronger answer.

The second opinion is one sub-agent with a fresh context window, given every Delete that loses commits on no origin branch in a single batch: each item's number, name, base, skip line, the two outcomes and the evidence commands above, but not your recommendations.

Done when every `skip` line has a recommendation and a marker, and every `kept` line has been searched for.

## 3. Report

A run whose output is the single `nothing to do` line is posted as that line alone. Otherwise post, in this order, each section only when it has lines:

```
**<the script's summary line>**

- 🤖 **<n>** - **Delete.** `<item>` <what it holds>; <why>.
- 🟢 **<n>** - **Keep.** `<item>` <what it holds>; <why>.

---

❓ **<n>** - `<item>` <what it holds>; <what the answer hinges on>.
  Second opinion: <the other answer and its reason, when it disagreed>

➡️ <Delete, or Keep>

**Answer:** `yes`, or `yes, but <n> keep, <n> delete`

**Kept** (`<n> delete` to delete one):
- **<n>** `<item>` <the kept line's reason>; first reported <date>

**Yours to clear:**
- <the by-hand line>

**Deleted** (restore a branch with `git branch <name> <sha>`, a backup with `git update-ref refs/backup/<name> <sha>`):
- `<branch>` `<sha>`: <thread titles>
- `refs/backup/<name>` `<sha>`
- <N> checkpoint refs of <M> threads
```

- The numbered items keep the script's numbers: the 🤖 lines, then the 🟢 lines, each in number order, then each ❓ as a block of its own after a `---`. Leave out the **Answer** line when there are none.
- **Deleted** is one line per deletion with its short SHA and the titles of the threads it leaves settled; a branch and its backup ref are one line. Sum the checkpoint-ref lines into one. Post `error:` lines whole, after the numbered items. A dry run says "Would delete".
- When the summary counts branches still in a worktree, add that T3's Storage cleanup setting removes a settled thread's worktree, after which the next sweep can delete its branch. The sweep never removes worktrees. Branches in a missing worktree wait on `git worktree prune`, which only forgets worktrees whose folders are gone; propose it.

Deletion happens only inside the script: whatever it skipped stays until an approval run, or until the user deletes it.

## 4. Answer

The user answers the latest report in one reply. A recommendation stands unless they overturn it by number, and a bare `yes` accepts every recommendation, each ❓'s ➡️ included.

Run step 1 once with `--apply` and an `--approve <item>@<sha>` for each Delete, copied from its `skip` or `kept` line. A Keep needs nothing: the next apply run lists it under Kept. Then report that run as in step 3; its numbers start again from 1.

## 5. Settle

After an apply run, approval runs included, whose report asks nothing of the user (no `skip` item, no **Yours to clear**, no `error:` line, and no exit 1), follow `settle-thread`; kept items ask nothing. A dry run never settles.
