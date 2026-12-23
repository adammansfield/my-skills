// Tests sweep.mts in-process with a fixed clock and git replaced, and once as a real run against
// a scratch repository. Run `node --test skills/t3-git-sweep/scripts/sweep.test.mts`.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { after, before, describe, it } from "node:test";
import { fileURLToPath } from "node:url";
import {
  type GitActions,
  type GitResult,
  type Merged,
  type RepoState,
  type Reported,
  type Thread,
  GitUnfinished,
  SweepError,
  formatReport,
  holdOf,
  ownedBranches,
  parseWorktrees,
  planCheckpoints,
  readState,
  readT3,
  returnBranches,
  squashRuns,
  sweep,
  sweepCommand,
} from "./sweep.mts";

const now = Date.parse("2026-12-21T12:00:00Z");
const hours = (n: number) => n * 60 * 60 * 1000;
const repo = "C:/code/app";

function thread(id: string, fields: Partial<Thread> = {}): Thread {
  return { id, title: `title ${id}`, projectRoot: repo, parentId: null, rootId: null, branch: null, worktreePath: null, done: null, ...fields };
}

const settled = (ago: number) => ({ kind: "settled" as const, at: now - hours(ago) });
const byId = (...threads: Thread[]) => new Map(threads.map((t) => [t.id, t]));

describe("ownedBranches", () => {
  it("names the branch a thread recorded with a worktree, whatever its prefix", () => {
    const threads = [
      thread("a", { branch: "feature/fix", worktreePath: "C:/t3/worktrees/app/a" }),
      thread("b", { branch: "t3/other", worktreePath: "C:/t3/worktrees/app/b" }),
    ];
    assert.deepEqual([...ownedBranches(threads, repo, ["main"])], ["feature/fix", "t3/other"]);
  });

  it("leaves out a thread without a worktree, another repository's thread and a base", () => {
    const threads = [
      thread("main-checkout", { branch: "feature/by-hand" }),
      thread("elsewhere", { projectRoot: "C:/code/other", branch: "feature/x", worktreePath: "C:/t3/worktrees/other/x" }),
      thread("base", { branch: "main", worktreePath: "C:/t3/worktrees/app/m" }),
    ];
    assert.deepEqual([...ownedBranches(threads, repo, ["main"])], []);
  });

  it("counts a project rooted inside the repository", () => {
    const t = thread("a", { projectRoot: "c:\\code\\app\\web", branch: "feature/web", worktreePath: "C:/t3/worktrees/app/a" });
    assert.deepEqual([...ownedBranches([t], repo, [])], ["feature/web"]);
  });
});

describe("holdOf", () => {
  it("holds an item while any thread naming it, or its root thread, is active", () => {
    assert.equal(holdOf([thread("a")], byId(thread("a")), now).kind, "active");
    const child = thread("c", { parentId: "r", done: settled(100) });
    assert.equal(holdOf([child], byId(child, thread("r")), now).kind, "active");
  });

  it("holds an item by the root its lineage records when a parent between them is gone", () => {
    const child = thread("c", { parentId: "gone", rootId: "r", done: settled(100) });
    assert.equal(holdOf([child], byId(child, thread("r")), now).kind, "active");
  });

  it("waits 24 h after the last thread was settled", () => {
    const threads = [thread("a", { done: settled(30) }), thread("b", { done: settled(23) })];
    assert.deepEqual(holdOf(threads, byId(...threads), now), { kind: "waiting", until: now + hours(1) });
  });

  it("releases an item 24 h after its threads were settled, archived or deleted", () => {
    const deletedChild = thread("c", { parentId: "r", done: { kind: "deleted", at: now - hours(25) } });
    assert.deepEqual(holdOf([deletedChild], byId(deletedChild, thread("r")), now), { kind: "released" });
    const archived = thread("a", { done: { kind: "archived", at: now - hours(24) } });
    assert.deepEqual(holdOf([archived], byId(archived), now), { kind: "released" });
  });
});

describe("planCheckpoints", () => {
  const v2 = (scope: string, n: number) => `refs/t3/orchestration-v2/checkpoints/${scope}/ordinal/${n}`;
  const legacy = (threadId: string, n: number) =>
    `refs/t3/checkpoints/${Buffer.from(threadId, "utf8").toString("base64url")}/turn/${n}`;
  const old = (ref: string, ago = 100) => ({ ref, committedAt: now - hours(ago) });

  it("releases a settled thread's refs in both layouts once its worktree is gone, as one entry", () => {
    const t = thread("thread:a", { done: settled(25), worktreePath: "C:/t3/worktrees/app/a" });
    const plan = planCheckpoints([old(v2("s", 0)), old(legacy("thread:a", 1))], new Map([[v2("s", 0), "thread:a"]]), byId(t), new Set(), now);
    assert.deepEqual(plan.releases, [{ thread: t, refs: [v2("s", 0), legacy("thread:a", 1)], reason: "settled 2026-12-20, no worktree" }]);
    assert.deepEqual(plan.unmatched, []);
  });

  it("keeps the refs of an active thread, of one settled under 24 h ago, and of one whose worktree is still there", () => {
    const owners = new Map([[v2("s", 0), "a"]]);
    for (const t of [thread("a"), thread("a", { done: settled(23) })]) {
      assert.deepEqual(planCheckpoints([old(v2("s", 0))], owners, byId(t), new Set(), now).releases, []);
    }
    const live = thread("a", { done: settled(25), worktreePath: "C:\\t3\\worktrees\\app\\a" });
    assert.deepEqual(planCheckpoints([old(v2("s", 0))], owners, byId(live), new Set(["c:/t3/worktrees/app/a"]), now).releases, []);
  });

  it("releases current-layout refs of no thread once 24 h old, and leaves old-layout refs of no thread for review", () => {
    const refs = [old(v2("x", 0), 25), old(v2("y", 0), 1), old(legacy("gone", 1)), old("refs/t3/checkpoints/!!/turn/1")];
    const plan = planCheckpoints(refs, new Map(), new Map(), new Set(), now);
    assert.deepEqual(plan.releases, [{ thread: null, refs: [v2("x", 0)], reason: "no T3 thread, committed over 24 h ago" }]);
    assert.deepEqual(plan.unmatched, [legacy("gone", 1), "refs/t3/checkpoints/!!/turn/1"]);
  });
});

// Decisions through `sweep` with git replaced by a recorder: no repository, no processes.
describe("sweep", () => {
  const M = "1".repeat(40);
  const U = "2".repeat(40);
  const L = "3".repeat(40);
  const ok: GitResult = { status: 0, stderr: "" };
  const v2Ref = "refs/t3/orchestration-v2/checkpoints/scope/ordinal/0";
  const legacyRef = `refs/t3/checkpoints/${Buffer.from("t-merged", "utf8").toString("base64url")}/turn/1`;
  const worktreeOf = (id: string) => `C:/t3/worktrees/app/${id}`;
  const merges: Record<string, Merged> = {
    "feature/merged": { reason: "tip on origin/main" },
    "feature/unmerged": { skip: "1 commit not on origin/main", signature: "unmerged" },
  };

  // feature/merged is on origin and feature/unmerged, cut from release, is not; feature/live is
  // checked out; feature/by-hand is another repository's thread's; refs/backup/feature/lost
  // names no thread.
  function scene(repoFields: Partial<RepoState> = {}, mergedThread: Partial<Thread> = {}) {
    const owned = (id: string, branch: string, fields: Partial<Thread> = {}) =>
      thread(id, { branch, worktreePath: worktreeOf(id), done: settled(25), ...fields });
    const threads = byId(
      owned("t-merged", "feature/merged", mergedThread),
      owned("t-unmerged", "feature/unmerged"),
      owned("t-live", "feature/live"),
      thread("t-other", { projectRoot: "C:/code/other", branch: "feature/by-hand", worktreePath: "C:/t3/worktrees/other/x", done: settled(25) }),
    );
    const state: RepoState = {
      root: repo,
      bases: ["main", "release"],
      defaultBase: "main",
      onOrigin: ["main", "release"],
      mergeBases: new Map([["feature/unmerged", "release"]]),
      heads: new Map([["main", M], ["feature/merged", M], ["feature/unmerged", U], ["feature/live", M], ["feature/by-hand", M]]),
      backups: new Map([["feature/merged", M], ["feature/by-hand", M], ["feature/lost", L]]),
      worktrees: [
        { path: repo, branch: "main", prunable: false },
        { path: worktreeOf("t-live"), branch: "feature/live", prunable: false },
      ],
      rebasing: new Set(),
      checkpoints: [{ ref: v2Ref, committedAt: now - hours(100) }, { ref: legacyRef, committedAt: now - hours(100) }],
      ...repoFields,
    };
    return { threads, owners: new Map([[v2Ref, "t-merged"]]), state };
  }

  // Git that records each call; a branch missing from `merged` fails its merge test.
  function fakeGit(results: Partial<Record<"deleteRef" | "removeSettings" | "deleteRefs", GitResult>> = {}, merged = merges) {
    const calls: string[] = [];
    const git: GitActions = {
      merged: (branch, base) => {
        calls.push(`merged ${branch} onto ${base}`);
        const answer = merged[branch];
        if (!answer) throw new SweepError(`git cherry failed for ${branch}`);
        return answer;
      },
      deleteRef: (ref, sha) => (calls.push(`delete ${ref} ${sha}`), results.deleteRef ?? ok),
      removeSettings: (branch) => (calls.push(`settings ${branch}`), results.removeSettings ?? ok),
      deleteRefs: (refs) => (calls.push(`delete ${refs.join(" ")}`), results.deleteRefs ?? ok),
    };
    return { git, calls };
  }

  function sweepScene(s: ReturnType<typeof scene>, git: GitActions, options: { apply?: boolean; approvals?: Map<string, string> } = {}) {
    const run = sweep(s.threads, s.owners, s.state, git, { apply: options.apply ?? true, approvals: options.approvals ?? new Map(), now });
    return { run, text: formatReport(run, new Map()).output.join("\n") };
  }

  it("deletes a released, merged branch with its backup and its thread's checkpoint refs, and nothing else", () => {
    const { git, calls } = fakeGit();
    const { text } = sweepScene(scene(), git);
    assert.deepEqual(calls, [
      "merged feature/merged onto main",
      `delete refs/heads/feature/merged ${M}`,
      "settings feature/merged",
      `delete refs/backup/feature/merged ${M}`,
      "merged feature/unmerged onto release",
      `delete ${v2Ref} ${legacyRef}`,
    ]);
    assert.equal(
      text,
      [
        "sweep: 1 deleted, 2 checkpoint refs of 1 threads, 2 to answer, 0 errors (0 held by unsettled threads, 1 still in a worktree)",
        "  deleted branch feature/merged at 1111111111 (tip on origin/main), with refs/backup/feature/merged at 1111111111",
        "    thread t-merged  title t-merged",
        "  deleted 2 checkpoint refs of thread t-merged  title t-merged (settled 2026-12-20, no worktree)",
        "  skip 1. feature/unmerged at 2222222222 (approve feature/unmerged@2222222222): 1 commit not on origin/main",
        "  skip 2. refs/backup/feature/lost at 3333333333 (approve refs/backup/feature/lost@3333333333): no T3 thread recorded feature/lost",
      ].join("\n"),
    );
  });

  it("tests branches in a dry run and deletes nothing", () => {
    const { git, calls } = fakeGit();
    const { text } = sweepScene(scene(), git, { apply: false });
    assert.deepEqual(calls, ["merged feature/merged onto main", "merged feature/unmerged onto release"]);
    assert.match(text, /^sweep \(dry run\): would delete 1, would delete 2 checkpoint refs of 1 threads/);
    assert.match(text, /would delete branch feature\/merged at 1111111111 \(tip on origin\/main\), with refs\/backup\/feature\/merged/);
  });

  it("deletes an approved item without a merge test, and only at the tip it was approved at", () => {
    const stale = fakeGit();
    const staleRun = sweepScene(scene(), stale.git, { approvals: new Map([["feature/unmerged", "1111111"]]) });
    assert.ok(!stale.calls.includes(`delete refs/heads/feature/unmerged ${U}`));
    assert.match(staleRun.text, /error: approve feature\/unmerged@1111111: feature\/unmerged is now at 2222222222; nothing deleted/);

    const fresh = fakeGit();
    const approvals = new Map([["feature/unmerged", "2222222"], ["refs/backup/feature/lost", "3333333"]]);
    const freshRun = sweepScene(scene(), fresh.git, { approvals });
    assert.ok(!fresh.calls.some((c) => c.startsWith("merged feature/unmerged")));
    assert.ok(fresh.calls.includes(`delete refs/heads/feature/unmerged ${U}`));
    assert.ok(fresh.calls.includes(`delete refs/backup/feature/lost ${L}`));
    assert.match(freshRun.text, /deleted branch feature\/unmerged at 2222222222 \(approved\)/);
  });

  it("keeps a branch whose thread is unsettled or settled under 24 h ago", () => {
    const unsettled = fakeGit();
    assert.match(sweepScene(scene({}, { done: null }), unsettled.git).text, /\(1 held by unsettled threads/);
    assert.ok(!unsettled.calls.some((c) => c.includes("feature/merged")));

    const waiting = fakeGit();
    assert.match(sweepScene(scene({}, { done: settled(23) }), waiting.git).text, /1 waiting, next release /);
    assert.ok(!waiting.calls.some((c) => c.includes("feature/merged")));
  });

  it("keeps a branch a worktree uses: checked out with its folder gone, or mid-rebase", () => {
    const gone = { path: worktreeOf("t-merged"), branch: "feature/merged", prunable: true };
    const prunable = scene({ worktrees: [...scene().state.worktrees, gone] });
    const prunableRun = fakeGit();
    assert.match(sweepScene(prunable, prunableRun.git).text, /1 in a missing worktree \(git worktree prune\)/);
    assert.ok(!prunableRun.calls.some((c) => c.includes("refs/heads/feature/merged")));

    const rebasing = fakeGit();
    assert.match(sweepScene(scene({ rebasing: new Set(["feature/merged"]) }), rebasing.git).text, /2 still in a worktree/);
    assert.ok(!rebasing.calls.some((c) => c.includes("refs/heads/feature/merged")));
  });

  it("reports a failed deletion on one line, keeps that branch's backup, and deletes the rest", () => {
    const stderr = "error: cannot lock ref\n\nAnother git process seems to be running";
    const { git, calls } = fakeGit({ deleteRef: { status: 1, stderr } });
    const { text } = sweepScene(scene(), git);
    assert.ok(!calls.includes(`delete refs/backup/feature/merged ${M}`));
    assert.ok(calls.includes(`delete ${v2Ref} ${legacyRef}`));
    assert.match(text, /\n {2}error: refs\/heads\/feature\/merged: not deleted: error: cannot lock ref Another git process seems to be running\n/);
  });

  it("keeps a branch whose merge test fails, and reports settings left behind or git that did not finish", () => {
    const failing = fakeGit({}, { "feature/unmerged": merges["feature/unmerged"]! });
    assert.match(sweepScene(scene(), failing.git).text, /error: feature\/merged: kept, the merge test failed: git cherry failed for feature\/merged/);
    assert.ok(!failing.calls.some((c) => c.startsWith("delete refs/heads/")));

    const noSettings = fakeGit({ removeSettings: { status: 128, stderr: "no such section" } });
    assert.match(sweepScene(scene(), noSettings.git).text, / 0 errors /);
    const locked = fakeGit({ removeSettings: { status: 255, stderr: "could not lock config file" } });
    assert.match(sweepScene(scene(), locked.git).text, /error: branch\.feature\/merged: settings not removed: could not lock config file/);

    const timedOut = { status: GitUnfinished, stderr: "git timed out" };
    const unfinished = sweepScene(scene(), fakeGit({ deleteRef: timedOut, deleteRefs: timedOut }).git).text;
    assert.match(unfinished, /error: refs\/heads\/feature\/merged: may be deleted, git did not finish, it was at 1111111111: git timed out/);
    assert.match(unfinished, /error: checkpoint refs: git update-ref did not finish, some may be deleted: git timed out/);
  });

  it("reports a skip unchanged since the last apply run as kept, from when it was first reported", () => {
    const first = formatReport(sweepScene(scene(), fakeGit().git).run, new Map());
    const recorded = (first.record as { reported: Record<string, Reported> }).reported;
    const again = formatReport(sweepScene(scene(), fakeGit().git).run, new Map(Object.entries(recorded))).output.join("\n");
    assert.doesNotMatch(again, /skip \d\./);
    assert.match(again, /kept 1\. feature\/unmerged at 2222222222 .* \(first reported \d{4}-\d\d-\d\d \d\d:\d\d\)/);
    assert.match(again, /kept 2\. refs\/backup\/feature\/lost/);
  });
});

describe("readT3", () => {
  let scratch = "";
  before(() => (scratch = mkdtempSync(join(tmpdir(), "t3-git-sweep-t3-"))));
  after(() => rmSync(scratch, { recursive: true, force: true }));
  const empty = { branch: null, worktreePath: null, settledOverride: null, settledAt: null, lineage: null };

  // A T3 database holding the threads given, all in project p.
  function database(name: string, threads: { id: string; title?: string; archived?: string; deleted?: string; payload: object }[], dropColumn?: string) {
    const path = join(scratch, `${name}.sqlite`);
    const db = new DatabaseSync(path);
    db.exec(`create table projection_projects (project_id text, workspace_root text)`);
    db.exec(`create table orchestration_v2_projection_threads (thread_id, project_id, title, archived_at, deleted_at, payload_json)`);
    db.exec(`create table orchestration_v2_projection_checkpoints (thread_id text, payload_json text)`);
    db.prepare(`insert into projection_projects values (?, ?)`).run("p", scratch);
    const insert = db.prepare(`insert into orchestration_v2_projection_threads values (?, 'p', ?, ?, ?, ?)`);
    for (const t of threads) insert.run(t.id, t.title ?? t.id, t.archived ?? null, t.deleted ?? null, JSON.stringify(t.payload));
    db.prepare(`insert into orchestration_v2_projection_checkpoints values (?, ?)`).run("a", JSON.stringify({ ref: "refs/t3/x" }));
    if (dropColumn) db.exec(`alter table orchestration_v2_projection_threads drop column ${dropColumn}`);
    db.close();
    return path;
  }

  it("reads each thread's branch, worktree, lineage and how it was done, and each checkpoint's thread", () => {
    const settledAt = "2026-12-20T11:00:00.000Z";
    const path = database("read", [
      { id: "a", deleted: "2026-12-19T00:00:00.000Z", payload: { ...empty, settledOverride: "settled", settledAt } },
      { id: "b", archived: "2026-12-18T00:00:00.000Z", payload: empty },
      { id: "c", payload: { ...empty, settledOverride: "settled", settledAt, branch: "feature/c", worktreePath: "C:/t3/c" } },
      { id: "d", title: "two\nlines", payload: { ...empty, lineage: { parentThreadId: "c", rootThreadId: "a" } } },
    ]);
    const { threads, owners } = readT3(path);
    assert.deepEqual(threads.get("a")!.done, { kind: "deleted", at: Date.parse("2026-12-19T00:00:00.000Z") });
    assert.equal(threads.get("b")!.done!.kind, "archived");
    assert.deepEqual(threads.get("c")!.done, { kind: "settled", at: Date.parse(settledAt) });
    assert.equal(threads.get("c")!.branch, "feature/c");
    assert.equal(threads.get("c")!.worktreePath, "C:/t3/c");
    assert.equal(threads.get("c")!.projectRoot, realpathSync.native(scratch));
    assert.deepEqual([threads.get("d")!.parentId, threads.get("d")!.rootId, threads.get("d")!.done], ["c", "a", null]);
    assert.equal(threads.get("d")!.title, "two lines");
    assert.deepEqual([...owners], [["refs/t3/x", "a"]]);
  });

  it("stops when the database, a column, a payload key or a readable time is missing", () => {
    assert.throws(() => readT3(join(scratch, "none.sqlite")), /T3 database not found/);
    assert.throws(() => readT3(database("column", [], "deleted_at")), /T3 schema changed: orchestration_v2_projection_threads lacks deleted_at/);
    const { lineage: _, ...noLineage } = empty;
    assert.throws(() => readT3(database("key", [{ id: "x", payload: noLineage }])), /T3 schema changed: thread x lacks lineage/);
    const unreadable = { ...empty, settledOverride: "settled", settledAt: "yesterday-ish" };
    assert.throws(() => readT3(database("time", [{ id: "x", payload: unreadable }])), /T3 schema changed: thread x has an unreadable time yesterday-ish/);
  });
});

describe("the command", () => {
  // The exit code and the lines printed to stderr.
  function command(args: string[]): { code: number; printed: string[] } {
    const printed: string[] = [];
    const print = console.error;
    console.error = (line: string) => printed.push(line);
    try {
      return { code: sweepCommand(args), printed };
    } finally {
      console.error = print;
    }
  }

  it("exits 1 and says it stopped when T3's database is missing", () => {
    const { code, printed } = command(["--t3-db", join(tmpdir(), "t3-git-sweep-no-such-db.sqlite")]);
    assert.equal(code, 1);
    assert.equal(printed.length, 1);
    assert.match(printed[0]!, /^sweep: stopped, nothing changed after this point: T3 database not found: /);
  });

  it("exits 2 with the usage line for an unknown argument or an approval without a commit", () => {
    for (const args of [["--bogus"], ["--approve", "feature/x"]]) {
      const { code, printed } = command(args);
      assert.equal(code, 2);
      assert.equal(printed.length, 1);
      assert.match(printed[0]!, /^usage: node sweep\.mts /);
    }
  });
});

describe("squashRuns", () => {
  // A fake patch-id: a diff's id names the range it spans, so `landed` lists the squash merges.
  const patchId = (from: string, to: string) => `${from}..${to}`;

  it("finds a branch squash-merged whole", () => {
    assert.equal(squashRuns(["a", "b", "c"], "m", new Set(["m..c"]), patchId), true);
  });

  it("finds a stacked branch squash-merged one part at a time", () => {
    assert.equal(squashRuns(["a", "b", "c", "d"], "m", new Set(["m..b", "b..d"]), patchId), true);
  });

  it("keeps a branch with a commit after its last squash merge", () => {
    assert.equal(squashRuns(["a", "b", "c"], "m", new Set(["m..b"]), patchId), false);
  });

  it("keeps a branch whose squash merge left out its first commit", () => {
    assert.equal(squashRuns(["a", "b"], "m", new Set(["a..b"]), patchId), false);
  });

  it("keeps a branch with no commits, or a base with none to match", () => {
    assert.equal(squashRuns([], "m", new Set(["m..a"]), patchId), false);
    assert.equal(squashRuns(["a"], "m", new Set(), patchId), false);
  });

  it("gives up after 20 diffs", () => {
    const commits = Array.from({ length: 25 }, (_, i) => `c${i}`);
    let calls = 0;
    const counting = (from: string, to: string) => (calls++, patchId(from, to));
    assert.equal(squashRuns(commits, "m", new Set(["m..c24"]), counting), false);
    assert.equal(calls, 20);
  });
});

describe("repository state", () => {
  let scratch = "";
  before(() => (scratch = mkdtempSync(join(tmpdir(), "t3-git-sweep-state-"))));
  after(() => rmSync(scratch, { recursive: true, force: true }));
  const write = (path: string, text: string) => {
    mkdirSync(dirname(join(scratch, path)), { recursive: true });
    writeFileSync(join(scratch, path), text, "utf8");
  };

  it("finds the branches a rebase or bisect will return to or update, in any worktree", () => {
    write("rebase-merge/head-name", "refs/heads/feature/rebased\n");
    write("worktrees/one/BISECT_START", "feature/bisected\n");
    write("worktrees/two/rebase-merge/head-name", "detached HEAD\n");
    write("worktrees/two/rebase-merge/update-refs", `refs/heads/feature/stacked\n${"1".repeat(40)}\n${"2".repeat(40)}\n`);
    const branches = returnBranches(scratch);
    for (const b of ["feature/rebased", "feature/bisected", "feature/stacked"]) assert.ok(branches.has(b), b);
  });

  it("reads each worktree's path, branch and whether its folder is gone", () => {
    const porcelain = [
      "worktree C:/code/app\nHEAD 1111\nbranch refs/heads/main",
      "worktree C:/t3/a\nHEAD 2222\ndetached",
      "worktree C:/t3/b\nHEAD 3333\nbranch refs/heads/feature/b\nprunable gitdir file points to non-existent location",
    ].join("\r\n\r\n");
    assert.deepEqual(parseWorktrees(porcelain), [
      { path: "C:/code/app", branch: "main", prunable: false },
      { path: "C:/t3/a", branch: null, prunable: false },
      { path: "C:/t3/b", branch: "feature/b", prunable: true },
    ]);
  });

  it("reads the last apply run's record, and reports one it cannot read", () => {
    assert.deepEqual(readState(join(scratch, "nowhere")), { reported: new Map(), error: null });
    write("good/t3-git-sweep.json", JSON.stringify({ reported: { "feature/x": { signature: "s", since: "2026-12-20T00:00:00.000Z" } } }));
    assert.deepEqual([...readState(join(scratch, "good")).reported], [["feature/x", { signature: "s", since: "2026-12-20T00:00:00.000Z" }]]);
    write("bad/t3-git-sweep.json", "{ not json");
    assert.match(readState(join(scratch, "bad")).error!, /t3-git-sweep\.json is unreadable/);
  });
});

// One real run: the git commands themselves, against a repository built by a single fast-import.
describe("a real run", () => {
  let scratch = "";
  before(() => (scratch = realpathSync.native(mkdtempSync(join(tmpdir(), "t3-git-sweep-")))));
  after(() => rmSync(scratch, { recursive: true, force: true }));

  function git(cwd: string, args: string[], input?: string): string {
    const r = spawnSync("git", args, { cwd, encoding: "utf8", ...(input === undefined ? {} : { input }) });
    assert.equal(r.status, 0, `git ${args.join(" ")}: ${r.stderr}`);
    return r.stdout;
  }

  it("deletes landed branches, squashed and conflicting ones included, with their settings, backups and checkpoint refs", () => {
    const repo = join(scratch, "repo");
    git(scratch, ["init", "--quiet", "--ref-format=files", "-b", "main", repo]);
    // release and origin/release hold f = x, and main and origin/main move on to f = z.
    // feature/squashed, based on release, reaches f = x in two commits through f = y, so only the
    // merge test against its own base sees it landed; feature/unmerged stops at f = y.
    // feature/conflicted takes the same two steps on main, whose later f = z makes the merge test
    // conflict, so only the squash runs see it landed as main's f = x.
    // feature/gone is checked out in a worktree whose folder is gone, and feature/rebasing is
    // being rebased in another.
    const legacyRef = `refs/t3/checkpoints/${Buffer.from("t-merged", "utf8").toString("base64url")}/turn/1`;
    const v2Ref = "refs/t3/orchestration-v2/checkpoints/scope/ordinal/0";
    const data = (s: string) => `data ${Buffer.byteLength(s)}\n${s}\n`;
    const commit = (ref: string, mark: number, from: number | null, blob: number | null) =>
      `commit ${ref}\nmark :${mark}\ncommitter Test <test@example.com> 1766000000 +0000\n${data(`commit ${mark}`)}` +
      `${from === null ? "" : `from :${from}\n`}${blob === null ? "" : `M 100644 :${blob} f\n`}`;
    const reset = (ref: string, mark: number) => `reset ${ref}\nfrom :${mark}\n`;
    const stream = [
      `blob\nmark :1\n${data("x")}blob\nmark :2\n${data("y")}blob\nmark :3\n${data("z")}`,
      commit("refs/heads/main", 10, null, null),
      commit("refs/heads/main", 11, 10, 1),
      commit("refs/heads/main", 15, 11, 3),
      commit("refs/heads/feature/squashed", 12, 10, 2),
      commit("refs/heads/feature/squashed", 13, 12, 1),
      commit("refs/heads/feature/unmerged", 14, 10, 2),
      commit("refs/heads/feature/conflicted", 16, 10, 2),
      commit("refs/heads/feature/conflicted", 17, 16, 1),
      ...[
        "refs/heads/release",
        "refs/heads/feature/merged",
        "refs/heads/feature/gone",
        "refs/heads/feature/rebasing",
        "refs/backup/feature/merged",
        "refs/backup/feature/lost",
        "refs/remotes/origin/release",
        v2Ref,
        legacyRef,
      ].map((ref) => reset(ref, 11)),
      reset("refs/remotes/origin/main", 15),
    ].join("");
    const marks = join(scratch, "marks");
    git(repo, ["fast-import", "--quiet", `--export-marks=${marks}`], stream);
    const landed = readFileSync(marks, "utf8").match(/^:11 (\w+)$/m)![1]!;
    const gitDir = join(repo, ".git");
    const write = (path: string, text: string) => {
      mkdirSync(dirname(join(gitDir, path)), { recursive: true });
      writeFileSync(join(gitDir, path), text, "utf8");
    };
    write("refs/remotes/origin/HEAD", "ref: refs/remotes/origin/main\n");
    // Origin is the repository itself, which spares cloning one.
    const config = `[remote "origin"]\n\turl = .\n\tfetch = +refs/heads/*:refs/remotes/origin/*\n[branch "feature/merged"]\n\tt3-merge-base = main\n[branch "feature/squashed"]\n\tt3-merge-base = release\n[branch "feature/conflicted"]\n\tt3-merge-base = main\n`;
    write("config", readFileSync(join(gitDir, "config"), "utf8") + config);
    // Linked worktrees as git records them, their folders never made. An index keeps the
    // maintenance a fetch runs from pruning them.
    for (const [id, head] of [["gone", "ref: refs/heads/feature/gone"], ["rebasing", landed]] as const) {
      write(`worktrees/${id}/gitdir`, `${join(scratch, id, ".git").replace(/\\/g, "/")}\n`);
      write(`worktrees/${id}/commondir`, "../..\n");
      write(`worktrees/${id}/HEAD`, `${head}\n`);
      write(`worktrees/${id}/index`, "");
    }
    write("worktrees/rebasing/rebase-merge/head-name", "refs/heads/feature/rebasing\n");
    write("t3-git-sweep.json", "{ not json");

    const db = join(scratch, "statev2.sqlite");
    const sql = new DatabaseSync(db);
    sql.exec(`create table projection_projects (project_id text, workspace_root text)`);
    sql.exec(`create table orchestration_v2_projection_threads (thread_id, project_id, title, archived_at, deleted_at, payload_json)`);
    sql.exec(`create table orchestration_v2_projection_checkpoints (thread_id text, payload_json text)`);
    sql.prepare(`insert into projection_projects values ('p', ?)`).run(repo);
    const settledAt = new Date(Date.now() - hours(25)).toISOString();
    const insert = sql.prepare(`insert into orchestration_v2_projection_threads values (?, 'p', ?, null, null, ?)`);
    for (const name of ["merged", "squashed", "conflicted", "unmerged", "gone", "rebasing"]) {
      const payload = { branch: `feature/${name}`, worktreePath: join(scratch, name), settledOverride: "settled", settledAt, lineage: null };
      insert.run(`t-${name}`, name, JSON.stringify(payload));
    }
    sql.prepare(`insert into orchestration_v2_projection_checkpoints values ('t-merged', ?)`).run(JSON.stringify({ ref: v2Ref }));
    sql.close();

    const script = fileURLToPath(new URL("./sweep.mts", import.meta.url));
    // An approval is an instruction to delete, so this run applies.
    const approve = `refs/backup/feature/lost@${landed.slice(0, 10)}`;
    const run = spawnSync(process.execPath, [script, "--t3-db", db, "--approve", approve], { cwd: repo, encoding: "utf8" });
    assert.equal(run.status, 0, run.stderr);
    assert.match(run.stdout, /^sweep: 4 deleted, 2 checkpoint refs of 1 threads, 1 to answer, 1 errors \(0 held by unsettled threads, 1 still in a worktree, 1 in a missing worktree \(git worktree prune\)\)/);
    assert.match(run.stdout, /deleted branch feature\/merged at \w{10} \(tip on origin\/main\), with refs\/backup\/feature\/merged/);
    assert.match(run.stdout, /deleted branch feature\/squashed at \w{10} \(merging it into origin\/release changes nothing\)/);
    assert.match(run.stdout, /deleted branch feature\/conflicted at \w{10} \(its commits were squash-merged into origin\/main\)/);
    assert.match(run.stdout, /deleted refs\/backup\/feature\/lost at \w{10} \(approved\)/);
    assert.match(run.stdout, /deleted 2 checkpoint refs of thread t-merged/);
    assert.match(run.stdout, /error: .*t3-git-sweep\.json is unreadable/);
    assert.match(run.stdout, /skip 1\. feature\/unmerged at \w{10} \(approve feature\/unmerged@\w{10}\): 1 commit not on origin\/main/);
    const refs = git(repo, ["for-each-ref", "--format=%(refname)"]).split(/\r?\n/).filter(Boolean);
    assert.deepEqual(refs, [
      "refs/heads/feature/gone",
      "refs/heads/feature/rebasing",
      "refs/heads/feature/unmerged",
      "refs/heads/main",
      "refs/heads/release",
      "refs/remotes/origin/HEAD",
      "refs/remotes/origin/main",
      "refs/remotes/origin/release",
    ]);
    assert.doesNotMatch(readFileSync(join(gitDir, "config"), "utf8"), /feature\/(merged|squashed|conflicted)/);
    assert.deepEqual([...readState(gitDir).reported.keys()], ["feature/unmerged"]);
  });
});
