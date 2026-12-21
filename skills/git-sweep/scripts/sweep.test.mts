// Tests sweep.mts: its planning rules with a fixed clock, and whole runs against a scratch
// repository and T3 database. Run `node --test skills/git-sweep/scripts/sweep.test.mts`.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { after, describe, it } from "node:test";
import { fileURLToPath } from "node:url";
import { type Thread, holdOf, ownedBranches, planCheckpoints } from "./sweep.mts";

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

// Whole runs: a repository with an origin, a T3 database, and the script run as a user runs it.
describe("sweep", () => {
  const script = fileURLToPath(new URL("./sweep.mts", import.meta.url));
  const scratch = realpathSync.native(mkdtempSync(join(tmpdir(), "git-sweep-")));
  after(() => rmSync(scratch, { recursive: true, force: true }));

  function git(cwd: string, ...args: string[]): string {
    const r = spawnSync("git", args, { cwd, encoding: "utf8" });
    assert.equal(r.status, 0, `git ${args.join(" ")}: ${r.stderr}`);
    return r.stdout.trim();
  }

  // Builds a repository whose origin `main` holds feature/merged and feature/live; feature/unmerged has a
  // commit of its own; feature/by-hand was made by hand; feature/live is checked out in a worktree.
  // `goneWorktree` adds feature/gone, a released branch whose worktree folder was deleted by hand;
  // `extraPayload` adds a thread with that payload.
  function setup(name: string, schema: { dropThreadColumn?: string; goneWorktree?: boolean; extraPayload?: object } = {}) {
    const dir = join(scratch, name);
    const origin = join(dir, "origin.git");
    const repo = join(dir, "repo");
    mkdirSync(repo, { recursive: true });
    git(dir, "init", "--quiet", "--bare", "-b", "main", origin);
    // A lock file blocks a deletion only in the files ref format.
    git(repo, "init", "--quiet", "--ref-format=files", "-b", "main");
    git(repo, "config", "user.name", "Test");
    git(repo, "config", "user.email", "test@example.com");
    const commit = (file: string) => {
      writeFileSync(join(repo, file), file, "utf8");
      git(repo, "add", file);
      git(repo, "commit", "--quiet", "-m", file);
      return git(repo, "rev-parse", "HEAD");
    };
    commit("base.txt");
    git(repo, "remote", "add", "origin", origin);
    git(repo, "push", "--quiet", "-u", "origin", "main");
    git(repo, "remote", "set-head", "origin", "main");
    for (const branch of ["feature/merged", "feature/by-hand", "feature/unmerged", "feature/live"]) git(repo, "branch", branch);
    git(repo, "switch", "--quiet", "feature/merged");
    const merged = commit("merged.txt");
    git(repo, "push", "--quiet", "origin", "feature/merged:main");
    git(repo, "switch", "--quiet", "feature/unmerged");
    const unmerged = commit("unmerged.txt");
    git(repo, "switch", "--quiet", "main");
    git(repo, "branch", "-f", "feature/by-hand", merged);
    git(repo, "update-ref", "refs/backup/feature/merged", merged);
    git(repo, "update-ref", "refs/backup/feature/by-hand", merged);
    git(repo, "update-ref", "refs/backup/feature/lost", merged);
    const worktree = join(dir, "worktrees", "live");
    git(repo, "worktree", "add", "--quiet", worktree, "feature/live");
    const gone = join(dir, "worktrees", "gone");
    if (schema.goneWorktree) {
      git(repo, "branch", "feature/gone", merged);
      git(repo, "worktree", "add", "--quiet", gone, "feature/gone");
      rmSync(gone, { recursive: true, force: true });
    }
    const v2Ref = "refs/t3/orchestration-v2/checkpoints/scope/ordinal/0";
    const legacyRef = `refs/t3/checkpoints/${Buffer.from("t-merged", "utf8").toString("base64url")}/turn/1`;
    git(repo, "update-ref", v2Ref, merged);
    git(repo, "update-ref", legacyRef, merged);

    const db = join(dir, "statev2.sqlite");
    const sql = new DatabaseSync(db);
    sql.exec(`create table projection_projects (project_id text, workspace_root text, deleted_at text)`);
    sql.exec(`create table orchestration_v2_projection_threads (thread_id, project_id, title, archived_at, deleted_at, payload_json)`);
    sql.exec(`create table orchestration_v2_projection_checkpoints (thread_id text, payload_json text)`);
    sql.prepare(`insert into projection_projects values (?, ?, null)`).run("p", repo);
    sql.prepare(`insert into projection_projects values (?, ?, null)`).run("other", join(dir, "elsewhere"));
    const settledAt = new Date(Date.now() - hours(25)).toISOString();
    const insert = sql.prepare(`insert into orchestration_v2_projection_threads (thread_id, project_id, title, archived_at, deleted_at, payload_json) values (?, ?, ?, null, null, ?)`);
    const payload = (branch: string, worktreePath: string | null) =>
      JSON.stringify({ branch, worktreePath, settledOverride: "settled", settledAt, lineage: null });
    insert.run("t-merged", "p", "Merged work", payload("feature/merged", join(dir, "worktrees", "merged")));
    insert.run("t-unmerged", "p", "Unmerged work", payload("feature/unmerged", join(dir, "worktrees", "unmerged")));
    insert.run("t-live", "p", "Live work", payload("feature/live", worktree));
    insert.run("t-other", "other", "Another repository", payload("feature/by-hand", join(dir, "worktrees", "other")));
    if (schema.goneWorktree) insert.run("t-gone", "p", "Gone worktree", payload("feature/gone", gone));
    if (schema.extraPayload) insert.run("t-extra", "p", "Extra", JSON.stringify(schema.extraPayload));
    sql.prepare(`insert into orchestration_v2_projection_checkpoints values (?, ?)`).run("t-merged", JSON.stringify({ ref: v2Ref }));
    if (schema.dropThreadColumn) sql.exec(`alter table orchestration_v2_projection_threads drop column ${schema.dropThreadColumn}`);
    sql.close();
    return { repo, db, merged, unmerged, v2Ref, legacyRef };
  }

  function sweep(env: { repo: string; db: string }, ...args: string[]) {
    const r = spawnSync(process.execPath, [script, "--t3-db", env.db, ...args], { cwd: env.repo, encoding: "utf8" });
    return { status: r.status, stdout: r.stdout, stderr: r.stderr };
  }

  const refExists = (repo: string, ref: string) => spawnSync("git", ["rev-parse", "--verify", "--quiet", ref], { cwd: repo }).status === 0;

  it("deletes a settled thread's landed branch, its backup and its checkpoint refs, and nothing else", () => {
    const env = setup("apply");
    const dry = sweep(env);
    assert.equal(dry.status, 0, dry.stderr);
    assert.match(dry.stdout, /would delete branch feature\/merged at \w{10} \(tip on origin\/main\), with refs\/backup\/feature\/merged/);
    assert.ok(refExists(env.repo, "refs/heads/feature/merged"), "a dry run deletes nothing");

    const run = sweep(env, "--apply");
    assert.equal(run.status, 0, run.stderr);
    assert.ok(!refExists(env.repo, "refs/heads/feature/merged"));
    assert.ok(!refExists(env.repo, "refs/backup/feature/merged"));
    assert.ok(!refExists(env.repo, env.v2Ref));
    assert.ok(!refExists(env.repo, env.legacyRef));
    for (const kept of ["refs/heads/feature/by-hand", "refs/backup/feature/by-hand", "refs/heads/feature/unmerged", "refs/heads/feature/live"]) {
      assert.ok(refExists(env.repo, kept), `${kept} kept`);
    }
    assert.match(run.stdout, /skip 1\. feature\/unmerged at \w{10} \(approve feature\/unmerged@\w{10}\): 1 commit not on origin\/main/);
    assert.match(run.stdout, /skip 2\. refs\/backup\/feature\/lost at \w{10} \(approve refs\/backup\/feature\/lost@\w{10}\): no T3 thread recorded feature\/lost/);
    assert.ok(refExists(env.repo, "refs/backup/feature/lost"));
  });

  it("deletes an approved item only at the tip it was approved at", () => {
    const env = setup("approve");
    const stale = sweep(env, "--approve", `feature/unmerged@${env.merged.slice(0, 10)}`);
    assert.equal(stale.status, 0, stale.stderr);
    assert.match(stale.stdout, /error: approve feature\/unmerged@\w{10}: feature\/unmerged is now at \w{10}; nothing deleted/);
    assert.ok(refExists(env.repo, "refs/heads/feature/unmerged"));

    const run = sweep(env, "--approve", `feature/unmerged@${env.unmerged.slice(0, 10)}`);
    assert.equal(run.status, 0, run.stderr);
    assert.match(run.stdout, /deleted branch feature\/unmerged at \w{10} \(approved\)/);
    assert.ok(!refExists(env.repo, "refs/heads/feature/unmerged"));
  });

  it("keeps a branch whose worktree folder is gone, and still deletes and reports the rest", () => {
    const env = setup("prunable", { goneWorktree: true });
    const run = sweep(env, "--apply");
    assert.equal(run.status, 0, run.stderr);
    assert.ok(refExists(env.repo, "refs/heads/feature/gone"));
    assert.ok(!refExists(env.repo, "refs/heads/feature/merged"));
    assert.match(run.stdout, /deleted branch feature\/merged/);
    assert.match(run.stdout, /1 in a missing worktree \(git worktree prune\)/);
  });

  it("keeps a branch a worktree is rebasing", () => {
    const env = setup("rebasing");
    const worktree = join(dirname(env.repo), "worktrees", "rebasing");
    git(env.repo, "worktree", "add", "--quiet", worktree, "feature/merged");
    const rebase = spawnSync("git", ["rebase", "--quiet", "--exec", "false", "HEAD~1"], { cwd: worktree, encoding: "utf8" });
    assert.notEqual(rebase.status, 0, "the rebase stops at its failing exec");
    assert.match(git(env.repo, "worktree", "list", "--porcelain"), /detached/);

    const run = sweep(env, "--apply");
    assert.equal(run.status, 0, run.stderr);
    assert.ok(refExists(env.repo, "refs/heads/feature/merged"));
    assert.match(run.stdout, /2 still in a worktree/);
  });

  it("keeps a branch a rebase in a worktree will update", () => {
    const env = setup("updating");
    const worktree = join(dirname(env.repo), "worktrees", "top");
    git(env.repo, "worktree", "add", "--quiet", "-b", "feature/top", worktree, "feature/merged");
    git(worktree, "commit", "--quiet", "--allow-empty", "-m", "top");
    const rebase = spawnSync("git", ["rebase", "--quiet", "--update-refs", "--exec", "false", "HEAD~2"], { cwd: worktree, encoding: "utf8" });
    assert.notEqual(rebase.status, 0, "the rebase stops at its failing exec");

    const run = sweep(env, "--apply");
    assert.equal(run.status, 0, run.stderr);
    assert.ok(refExists(env.repo, "refs/heads/feature/merged"));
  });

  it("reports a deletion that fails, and an unreadable record, on one line each and deletes the rest", () => {
    const env = setup("failing");
    const gitDir = join(env.repo, ".git");
    writeFileSync(join(gitDir, "refs", "heads", "feature", "merged.lock"), "", "utf8");
    writeFileSync(join(gitDir, "git-sweep.json"), "{ not json", "utf8");

    const run = sweep(env, "--apply");
    assert.equal(run.status, 0, run.stderr);
    assert.match(run.stdout, /error: refs\/heads\/feature\/merged: not deleted: /);
    assert.match(run.stdout, /error: .*git-sweep\.json is unreadable/);
    assert.ok(run.stdout.trimEnd().split("\n").slice(1).every((l) => l.startsWith("  ")), run.stdout);
    assert.ok(refExists(env.repo, "refs/heads/feature/merged"));
    assert.ok(refExists(env.repo, "refs/backup/feature/merged"));
    assert.ok(!refExists(env.repo, env.v2Ref));
    assert.ok(!refExists(env.repo, env.legacyRef));
  });

  it("stops before changing anything when a thread lacks a payload key or holds an unreadable time", () => {
    const missing = setup("payload", { extraPayload: { branch: null, worktreePath: null, settledOverride: null, settledAt: null } });
    const run = sweep(missing, "--apply");
    assert.equal(run.status, 1);
    assert.match(run.stderr, /T3 schema changed: thread t-extra lacks lineage/);
    assert.ok(refExists(missing.repo, "refs/heads/feature/merged"));

    const unreadable = { branch: null, worktreePath: null, settledOverride: "settled", settledAt: "yesterday-ish", lineage: null };
    const time = setup("time", { extraPayload: unreadable });
    const timed = sweep(time, "--apply");
    assert.equal(timed.status, 1);
    assert.match(timed.stderr, /T3 schema changed: thread t-extra has an unreadable time yesterday-ish/);
    assert.ok(refExists(time.repo, "refs/heads/feature/merged"));
  });

  it("stops before changing anything when T3's database lacks a column it reads", () => {
    const env = setup("schema", { dropThreadColumn: "deleted_at" });
    const run = sweep(env, "--apply");
    assert.equal(run.status, 1);
    assert.match(run.stderr, /T3 schema changed: orchestration_v2_projection_threads lacks deleted_at/);
    assert.ok(refExists(env.repo, "refs/heads/feature/merged"));
  });
});
