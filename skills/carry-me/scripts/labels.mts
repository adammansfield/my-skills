#!/usr/bin/env node
// Checks a carry-me interview's labels and final recap, in T3 Code, after the user confirms.
//
//   node labels.mts
//
// It reads the current thread through the T3 CLI, from T3CODE_THREAD_ID and T3CODE_CLI_PATH, and
// prints one JSON report:
//
// - status: "ok"; "skipped" outside T3 Code; "incomplete" when the thread could not be read in
//   full or the reply the user confirmed has no recap under a "Decisions still in effect" line.
//   Exit 1 only when incomplete.
// - labels: every label the rounds showed, with its latest kind and title, whether a round marked
//   it "(revisited)" or "(re-asked)", and whether the recap mentions its number.
// - neverShown: numbers up to the highest label that no round showed.
// - repeatedUnmarked: labels a later round showed again without a revisit mark.
// - wrongOpeners: "Continuing after" lines that did not name the highest label so far.
// - missingFromRecap: labels the recap never mentions; a replaced decision belongs here too.
//
// The recap is the last message with that line in the reply before the user's latest message: the
// assistant messages since the user's previous one. Bold labels after the line, in any message,
// are recap entries rather than round items.

import { spawnSync } from "node:child_process";
import { realpathSync } from "node:fs";
import { fileURLToPath } from "node:url";

export type Message = { role: string; text: string };

export type Label = { label: string; title: string; marked: boolean; inRecap: boolean };

export type Report = {
  status: "ok" | "incomplete";
  reason?: string;
  highest: string | null;
  labels: Label[];
  neverShown: string[];
  repeatedUnmarked: string[];
  wrongOpeners: { said: string; highest: string }[];
  missingFromRecap: string[];
};

export type Read =
  | { status: "ok"; messages: Message[] }
  | { status: "skipped" | "incomplete"; reason: string };

export type RunResult = { status: number | null; stdout: string; stderr: string; error?: Error };
export type Run = (command: string, args: string[], verbatim: boolean) => RunResult;

// More messages than any interview holds; a thread that fills it may have been cut short.
export const MessageLimit = 100000;
const CliTimeoutMs = 60 * 1000;
const MaxOutputBytes = 512 * 1024 * 1024;
const TitleLength = 80;

const RecapHeading = /^[\s#>*_]*Decisions still in effect[\s*_:.]*$/im;
// A round item: a line that starts, after any list marker and emoji, with a bold label. One class
// takes the indent, "-" and "+" bullets and emoji, so a long line of punctuation or whitespace
// does not backtrack; only "*" and numbered bullets, which it cannot take, need their own group.
const Header = /^[^\w*]*(?:(?:\*|\d+[.)])\s[^\w*]*)?\*\*([DQ])(\d+)\*\*(\s*\((?:re-asked|revisited)[^)]*\))?\s*[-–—:]\s*(.*)$/u;
const Opener = /Continuing after\s*\**\s*([DQ])(\d+)/i;
const Mention = /(?<![A-Za-z0-9])([DQ])(\d+)(?![0-9])/g;
// "D1–3" joined directly, or "D1 - Q5", "D1 to D5" with the closing label's letter, so a number
// that opens an outcome ("**D1** - 30 s timeout") is not read as the end of a range.
const Range = /(?<![A-Za-z0-9])[DQ](\d+)(?:[-–—](\d+)|\**\s*(?:-|–|—|to|through)\s*\**[DQ](\d+))(?![0-9])/g;
const SafeId = /^[A-Za-z0-9:_.-]+$/;

type Item = { kind: string; number: number; title: string; marked: boolean };

function titleOf(rest: string): string {
  const trimmed = rest.trim();
  const bold = /^\*\*(.+?)\*\*/.exec(trimmed);
  const text = bold?.[1] ?? trimmed.split(/(?<=[.?!])\s/)[0] ?? trimmed;
  const plain = text.replace(/[.:?!]+$/, "").trim();
  return plain.length > TitleLength ? `${plain.slice(0, TitleLength - 1)}…` : plain;
}

function roundPart(text: string): string {
  const heading = RecapHeading.exec(text);
  return heading ? text.slice(0, heading.index) : text;
}

function itemsOf(text: string): Item[] {
  const items: Item[] = [];
  for (const line of roundPart(text).split(/\r?\n/)) {
    const match = Header.exec(line);
    if (!match?.[1] || !match[2]) continue;
    items.push({ kind: match[1], number: Number(match[2]), title: titleOf(match[4] ?? ""), marked: !!match[3] });
  }
  return items;
}

function mentionedNumbers(text: string): Set<number> {
  const numbers = new Set<number>();
  for (const match of text.matchAll(Mention)) numbers.add(Number(match[2]));
  for (const match of text.matchAll(Range)) {
    const from = Number(match[1]);
    const to = Number(match[2] ?? match[3]);
    for (let n = from; n <= to && to - from < 1000; n++) numbers.add(n);
  }
  return numbers;
}

export function analyze(messages: Message[]): Report {
  const empty = { highest: null, labels: [], neverShown: [], repeatedUnmarked: [], wrongOpeners: [], missingFromRecap: [] };
  let lastUser = messages.length;
  for (let i = messages.length - 1; i >= 0; i--) {
    if (messages[i]?.role === "user") {
      lastUser = i;
      break;
    }
  }
  // T3 stores a turn as one message per text segment between tool calls, so the recap may be any
  // of the turn's messages. An older turn's recap would hide the rounds after it, so the search
  // stops at the previous user message.
  let recapIndex = -1;
  for (let i = lastUser - 1; i >= 0 && messages[i]?.role !== "user"; i--) {
    const message = messages[i];
    if (message?.role === "assistant" && RecapHeading.test(message.text)) {
      recapIndex = i;
      break;
    }
  }
  if (recapIndex < 0) {
    return {
      status: "incomplete",
      reason: 'the reply before the confirmation has no recap under a "Decisions still in effect" line',
      ...empty,
    };
  }

  const latest = new Map<number, Item & { firstMessage: number }>();
  const repeated: string[] = [];
  const wrongOpeners: { said: string; highest: string }[] = [];
  let highest: { kind: string; number: number } | null = null;
  for (let i = 0; i <= recapIndex; i++) {
    const message = messages[i];
    if (message?.role !== "assistant") continue;
    const items = itemsOf(message.text);
    if (items.length === 0) continue;
    const opener = Opener.exec(roundPart(message.text));
    if (opener?.[1] && opener[2] && highest && Number(opener[2]) !== highest.number) {
      wrongOpeners.push({ said: `${opener[1]}${opener[2]}`, highest: `${highest.kind}${highest.number}` });
    }
    for (const item of items) {
      const seen = latest.get(item.number);
      if (seen && seen.firstMessage < i && !item.marked && !repeated.includes(`${item.kind}${item.number}`)) {
        repeated.push(`${item.kind}${item.number}`);
      }
      latest.set(item.number, {
        ...item,
        marked: item.marked || (seen?.marked ?? false),
        firstMessage: seen?.firstMessage ?? i,
      });
    }
    for (const item of items) {
      if (!highest || item.number > highest.number) highest = { kind: item.kind, number: item.number };
    }
  }

  const recapText = messages[recapIndex]?.text ?? "";
  const heading = RecapHeading.exec(recapText);
  const inRecap = mentionedNumbers(heading ? recapText.slice(heading.index) : recapText);
  const numbers = [...latest.keys()].sort((a, b) => a - b);
  const labels = numbers.map((n) => {
    const item = latest.get(n);
    return { label: `${item?.kind}${n}`, title: item?.title ?? "", marked: item?.marked ?? false, inRecap: inRecap.has(n) };
  });
  const neverShown: string[] = [];
  for (let n = 1; highest && n <= highest.number; n++) if (!latest.has(n)) neverShown.push(String(n));
  return {
    status: "ok",
    highest: highest ? `${highest.kind}${highest.number}` : null,
    labels,
    neverShown,
    repeatedUnmarked: repeated,
    wrongOpeners,
    missingFromRecap: labels.filter((l) => !l.inRecap).map((l) => l.label),
  };
}

export function cliCommand(
  cliPath: string,
  threadId: string,
  platform: NodeJS.Platform,
): { command: string; args: string[]; verbatim: boolean } {
  const args = ["thread", "show", threadId, "--messages", String(MessageLimit), "--json"];
  if (platform === "win32" && /\.(cmd|bat)$/i.test(cliPath)) {
    // Node refuses to start a .cmd file without a shell. With /s, cmd.exe strips the outer quotes.
    return { command: "cmd.exe", args: ["/d", "/s", "/c", `""${cliPath}" ${args.join(" ")}"`], verbatim: true };
  }
  return { command: cliPath, args, verbatim: false };
}

function isMessage(value: unknown): value is Message {
  if (typeof value !== "object" || value === null) return false;
  const record = value as Record<string, unknown>;
  return typeof record["role"] === "string" && typeof record["text"] === "string";
}

export function readThread(env: Record<string, string | undefined>, run: Run, platform = process.platform): Read {
  const threadId = env["T3CODE_THREAD_ID"];
  const cliPath = env["T3CODE_CLI_PATH"];
  if (!threadId || !cliPath) return { status: "skipped", reason: "not running in T3 Code" };
  if (!SafeId.test(threadId)) return { status: "incomplete", reason: "unexpected characters in T3CODE_THREAD_ID" };
  const { command, args, verbatim } = cliCommand(cliPath, threadId, platform);
  const result = run(command, args, verbatim);
  if (result.error) return { status: "incomplete", reason: `could not run the T3 CLI: ${result.error.message}` };
  if (result.status !== 0) {
    return { status: "incomplete", reason: `the T3 CLI exited ${String(result.status)}: ${result.stderr.trim()}` };
  }
  let parsed: unknown;
  try {
    parsed = JSON.parse(result.stdout);
  } catch {
    return { status: "incomplete", reason: "the T3 CLI printed no JSON" };
  }
  const record = typeof parsed === "object" && parsed !== null ? (parsed as Record<string, unknown>) : {};
  if (record["error"] !== null && record["error"] !== undefined) {
    return { status: "incomplete", reason: `the T3 CLI reported ${JSON.stringify(record["error"])}` };
  }
  const messages = record["messages"];
  if (!Array.isArray(messages) || !messages.every(isMessage)) {
    return { status: "incomplete", reason: "the T3 CLI returned messages in an unexpected shape" };
  }
  if (messages.length >= MessageLimit) {
    return { status: "incomplete", reason: `the thread reached the ${MessageLimit}-message limit` };
  }
  return { status: "ok", messages: messages.map((m) => ({ role: m.role, text: m.text })) };
}

const runCli: Run = (command, args, verbatim) => {
  const result = spawnSync(command, args, {
    encoding: "utf8",
    timeout: CliTimeoutMs,
    maxBuffer: MaxOutputBytes,
    windowsVerbatimArguments: verbatim,
  });
  return result.error
    ? { status: result.status, stdout: result.stdout ?? "", stderr: result.stderr ?? "", error: result.error }
    : { status: result.status, stdout: result.stdout, stderr: result.stderr };
};

export function labelsCommand(env: Record<string, string | undefined>, run: Run): { output: string; exitCode: number } {
  const read = readThread(env, run);
  if (read.status !== "ok") {
    return { output: JSON.stringify(read, null, 1), exitCode: read.status === "incomplete" ? 1 : 0 };
  }
  const report = analyze(read.messages);
  return { output: JSON.stringify(report, null, 1), exitCode: report.status === "incomplete" ? 1 : 0 };
}

function realPath(path: string): string {
  try {
    return realpathSync(path);
  } catch {
    return path;
  }
}

const invokedPath = process.argv[1];
if (invokedPath !== undefined && realPath(invokedPath) === realPath(fileURLToPath(import.meta.url))) {
  const { output, exitCode } = labelsCommand(process.env, runCli);
  process.stdout.write(`${output}\n`);
  process.exitCode = exitCode;
}
