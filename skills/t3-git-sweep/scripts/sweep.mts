#!/usr/bin/env node
// Sweeps what T3 Code leaves behind in the Git repository of the working directory: the branches
// and `refs/backup/<branch>` refs of settled threads whose work is on origin, and T3's checkpoint
// refs. It never removes worktrees; T3's Storage cleanup does that, and a branch still checked
// out waits for it.
//
//   node sweep.mts [--apply] [--approve <item>@<sha>]... [--t3-db <statev2.sqlite>] [--repo <dir>]
//
// Without --apply or --approve nothing changes, though the fetch updates origin's
// remote-tracking refs and the merge test writes loose objects. It only reads T3's database, and
// stops before changing anything when the tables or keys it reads are missing.
//
// A thread is done when settled, archived or deleted; an item is released 24 h after every
// thread naming it, or that thread's root, is done. A thread never settled holds its items.
//
// - Branch: one a thread of this repository's T3 project recorded with a worktree, whatever its
//   prefix, never a base. Deleted when released, checked out in no worktree, and merged: its tip
//   on an origin base, every commit on `origin/<base>` (`git cherry`), merging it into
//   `origin/<base>` gives origin's own tree, or its commits split into runs that each match a
//   squash commit on `origin/<base>` by patch-id. Its base is `branch.<b>.t3-merge-base`, else
//   origin's default branch; `t3GitSweep.base` adds bases a tip may be on.
// - Backup ref: deleted with its branch, or once its branch is gone and released.
// - Checkpoint ref: a thread's, in either layout, once released and its worktree is gone; a
//   current-layout ref of no thread once its commit is 24 h old. Old-layout refs of no known
//   thread are left for the user.
//
// An approval names a skipped item and the tip the report showed, as printed; it lifts the merged
// and ownership checks for that item alone, and only while its tip is unchanged.

import { spawnSync } from "node:child_process";
import { existsSync, readdirSync, readFileSync, realpathSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { fileURLToPath } from "node:url";

// How long a done thread's items, and a checkpoint ref of no thread, are left alone.
const HoldMs = 24 * 60 * 60 * 1000;
const GitTimeoutMs = 10 * 60 * 1000;
// The status `gitAfterDeleting` gives git that failed to start or was stopped partway.
export const GitUnfinished = -1;
// The T3 tables, columns and payload keys this script reads.
const ThreadTable = "orchestration_v2_projection_threads";
const ThreadColumns = ["thread_id", "project_id", "title", "archived_at", "deleted_at", "payload_json"];
const PayloadKeys = ["branch", "worktreePath", "settledOverride", "settledAt", "lineage"];
const ProjectTable = "projection_projects";
const ProjectColumns = ["project_id", "workspace_root"];
const CheckpointTable = "orchestration_v2_projection_checkpoints";
const CheckpointColumns = ["thread_id", "payload_json"];
const CheckpointPrefix = "refs/t3/orchestration-v2/checkpoints/";
const LegacyCheckpointPrefix = "refs/t3/checkpoints/";
const StateFile = "t3-git-sweep.json";
const OutputFile = "t3-git-sweep.txt";

export type Done = { kind: "deleted" | "archived" | "settled"; at: number };

// A T3 thread, reduced to what decides whether it holds a branch or checkpoint refs.
export type Thread = {
  id: string;
  title: string;
  // The real path of the thread's project folder.
  projectRoot: string | null;
  parentId: string | null;
  // The root of its lineage, as T3 records it.
  rootId: string | null;
  branch: string | null;
  worktreePath: string | null;
  done: Done | null;
};

export type Hold = { kind: "active" } | { kind: "waiting"; until: number } | { kind: "released" };

export type CheckpointRef = { ref: string; committedAt: number };

// The checkpoint refs of one thread, or of no thread, that the sweep deletes.
export type CheckpointRelease = { thread: Thread | null; refs: string[]; reason: string };

// Failure that stops the sweep before it changes anything more.
export class SweepError extends Error {}

// The branches threads of the repository at `repoRoot` recorded with a worktree, never a base.
export function ownedBranches(threads: Iterable<Thread>, repoRoot: string, bases: string[]): Set<string> {
  const names = new Set<string>();
  for (const t of threads) {
    if (!t.branch || !t.worktreePath || !t.projectRoot || bases.includes(t.branch)) continue;
    if (isSameOrUnder(t.projectRoot, repoRoot)) names.add(t.branch);
  }
  return names;
}

// Whether the threads naming an item hold it: a deleted thread by its deletion, any other by its
// root thread.
export function holdOf(naming: Thread[], threads: Map<string, Thread>, asOf: number): Hold {
  let latest = -Infinity;
  for (const t of naming) {
    const done = doneOf(t, threads);
    if (!done) return { kind: "active" };
    latest = Math.max(latest, done.at);
  }
  const until = latest + HoldMs;
  return until > asOf ? { kind: "waiting", until } : { kind: "released" };
}

// Which checkpoint refs to delete, one release per thread in the order of `refs`, and the
// old-layout refs naming no known thread. `owners` maps a current-layout ref to its thread id;
// `live` holds normalised paths of the worktrees still there.
export function planCheckpoints(
  refs: CheckpointRef[],
  owners: Map<string, string>,
  threads: Map<string, Thread>,
  live: Set<string>,
  asOf: number,
): { releases: CheckpointRelease[]; unmatched: string[] } {
  const releases = new Map<string | null, CheckpointRelease>();
  const unmatched: string[] = [];
  const release = (thread: Thread | null, ref: string, reason: string) => {
    const key = thread?.id ?? null;
    if (!releases.has(key)) releases.set(key, { thread, refs: [], reason });
    releases.get(key)!.refs.push(ref);
  };

  for (const { ref, committedAt } of refs) {
    let thread: Thread | undefined;
    if (ref.startsWith(LegacyCheckpointPrefix)) {
      thread = legacyOwner(ref, threads);
      if (!thread) {
        unmatched.push(ref);
        continue;
      }
    } else {
      const ownerId = owners.get(ref);
      thread = ownerId === undefined ? undefined : threads.get(ownerId);
      if (!thread) {
        if (asOf - committedAt >= HoldMs) release(null, ref, "no T3 thread, committed over 24 h ago");
        continue;
      }
    }
    const done = doneOf(thread, threads);
    if (!done || asOf - done.at < HoldMs) continue;
    const worktree = thread.worktreePath ?? rootOf(thread, threads).worktreePath;
    if (worktree && live.has(norm(worktree))) continue;
    release(thread, ref, `${done.kind} ${formatTime(done.at).slice(0, 10)}, no worktree`);
  }
  return { releases: [...releases.values()], unmatched };
}

// The thread an old-layout ref `refs/t3/checkpoints/<base64url thread id>/turn/<n>` names.
function legacyOwner(ref: string, threads: Map<string, Thread>): Thread | undefined {
  const encoded = ref.slice(LegacyCheckpointPrefix.length).split("/")[0] ?? "";
  const id = Buffer.from(encoded, "base64url").toString("utf8");
  if (Buffer.from(id, "utf8").toString("base64url") !== encoded) return undefined;
  return threads.get(id);
}

function doneOf(thread: Thread, threads: Map<string, Thread>): Done | null {
  return thread.done?.kind === "deleted" ? thread.done : rootOf(thread, threads).done;
}

// The root of a thread's lineage: the one T3 recorded, else as far up as the threads known reach.
function rootOf(thread: Thread, threads: Map<string, Thread>): Thread {
  const recorded = thread.rootId === null ? undefined : threads.get(thread.rootId);
  if (recorded) return recorded;
  const seen = new Set([thread.id]);
  let root = thread;
  while (root.parentId && !seen.has(root.parentId)) {
    const parent = threads.get(root.parentId);
    if (!parent) break;
    seen.add(parent.id);
    root = parent;
  }
  return root;
}

// --- The sweep -------------------------------------------------------------------------------

type Options = { apply: boolean; approvals: Map<string, string>; t3Db: string; cwd: string };

// One entry of `git worktree list --porcelain`.
export type Worktree = { path: string; branch: string | null; prunable: boolean };

// What the sweep reads from the repository before it deletes anything.
export type RepoState = {
  // The real path of the main worktree.
  root: string;
  // The branches never swept: origin's default, `t3GitSweep.base` and every `t3-merge-base`.
  bases: string[];
  defaultBase: string | null;
  // The bases on origin, freshly fetched.
  onOrigin: string[];
  // Each branch's `branch.<b>.t3-merge-base`.
  mergeBases: Map<string, string>;
  heads: Map<string, string>;
  backups: Map<string, string>;
  // The main worktree first.
  worktrees: Worktree[];
  // The branches a rebase or bisect in progress returns to or will update.
  rebasing: Set<string>;
  checkpoints: CheckpointRef[];
};

export type Merged = { reason: string } | { skip: string; signature: string };

export type GitResult = { status: number; stderr: string };

// The git commands the sweep runs per item, only for the items that reach them.
export type GitActions = {
  // Whether a branch's work is on origin; throws a SweepError when git fails.
  merged(branch: string, base: string | null, onOrigin: string[]): Merged;
  deleteRef(ref: string, sha: string): GitResult;
  removeSettings(branch: string): GitResult;
  deleteRefs(refs: string[]): GitResult;
};

// A skipped item: `signature` changes when its state does, which reports it again. `token` is how
// an approval names it; a skip without one is the user's to clear by hand.
export type Skip = { key: string; signature: string; line: string; token: string | null };

export type Run = {
  apply: boolean;
  now: number;
  actions: string[];
  skips: Skip[];
  errors: string[];
  approvals: Map<string, string>;
  usedApprovals: Set<string>;
  held: number;
  onWorktree: number;
  missingWorktree: number;
  waiting: number[];
  checkpointRefs: number;
  checkpointOwners: number;
};

// Runs the sweep with the command line's arguments and returns its exit code: 0 when it ran, 1
// when it stopped and 2 for a bad argument.
export function sweepCommand(args: string[]): number {
  try {
    main(parseArgs(args));
    return 0;
  } catch (error) {
    if (error instanceof UsageError) {
      console.error(`usage: node sweep.mts [--apply] [--approve <item>@<sha>]... [--t3-db <path>] [--repo <dir>]; ${error.message}`);
      return 2;
    }
    if (!(error instanceof SweepError)) throw error;
    console.error(`sweep: stopped, nothing changed after this point: ${error.message}`);
    return 1;
  }
}

function main(options: Options) {
  // Read T3 first, so a schema change stops the sweep before anything else happens.
  const { threads, owners } = readT3(options.t3Db);
  const commonDir = git(["rev-parse", "--path-format=absolute", "--git-common-dir"], options.cwd).trim();
  const repo = dirname(commonDir);
  // Read everything before deleting anything, so a failure stops the run with nothing changed.
  const state = readRepo(repo, commonDir);
  const previous = readState(commonDir);
  const run = sweep(threads, owners, state, gitActions(repo), { apply: options.apply, approvals: options.approvals, now: Date.now() });
  if (previous.error) run.errors.unshift(previous.error);
  const { output, record } = formatReport(run, previous.reported);
  for (const line of output) console.log(line);
  if (!run.apply) return;
  try {
    writeFileSync(join(commonDir, StateFile), JSON.stringify(record, null, 2) + "\n", "utf8");
    writeFileSync(join(commonDir, OutputFile), `${formatTime(run.now)}\n${output.join("\n")}\n`, "utf8");
  } catch (error) {
    // The run's changes are already made and reported; the next run reports every skip as new.
    console.log(`  error: the record in ${commonDir} was not written: ${(error as Error).message}`);
  }
}

// Decides each branch, backup ref and checkpoint ref of the repository and, with `apply`, deletes
// it through `git`.
export function sweep(
  threads: Map<string, Thread>,
  owners: Map<string, string>,
  repo: RepoState,
  git: GitActions,
  options: { apply: boolean; approvals: Map<string, string>; now: number },
): Run {
  const run: Run = {
    apply: options.apply,
    now: options.now,
    actions: [],
    skips: [],
    errors: [],
    approvals: options.approvals,
    usedApprovals: new Set(),
    held: 0,
    onWorktree: 0,
    missingWorktree: 0,
    waiting: [],
    checkpointRefs: 0,
    checkpointOwners: 0,
  };
  const repoThreads = [...threads.values()].filter((t) => t.projectRoot !== null && isSameOrUnder(t.projectRoot, repo.root));
  const owned = ownedBranches(repoThreads, repo.root, repo.bases);
  // A worktree uses a branch it has checked out, even with its folder gone, and one it is
  // rebasing or bisecting, though it lists that one as detached.
  const checkedOut = new Map(repo.worktrees.filter((w) => w.branch).map((w) => [w.branch!, w]));
  for (const branch of repo.rebasing) {
    if (!checkedOut.has(branch)) checkedOut.set(branch, { path: "", branch, prunable: false });
  }
  const live = new Set(repo.worktrees.slice(1).filter((w) => !w.prunable).map((w) => norm(w.path)));
  const deleted = new Set<string>();
  const naming = (branch: string) => repoThreads.filter((t) => t.branch === branch);

  // Deletes a ref only while it is still at `sha`; a failure is a run error, not a stop, so the
  // report still lists what this run deleted before it.
  const deleteRef = (ref: string, sha: string) => {
    const result = git.deleteRef(ref, sha);
    if (result.status === 0) return true;
    const outcome = result.status === GitUnfinished ? `may be deleted, git did not finish, it was at ${short(sha)}` : "not deleted";
    run.errors.push(`${ref}: ${outcome}: ${result.stderr}`);
    return false;
  };

  for (const [branch, tip] of repo.heads) {
    if (!owned.has(branch)) continue;
    const worktree = checkedOut.get(branch);
    if (worktree) {
      if (worktree.prunable) run.missingWorktree++;
      else run.onWorktree++;
      continue;
    }
    const threadsOf = naming(branch);
    if (!isReleased(run, holdOf(threadsOf, threads, run.now))) continue;
    const approved = approval(run, branch, tip);
    if (approved === "stale") continue;
    let reason = "approved";
    if (!approved) {
      let merged: Merged;
      try {
        merged = git.merged(branch, repo.mergeBases.get(branch) ?? repo.defaultBase, repo.onOrigin);
      } catch (error) {
        if (!(error instanceof SweepError)) throw error;
        run.errors.push(`${branch}: kept, the merge test failed: ${error.message}`);
        continue;
      }
      if ("skip" in merged) {
        skip(run, branch, `${merged.signature}:${tip}`, merged.skip, tip);
        continue;
      }
      reason = merged.reason;
    }
    let backup = repo.backups.get(branch);
    if (run.apply) {
      // Deleting at the tip the checks saw leaves a branch that moved since for the next run.
      if (!deleteRef(`refs/heads/${branch}`, tip)) continue;
      // The branch's settings, such as its upstream and base, go with it; it may have none, which
      // git reports with 128. A t3-merge-base left behind would count as a base on later runs.
      const config = git.removeSettings(branch);
      if (config.status !== 0 && config.status !== 128) {
        run.errors.push(`branch.${branch}: settings not removed: ${config.stderr}`);
      }
      if (backup && !deleteRef(`refs/backup/${branch}`, backup)) backup = undefined;
    }
    deleted.add(branch);
    const withBackup = backup ? `, with refs/backup/${branch} at ${short(backup)}` : "";
    act(run, `${verb(run.apply, "delete")} branch ${branch} at ${short(tip)} (${reason})${withBackup}`, threadsOf);
  }

  for (const [name, sha] of repo.backups) {
    if (deleted.has(name) || repo.heads.has(name)) continue;
    const ref = `refs/backup/${name}`;
    const released = owned.has(name) && isReleased(run, holdOf(naming(name), threads, run.now));
    if (owned.has(name) && !released) continue;
    const approved = approval(run, ref, sha);
    if (approved === "stale") continue;
    if (!released && !approved) {
      skip(run, ref, `unowned:${sha}`, `no T3 thread recorded ${name}`, sha);
      continue;
    }
    if (run.apply && !deleteRef(ref, sha)) continue;
    const reason = approved ? "approved" : `${name} is gone`;
    act(run, `${verb(run.apply, "delete")} ${ref} at ${short(sha)} (${reason})`, released ? naming(name) : []);
  }

  const plan = planCheckpoints(repo.checkpoints, owners, threads, live, run.now);
  sweepCheckpoints(run, git, plan.releases);
  if (plan.unmatched.length > 0) {
    const line = `${plan.unmatched.length} old-layout checkpoint refs under ${LegacyCheckpointPrefix} name no thread in T3's database; delete them by hand if no other T3 install uses this repository`;
    run.skips.push({ key: "legacy-checkpoints", signature: String(plan.unmatched.length), line, token: null });
  }

  for (const [item, sha] of run.approvals) {
    if (!run.usedApprovals.has(item)) run.errors.push(`approve ${item}@${sha}: no such skipped item, or it is held by a thread`);
  }
  return run;
}

// The git commands of a real run, in the repository at `repo`.
function gitActions(repo: string): GitActions {
  return {
    merged: (branch, base, onOrigin) => mergedState(repo, branch, base, onOrigin),
    // `--no-deref` deletes a symbolic ref itself rather than the branch it points at.
    deleteRef: (ref, sha) => gitAfterDeleting(repo, ["update-ref", "--no-deref", "-d", ref, sha]),
    removeSettings: (branch) => gitAfterDeleting(repo, ["config", "--remove-section", `branch.${branch}`]),
    deleteRefs: (refs) => gitAfterDeleting(repo, ["update-ref", "--stdin"], refs.map((ref) => `delete ${ref}\n`).join("")),
  };
}

// Runs git once deletions may have begun. Git failing to start or timing out is a run error
// rather than a stop, so the report still lists what this run deleted.
function gitAfterDeleting(repo: string, args: string[], input?: string): GitResult {
  try {
    return runGit(args, repo, input);
  } catch (error) {
    if (!(error instanceof SweepError)) throw error;
    return { status: GitUnfinished, stderr: error.message };
  }
}

// Records a hold that keeps an item; true when the item is released.
function isReleased(run: Run, hold: Hold): boolean {
  if (hold.kind === "active") run.held++;
  if (hold.kind === "waiting") run.waiting.push(hold.until);
  return hold.kind === "released";
}

// Whether an approval names this item: "stale" when its tip has moved since, which the run
// reports and acts on no further.
function approval(run: Run, item: string, tip: string): boolean | "stale" {
  const sha = run.approvals.get(item);
  if (sha === undefined) return false;
  run.usedApprovals.add(item);
  if (tip.startsWith(sha.toLowerCase())) return true;
  run.errors.push(`approve ${item}@${sha}: ${item} is now at ${short(tip)}; nothing deleted`);
  return "stale";
}

function parseApprovals(approvals: string[]): Map<string, string> {
  const parsed = new Map<string, string>();
  for (const approval of approvals) {
    const at = approval.lastIndexOf("@");
    const sha = approval.slice(at + 1);
    if (at <= 0 || !/^[0-9a-f]{7,40}$/i.test(sha)) throw new UsageError(`--approve takes <item>@<sha> as a report prints it, not ${approval}`);
    parsed.set(approval.slice(0, at), sha);
  }
  return parsed;
}

// Whether a branch's work is on origin, or why it is skipped.
function mergedState(repo: string, branch: string, base: string | null, onOrigin: string[]): Merged {
  for (const candidate of onOrigin) {
    if (run("git", ["merge-base", "--is-ancestor", `refs/heads/${branch}`, `refs/remotes/origin/${candidate}`], repo).status === 0) {
      return { reason: `tip on origin/${candidate}` };
    }
  }
  if (!base || !onOrigin.includes(base)) {
    const which = base ? `its base ${base} is not on origin` : "it has no t3-merge-base and origin has no default branch";
    return { skip: `${which}, and its tip is on no origin base`, signature: `base:${base ?? ""}` };
  }
  const upstream = `refs/remotes/origin/${base}`;
  const missing = git(["cherry", upstream, `refs/heads/${branch}`], repo)
    .split(/\r?\n/)
    .filter((l) => l.startsWith("+")).length;
  if (missing === 0) return { reason: `every commit on origin/${base}` };
  // Amended, squashed or folded before it landed: merging the branch into origin changes nothing.
  const merged = run("git", ["merge-tree", "--write-tree", upstream, `refs/heads/${branch}`], repo);
  if (merged.status === 0 && merged.stdout.split(/\r?\n/)[0] === git(["rev-parse", `${upstream}^{tree}`], repo).trim()) {
    return { reason: `merging it into origin/${base} changes nothing` };
  }
  // Squash-merged, after which origin changed the same lines, or stacked and squash-merged one
  // part at a time: the merge test conflicts, but each run of its commits has a squash commit's patch.
  const from = git(["merge-base", upstream, `refs/heads/${branch}`], repo).trim();
  const patchIds = (patch: string) =>
    patch.trim() === "" ? [] : git(["patch-id", "--stable"], repo, patch).split(/\r?\n/).filter(Boolean).map((l) => l.split(" ")[0]!);
  const landed = new Set(patchIds(git(["log", "-p", "--no-merges", `${from}..${upstream}`], repo)));
  const commits = git(["rev-list", "--reverse", "--first-parent", `${from}..refs/heads/${branch}`], repo).split(/\r?\n/).filter(Boolean);
  if (squashRuns(commits, from, landed, (a, b) => patchIds(git(["diff", a, b], repo))[0])) {
    return { reason: `its commits were squash-merged into origin/${base}` };
  }
  return { skip: `${missing} ${missing === 1 ? "commit" : "commits"} not on origin/${base}`, signature: "unmerged" };
}

// Diffs a squash-run search takes before it gives up and leaves the branch for review.
const MaxSquashDiffs = 20;

// Whether `commits`, a branch's commits after `from` oldest first, split into consecutive runs
// whose combined diff each has a patch-id in `landed`, the patch-ids of the commits the base gained
// since `from`. `git patch-id` ignores line numbers, so a squash commit matches after the base moves on.
export function squashRuns(
  commits: string[],
  from: string,
  landed: Set<string>,
  patchIdOf: (from: string, to: string) => string | undefined,
): boolean {
  if (commits.length === 0 || landed.size === 0) return false;
  let previous = from;
  let diffs = 0;
  for (let start = 0; start < commits.length; ) {
    let end = start;
    for (; end < commits.length; end++) {
      if (++diffs > MaxSquashDiffs) return false;
      const id = patchIdOf(previous, commits[end]!);
      if (id !== undefined && landed.has(id)) break;
    }
    if (end === commits.length) return false;
    previous = commits[end]!;
    start = end + 1;
  }
  return true;
}

function sweepCheckpoints(run: Run, git: GitActions, releases: CheckpointRelease[]) {
  if (releases.length === 0) return;
  if (run.apply) {
    const result = git.deleteRefs(releases.flatMap((r) => r.refs));
    if (result.status !== 0) {
      const outcome = result.status === GitUnfinished ? "git update-ref did not finish, some may be deleted" : "git update-ref failed, none deleted";
      run.errors.push(`checkpoint refs: ${outcome}: ${result.stderr}`);
      return;
    }
  }
  for (const r of releases) {
    const owner = r.thread ? `thread ${r.thread.id}  ${r.thread.title}` : "no T3 thread";
    run.actions.push(`${verb(run.apply, "delete")} ${r.refs.length} checkpoint refs of ${owner} (${r.reason})`);
    run.checkpointRefs += r.refs.length;
    run.checkpointOwners++;
  }
}

// Records a deletion with the threads it leaves settled over a missing branch.
function act(run: Run, line: string, threads: Thread[]) {
  run.actions.push([line, ...threads.map((t) => `    thread ${t.id}  ${t.title}`)].join("\n"));
}

function skip(run: Run, item: string, signature: string, reason: string, tip: string) {
  const token = `${item}@${short(tip)}`;
  run.skips.push({ key: item, signature, line: `${item} at ${short(tip)} (approve ${token}): ${reason}`, token });
}

// --- Report ----------------------------------------------------------------------------------

// A skipped item as an apply run recorded it: its signature, and when it was first reported so.
export type Reported = { signature: string; since: string };

// What the last apply run recorded, and an error when the record is unreadable.
export function readState(commonDir: string): { reported: Map<string, Reported>; error: string | null } {
  const path = join(commonDir, StateFile);
  const reported = new Map<string, Reported>();
  if (!existsSync(path)) return { reported, error: null };
  let state: unknown;
  try {
    state = JSON.parse(readFileSync(path, "utf8"));
  } catch {
    return { reported, error: `${path} is unreadable, so every skip is reported as new; an apply run rewrites it` };
  }
  const entries = isRecord(state) && isRecord(state["reported"]) ? state["reported"] : {};
  for (const [key, value] of Object.entries(entries)) {
    if (isRecord(value) && typeof value["signature"] === "string" && typeof value["since"] === "string") {
      reported.set(key, { signature: value["signature"], since: value["since"] });
    }
  }
  return { reported, error: null };
}

// The run's report, and the record an apply run keeps. A skip an approval can lift is
// `skip <n>.` when new or changed since the last apply run and `kept <n>.` otherwise, numbered
// after the new ones; one only the user can clear is `by hand:`.
export function formatReport(run: Run, previous: Map<string, Reported>): { output: string[]; record: object } {
  const keptSince = (s: Skip) => {
    const before = previous.get(s.key);
    return before?.signature === s.signature ? before.since : null;
  };
  const approvable = run.skips.filter((s) => s.token !== null);
  const toAnswer = approvable.filter((s) => keptSince(s) === null);
  const kept = approvable.filter((s) => keptSince(s) !== null);
  const byHand = run.skips.filter((s) => s.token === null);

  const lines = [
    ...run.actions.map((a) => `  ${a}`),
    // Git's messages span lines; each error stays on one.
    ...run.errors.map((e) => `  error: ${e.replace(/[\s\u0000-\u001f\u007f]+/g, " ").trim()}`),
    ...toAnswer.map((s, i) => `  skip ${i + 1}. ${s.line}`),
    ...byHand.map((s) => `  by hand: ${s.line}`),
  ];
  const keptLines = kept.map(
    (s, i) => `  kept ${toAnswer.length + i + 1}. ${s.line} (first reported ${formatTime(Date.parse(keptSince(s)!))})`,
  );

  const deletions = run.actions.length - run.checkpointOwners;
  const counts: string[] = [];
  if (deletions > 0) counts.push(run.apply ? `${deletions} deleted` : `would delete ${deletions}`);
  if (run.checkpointRefs > 0) {
    const refs = `${run.checkpointRefs} checkpoint refs of ${run.checkpointOwners} threads`;
    counts.push(run.apply ? refs : `would delete ${refs}`);
  }
  if (toAnswer.length > 0) counts.push(`${toAnswer.length} to answer`);
  if (byHand.length > 0) counts.push(`${byHand.length} by hand`);
  counts.push(`${run.errors.length} errors`);

  const parts: string[] = [];
  if (kept.length > 0) parts.push(`${kept.length} kept`);
  parts.push(`${run.held} held by unsettled threads`);
  if (run.onWorktree > 0) parts.push(`${run.onWorktree} still in a worktree`);
  if (run.missingWorktree > 0) parts.push(`${run.missingWorktree} in a missing worktree (git worktree prune)`);
  if (run.waiting.length > 0) parts.push(`${run.waiting.length} waiting, next release ${formatTime(Math.min(...run.waiting))}`);
  const mode = run.apply ? "" : " (dry run)";
  const output =
    lines.length === 0
      ? [`sweep${mode}: nothing ${kept.length > 0 ? "new" : "to do"} (${parts.join(", ")})`, ...keptLines]
      : [`sweep${mode}: ${counts.join(", ")} (${parts.join(", ")})`, ...lines, ...keptLines];

  const nowIso = new Date(run.now).toISOString();
  const reported = Object.fromEntries(run.skips.map((s) => [s.key, { signature: s.signature, since: keptSince(s) ?? nowIso }]));
  return { output, record: { updatedAt: nowIso, reported } };
}

// --- T3 --------------------------------------------------------------------------------------

// Every thread in T3's database, deleted and child ones included, and the thread of each
// current-layout checkpoint ref.
export function readT3(dbPath: string): { threads: Map<string, Thread>; owners: Map<string, string> } {
  if (!existsSync(dbPath)) throw new SweepError(`T3 database not found: ${dbPath}; pass --t3-db`);
  const db = new DatabaseSync(dbPath, { readOnly: true });
  try {
    requireColumns(db, ThreadTable, ThreadColumns);
    requireColumns(db, ProjectTable, ProjectColumns);
    requireColumns(db, CheckpointTable, CheckpointColumns);

    const roots = new Map<string, string | null>();
    for (const row of db.prepare(`select project_id, workspace_root from ${ProjectTable}`).all()) {
      const root = text(row["workspace_root"]);
      roots.set(String(row["project_id"]), root === null ? null : realPath(root));
    }

    const threads = new Map<string, Thread>();
    const query = `select ${ThreadColumns.join(", ")} from ${ThreadTable}`;
    for (const row of db.prepare(query).all()) {
      const id = String(row["thread_id"]);
      const parsed: unknown = JSON.parse(String(row["payload_json"]));
      const payload = isRecord(parsed) ? parsed : {};
      const missing = PayloadKeys.filter((k) => !(k in payload));
      if (missing.length > 0) throw new SweepError(`T3 schema changed: thread ${id} lacks ${missing.join(", ")}`);
      const deletedAt = text(row["deleted_at"]);
      const archivedAt = text(row["archived_at"]);
      const settledAt = payload["settledOverride"] === "settled" ? text(payload["settledAt"]) : null;
      const done: Done | null = deletedAt
        ? { kind: "deleted", at: parseTime(id, deletedAt) }
        : archivedAt
          ? { kind: "archived", at: parseTime(id, archivedAt) }
          : settledAt
            ? { kind: "settled", at: parseTime(id, settledAt) }
            : null;
      const lineage = payload["lineage"];
      threads.set(id, {
        id,
        // Titles are printed into the report, whose lines the agent reads.
        title: String(row["title"] ?? "").replace(/[\u0000-\u001f\u007f]+/g, " "),
        projectRoot: roots.get(String(row["project_id"])) ?? null,
        parentId: isRecord(lineage) ? text(lineage["parentThreadId"]) : null,
        rootId: isRecord(lineage) ? text(lineage["rootThreadId"]) : null,
        branch: text(payload["branch"]),
        worktreePath: text(payload["worktreePath"]),
        done,
      });
    }

    const owners = new Map<string, string>();
    for (const row of db.prepare(`select thread_id, payload_json from ${CheckpointTable}`).all()) {
      const parsed: unknown = JSON.parse(String(row["payload_json"]));
      if (!isRecord(parsed) || !("ref" in parsed)) throw new SweepError(`T3 schema changed: a checkpoint of thread ${String(row["thread_id"])} lacks ref`);
      const ref = text(parsed["ref"]);
      if (ref !== null) owners.set(ref, String(row["thread_id"]));
    }
    return { threads, owners };
  } finally {
    db.close();
  }
}

function parseTime(threadId: string, value: string): number {
  const at = Date.parse(value);
  if (Number.isNaN(at)) throw new SweepError(`T3 schema changed: thread ${threadId} has an unreadable time ${value}`);
  return at;
}

function requireColumns(db: DatabaseSync, table: string, wanted: string[]) {
  const columns = new Set(db.prepare(`pragma table_info(${table})`).all().map((c) => String(c["name"])));
  const missing = wanted.filter((c) => !columns.has(c));
  if (missing.length > 0) throw new SweepError(`T3 schema changed: ${table} lacks ${missing.join(", ")}`);
}

// --- Git -------------------------------------------------------------------------------------

// Reads the repository at `repo`, fetching its bases from origin first.
function readRepo(repo: string, commonDir: string): RepoState {
  const mergeBases = readMergeBases(repo);
  const defaultBase = originDefaultBranch(repo);
  const configured = gitLines(["config", "--get-all", "t3GitSweep.base"], repo, true);
  const bases = unique([...(defaultBase ? [defaultBase] : []), ...configured, ...mergeBases.values()]);
  const onOrigin = bases.filter((b) => refExists(repo, `refs/remotes/origin/${b}`));
  fetchBases(repo, onOrigin);
  return {
    root: realPath(repo),
    bases,
    defaultBase,
    onOrigin,
    mergeBases,
    heads: readRefs(repo, "refs/heads/"),
    backups: readRefs(repo, "refs/backup/"),
    worktrees: parseWorktrees(git(["worktree", "list", "--porcelain"], repo)),
    rebasing: returnBranches(commonDir),
    checkpoints: readCheckpointRefs(repo),
  };
}

function originDefaultBranch(repo: string): string | null {
  const head = runGit(["symbolic-ref", "--quiet", "refs/remotes/origin/HEAD"], repo);
  const ref = head.stdout.trim();
  return head.status === 0 && ref.startsWith("refs/remotes/origin/") ? ref.slice("refs/remotes/origin/".length) : null;
}

function readMergeBases(repo: string): Map<string, string> {
  const bases = new Map<string, string>();
  for (const line of gitLines(["config", "--get-regexp", "^branch[.].*[.]t3-merge-base$"], repo, true)) {
    const space = line.indexOf(" ");
    if (space < 0) continue;
    bases.set(line.slice("branch.".length, space - ".t3-merge-base".length), line.slice(space + 1));
  }
  return bases;
}

// Fetches the bases from origin. Another session fetching at the same moment fails a fetch on a
// ref lock, so a failure is retried once.
function fetchBases(repo: string, bases: string[]) {
  if (bases.length === 0) return;
  const args = ["fetch", "--quiet", "origin", ...bases.map((b) => `+refs/heads/${b}:refs/remotes/origin/${b}`)];
  let fetched = runGit(args, repo);
  if (fetched.status !== 0) {
    Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 5000);
    fetched = runGit(args, repo);
  }
  if (fetched.status !== 0) throw new SweepError(`git fetch origin failed: ${fetched.stderr.trim()}`);
}

function readRefs(repo: string, prefix: string): Map<string, string> {
  const refs = new Map<string, string>();
  for (const line of gitLines(["for-each-ref", "--format=%(objectname) %(refname)", prefix], repo)) {
    const space = line.indexOf(" ");
    refs.set(line.slice(space + 1 + prefix.length), line.slice(0, space));
  }
  return refs;
}

function readCheckpointRefs(repo: string): CheckpointRef[] {
  const lines = gitLines(["for-each-ref", "--format=%(committerdate:unix) %(refname)", CheckpointPrefix, LegacyCheckpointPrefix], repo);
  return lines.map((line) => {
    const space = line.indexOf(" ");
    return { ref: line.slice(space + 1), committedAt: Number(line.slice(0, space)) * 1000 };
  });
}

// The entries of `git worktree list --porcelain`.
export function parseWorktrees(porcelain: string): Worktree[] {
  const worktrees: Worktree[] = [];
  for (const block of porcelain.split(/\r?\n\r?\n/)) {
    const lines = block.split(/\r?\n/).filter(Boolean);
    const path = lines.find((l) => l.startsWith("worktree "))?.slice("worktree ".length);
    if (!path) continue;
    const branchRef = lines.find((l) => l.startsWith("branch "))?.slice("branch ".length);
    worktrees.push({
      path,
      branch: branchRef ? branchRef.replace(/^refs\/heads\//, "") : null,
      prunable: lines.some((l) => l === "prunable" || l.startsWith("prunable ")),
    });
  }
  return worktrees;
}

// The branches a rebase or bisect in progress returns to or will update, in the main worktree or
// a linked one. Git treats them as checked out and refuses to delete them.
export function returnBranches(commonDir: string): Set<string> {
  const gitDirs = [commonDir];
  const linked = join(commonDir, "worktrees");
  if (existsSync(linked)) {
    for (const entry of readdirSync(linked, { withFileTypes: true })) {
      if (entry.isDirectory()) gitDirs.push(join(linked, entry.name));
    }
  }
  const branches = new Set<string>();
  for (const gitDir of gitDirs) {
    for (const file of ["rebase-merge/head-name", "rebase-apply/head-name", "BISECT_START"]) {
      const path = join(gitDir, file);
      if (!existsSync(path)) continue;
      // A rebase records `refs/heads/<branch>`, a bisect the bare name or a detached commit.
      const name = readFileSync(path, "utf8").trim().replace(/^refs\/heads\//, "");
      if (name) branches.add(name);
    }
    // `rebase --update-refs` lists each branch it will move as three lines: ref, old and new commit.
    const updates = join(gitDir, "rebase-merge", "update-refs");
    if (!existsSync(updates)) continue;
    const lines = readFileSync(updates, "utf8").split(/\r?\n/);
    for (let i = 0; i < lines.length; i += 3) {
      const ref = lines[i]!.trim();
      if (ref.startsWith("refs/heads/")) branches.add(ref.slice("refs/heads/".length));
    }
  }
  return branches;
}

function refExists(repo: string, ref: string): boolean {
  return runGit(["rev-parse", "--verify", "--quiet", ref], repo).status === 0;
}

function gitLines(args: string[], cwd: string, noMatchIsEmpty = false): string[] {
  const result = runGit(args, cwd);
  // `git config` exits 1 when no key matches.
  if (noMatchIsEmpty && result.status === 1) return [];
  if (result.status !== 0) throw new SweepError(`git ${args.join(" ")} failed: ${result.stderr.trim()}`);
  return result.stdout.split(/\r?\n/).filter(Boolean);
}

function git(args: string[], cwd: string, input?: string): string {
  const result = runGit(args, cwd, input);
  if (result.status !== 0) throw new SweepError(`git ${args.join(" ")} failed: ${result.stderr.trim()}`);
  return result.stdout;
}

function runGit(args: string[], cwd: string, input?: string) {
  return run("git", args, cwd, input);
}

function run(command: string, args: string[], cwd: string, input?: string) {
  const result = spawnSync(command, args, {
    cwd,
    encoding: "utf8",
    windowsHide: true,
    timeout: GitTimeoutMs,
    maxBuffer: 256 * 1024 * 1024,
    ...(input === undefined ? {} : { input }),
  });
  if (result.error) {
    const missing = (result.error as NodeJS.ErrnoException).code === "ENOENT";
    throw new SweepError(missing ? `${command} not found on PATH` : `${command} ${args.join(" ")} failed: ${result.error.message}`);
  }
  return { status: result.status ?? 1, stdout: result.stdout ?? "", stderr: result.stderr ?? "" };
}

// --- Helpers ---------------------------------------------------------------------------------

function realPath(path: string): string {
  try {
    return realpathSync.native(path);
  } catch {
    return resolve(path);
  }
}

function isSameOrUnder(path: string, root: string): boolean {
  const p = norm(path);
  const r = norm(root);
  return p === r || p.startsWith(`${r}/`);
}

function norm(path: string): string {
  return path.replace(/\\/g, "/").replace(/\/+$/, "").toLowerCase();
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function text(value: unknown): string | null {
  return typeof value === "string" && value !== "" ? value : null;
}

function unique(values: string[]): string[] {
  return [...new Set(values)];
}

function short(sha: string): string {
  return sha.slice(0, 10);
}

function verb(apply: boolean, action: string): string {
  return apply ? `${action}d` : `would ${action}`;
}

function formatTime(ms: number): string {
  const d = new Date(ms);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

class UsageError extends Error {}

function parseArgs(args: string[]): Options {
  const approvals: string[] = [];
  const options: Options = {
    apply: false,
    approvals: new Map(),
    t3Db: join(homedir(), ".t3", "userdata", "statev2.sqlite"),
    cwd: process.cwd(),
  };
  for (let i = 0; i < args.length; i++) {
    const arg = args[i];
    const value = args[i + 1];
    if (arg === "--apply") options.apply = true;
    else if (arg === "--approve" && value) (approvals.push(value), i++);
    else if (arg === "--t3-db" && value) (options.t3Db = value, i++);
    else if (arg === "--repo" && value) (options.cwd = value, i++);
    else throw new UsageError(`unknown argument ${arg}`);
  }
  options.approvals = parseApprovals(approvals);
  // An approval is an instruction to delete.
  if (options.approvals.size > 0) options.apply = true;
  return options;
}

const invokedPath = process.argv[1];
if (invokedPath !== undefined && realPath(invokedPath) === realPath(fileURLToPath(import.meta.url))) {
  process.exitCode = sweepCommand(process.argv.slice(2));
}
