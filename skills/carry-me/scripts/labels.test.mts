import assert from "node:assert/strict";
import { describe, it } from "node:test";

import { type Message, type Run, MessageLimit, analyze, cliCommand, readThread } from "./labels.mts";

const assistant = (text: string): Message => ({ role: "assistant", text });
const user = (text: string): Message => ({ role: "user", text });

const round1 = assistant(
  [
    "Designing a tidy label checker.",
    "",
    "- 🤖 **D1** - **Read the thread through the CLI.** It avoids the schema.",
    "- 🟢 **D2** - Tests use synthetic threads.",
    "",
    "---",
    "",
    "❓ **Q3** - **Keep TypeScript?**: Rule 5 picks it.",
    "",
    "➡️ Yes.",
  ].join("\n"),
);

const round2 = (lines: string[]): Message => assistant(["Continuing after Q3.", "", ...lines].join("\n"));

const recap = (lines: string[]): Message =>
  assistant(["The frontier is empty.", "", "**Decisions still in effect**", "", ...lines, "", "Shared understanding?"].join("\n"));

const clean: Message[] = [
  user("carry me"),
  round1,
  user("Q3 yes"),
  round2(["- 🟢 **D4** - Raise the output buffer.", "", "❓ **Q5** - **Skip outside T3?**: It needs the CLI.", "", "➡️ Yes."]),
  user("Q5 yes"),
  recap(["- **D1–D2** - CLI reads, synthetic tests.", "- **Q3** - TypeScript.", "- **D4**, **Q5** - Buffer; skip outside T3."]),
  user("yes"),
  assistant("Running the label check."),
];

describe("analyze", () => {
  it("lists every label with its latest kind and title and finds nothing wrong in a clean interview", () => {
    const report = analyze(clean);
    assert.equal(report.status, "ok");
    assert.equal(report.highest, "Q5");
    assert.deepEqual(report.labels, [
      { label: "D1", title: "Read the thread through the CLI", marked: false, inRecap: true },
      { label: "D2", title: "Tests use synthetic threads", marked: false, inRecap: true },
      { label: "Q3", title: "Keep TypeScript", marked: false, inRecap: true },
      { label: "D4", title: "Raise the output buffer", marked: false, inRecap: true },
      { label: "Q5", title: "Skip outside T3", marked: false, inRecap: true },
    ]);
    assert.deepEqual(
      [report.neverShown, report.repeatedUnmarked, report.wrongOpeners, report.missingFromRecap],
      [[], [], [], []],
    );
  });

  it("names a number no round ever showed", () => {
    const thread = [...clean];
    thread[3] = round2(["- 🟢 **D5** - Raise the output buffer."]);
    thread[5] = recap(["- **D1**, **D2**, **Q3**, **D5** - all."]);
    assert.deepEqual(analyze(thread).neverShown, ["4"]);
  });

  it("names a label shown again as new without a revisit mark, and accepts a marked one", () => {
    const repeated = [...clean];
    repeated[3] = round2(["- 🟢 **D2** - Tests use recorded threads.", "- 🟢 **D4** - Raise the output buffer.", "- 🟢 **Q5** - x."]);
    assert.deepEqual(analyze(repeated).repeatedUnmarked, ["D2"]);

    const revisited = [...clean];
    revisited[3] = round2([
      "❓ **Q2** (revisited) - **Use recorded threads?**: They catch format drift.",
      "- 🟢 **D4** - Raise the output buffer.",
      "- 🟢 **Q5** - x.",
    ]);
    const report = analyze(revisited);
    assert.deepEqual(report.repeatedUnmarked, []);
    // A revisited decision may come back as a question; the label follows its latest kind and title.
    assert.deepEqual(report.labels[1], { label: "Q2", title: "Use recorded threads", marked: true, inRecap: true });
  });

  it("names an opener that does not name the highest label so far", () => {
    const thread = [...clean];
    thread[3] = assistant("Continuing after D2.\n\n- 🟢 **D4** - Raise the output buffer.\n- 🟢 **Q5** - x.");
    assert.deepEqual(analyze(thread).wrongOpeners, [{ said: "D2", highest: "Q3" }]);
  });

  it("names labels the final recap never mentions, counting ranges and prose", () => {
    const thread = [...clean];
    thread[5] = recap(["- **D1** - CLI.", "- **Q3** - TypeScript.", "Superseded: D4."]);
    assert.deepEqual(analyze(thread).missingFromRecap, ["D2", "Q5"]);
  });

  it("takes the last recap before the confirmation and ignores labels inside earlier recaps", () => {
    const thread = [
      user("carry me"),
      round1,
      user("Q3 yes"),
      // An earlier recap lists labels as bold items; they are not new labels.
      assistant(["**Decisions still in effect**", "- **D1** - CLI.", "- **D2** - tests.", "- **Q3** - TS."].join("\n")),
      user("D2 should use recorded threads"),
      round2(["- 🔁 **D2** (revisited) - Tests use recorded threads."]),
      user("ok"),
      recap(["- **D1**, **D2** - CLI and recorded tests."]),
      user("yes"),
      // Messages after the confirmation are the agent's current turn.
      assistant("- 🟢 **D9** - stray."),
    ];
    const report = analyze(thread);
    assert.equal(report.highest, "Q3");
    assert.deepEqual(report.repeatedUnmarked, []);
    assert.deepEqual(report.missingFromRecap, ["Q3"]);
    assert.equal(report.labels[1]?.title, "Tests use recorded threads");
  });

  it("reads numbered items and revisit notes, and long punctuation lines quickly", () => {
    const thread = [...clean];
    thread[3] = round2([
      "| Option | Cost |",
      "|-----------|---------|------|",
      "1. 🟢 **D4** - Raise the output buffer.",
      "❓ **Q2** (revisited, on hold) - **Use recorded threads?**: They catch format drift.",
      "- 🟢 **Q5** - x.",
    ]);
    thread[3] = assistant(`${thread[3]?.text ?? ""}\n${" ".repeat(10000)}\n- ${" ".repeat(10000)}`);
    const started = performance.now();
    const report = analyze(thread);
    assert.ok(performance.now() - started < 1000, "a punctuation or whitespace line must not backtrack");
    assert.deepEqual(
      report.labels.map((l) => [l.label, l.marked]),
      [["D1", false], ["Q2", true], ["Q3", false], ["D4", false], ["Q5", false]],
    );
    assert.deepEqual(report.repeatedUnmarked, []);
  });

  it("reads a number after a label as part of its outcome, not the end of a range", () => {
    const thread = [...clean];
    thread[5] = recap(["- **D1** - 30 s CLI timeout.", "- **Q3** - TypeScript.", "- **D4**, **Q5** - x."]);
    assert.deepEqual(analyze(thread).missingFromRecap, ["D2"]);
    thread[5] = recap(["- **D1–2** - CLI, tests.", "- **Q3** - TypeScript.", "- **D4** to **Q5** - x."]);
    assert.deepEqual(analyze(thread).missingFromRecap, []);
  });

  it("is incomplete when the last reply before the confirmation lacks the heading, even after an earlier recap", () => {
    const thread = [
      ...clean.slice(0, 3),
      recap(["- **D1**, **D2**, **Q3** - all."]),
      user("one more"),
      round2(["- 🟢 **D4** - Raise the output buffer."]),
      user("ok"),
      assistant("Recap:\n\n- **D1**, **D2**, **Q3** - all."),
      user("yes"),
    ];
    const report = analyze(thread);
    assert.equal(report.status, "incomplete");
    assert.match(report.reason ?? "", /Decisions still in effect/);
  });

  it("finds the recap in any message of the turn the user confirmed", () => {
    // T3 stores a turn as one message per text segment between tool calls.
    const thread = [...clean.slice(0, 6), assistant("Saved the notes."), assistant("Shall I proceed?"), ...clean.slice(6)];
    const report = analyze(thread);
    assert.equal(report.status, "ok");
    assert.deepEqual(report.missingFromRecap, []);
  });

  it("is incomplete without a recap under the heading", () => {
    const report = analyze([user("carry me"), round1, user("yes")]);
    assert.equal(report.status, "incomplete");
    assert.match(report.reason ?? "", /Decisions still in effect/);
  });
});

describe("readThread", () => {
  const env = { T3CODE_THREAD_ID: "8a9ec418-2707-4e2c-a5ca-3c892f1b3fea", T3CODE_CLI_PATH: "C:\\T3\\t3.cmd" };
  const answering = (stdout: string, status = 0): Run => () => ({ status, stdout, stderr: "" });
  const thread = (messages: unknown, error: unknown = null) => JSON.stringify({ thread: {}, messages, error });

  it("is skipped outside T3 Code", () => {
    assert.equal(readThread({}, answering("{}")).status, "skipped");
    assert.equal(readThread({ T3CODE_THREAD_ID: "x" }, answering("{}")).status, "skipped");
  });

  it("returns the thread's messages", () => {
    const read = readThread(env, answering(thread([{ role: "user", text: "carry me", runId: "r" }])));
    assert.deepEqual(read, { status: "ok", messages: [{ role: "user", text: "carry me" }] });
  });

  it("is incomplete when the CLI fails, reports an error, returns malformed JSON or may have cut the history", () => {
    const failures: [string, Run][] = [
      ["exit", answering("", 1)],
      ["error", answering(thread([], "thread not found"))],
      ["json", answering("not json")],
      ["shape", answering(thread([{ role: "user" }]))],
      ["limit", answering(thread(Array.from({ length: MessageLimit }, () => ({ role: "user", text: "" }))))],
      ["spawn", () => ({ status: null, stdout: "", stderr: "", error: new Error("ENOBUFS") })],
    ];
    for (const [name, run] of failures) assert.equal(readThread(env, run).status, "incomplete", name);
  });

  it("refuses a thread id that a shell could misread", () => {
    assert.equal(readThread({ ...env, T3CODE_THREAD_ID: 'x" & del *' }, answering(thread([]))).status, "incomplete");
  });
});

describe("cliCommand", () => {
  it("runs a .cmd launcher through cmd.exe on Windows and the CLI directly elsewhere", () => {
    assert.deepEqual(cliCommand("C:\\Program Files\\T3\\t3.cmd", "abc-1", "win32"), {
      command: "cmd.exe",
      args: ["/d", "/s", "/c", `""C:\\Program Files\\T3\\t3.cmd" thread show abc-1 --messages ${MessageLimit} --json"`],
      verbatim: true,
    });
    assert.deepEqual(cliCommand("/usr/local/bin/t3", "abc-1", "linux"), {
      command: "/usr/local/bin/t3",
      args: ["thread", "show", "abc-1", "--messages", String(MessageLimit), "--json"],
      verbatim: false,
    });
  });
});
