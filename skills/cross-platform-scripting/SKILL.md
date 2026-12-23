---
name: cross-platform-scripting
description: Use when the user requests "cross-platform script" or wants to write, extend or choose the language of a script that a skill or repository ships.
---

# Cross-Platform Scripting

Write scripts that run unchanged on Windows, macOS and Linux, including WSL. Each script is one source file on the language's standard library, and it passes a strict static check before its first run.

## 1. Choose the language

Hard requirements outrank ecosystem fit. Take the first rule that matches, and tell the user the language and the rule that picked it:

1. **The user names a language, you are extending a script, or the new script joins existing scripts that share one language**: keep that language.
2. **The script must ship as a binary that runs with nothing installed, or concurrency is its core**, such as fanning out over many hosts or files with timeouts and cancellation: Go.
3. **The user puts compile-time guarantees first**, such as data races, unchecked results and non-exhaustive matches failing the build: Rust.
4. **The repository is a C# codebase and `dotnet --version`, run inside it, reports 10 or newer**: a C# file-based app.
5. **The project already uses Node or Bun**: TypeScript. A `package.json` that exists only to run checks does not count.
6. **Otherwise**: Python.

Read only the chosen language's reference: [Python](references/python.md), [TypeScript](references/typescript.md), [Go](references/go.md), [Rust](references/rust.md) or [C#](references/csharp.md). It gives the commands for running, checking and shipping, and lists its checker's **blind spots**: defects that pass the check and fail at runtime.

For a language without a reference, such as bash or PowerShell, follow the rules below and check with that language's standard linter, such as shellcheck or PSScriptAnalyzer. Tell the user there is no reference, and name the operating systems the script cannot run on.

## 2. Write

- **Standard library first.** When the standard library lacks a feature the script needs, ask the user before adding a package. The reference says how to add an approved one.
- **Run programs directly.** Pass arguments as a list so no shell parses them, and check the exit code. Set a timeout, and when it expires, kill the program and fail. When a required program is missing, exit with a message naming it.
- **Build paths with the path API.** Take the home, temp and config directories from the OS.
- **Read and write text as UTF-8**, stated explicitly, since Windows defaults differ.
- **Prefer APIs that exist on every OS.** Branch on the OS around the rest, at runtime, or at compile time where a call cannot compile elsewhere. Give every OS a working path or a clear error.
- **Run waits concurrently when running them in sequence would noticeably slow the script**, such as many subprocesses or downloads. Bound how many run at once, keep the output in a fixed order, wait for every task, and report each failure.
- **Write results to stdout and diagnostics to stderr.** Use JSON when a program or agent reads the output, and exit non-zero on failure.
- **Guard the blind spots that apply**, in code.

When a skill ships the script, write the exact command that runs it on each OS into that skill's instructions.

## 3. Check

Run every check command in the reference, including the checks for the other operating systems, and the project's own configured checkers. Change the code until no check reports a blocking diagnostic. A suppression stays only with a comment explaining why the checker is wrong.

Leave the check repeatable, so a hook, CI or the next person can rerun it. Use the project's pinned checkers and check command where it has them. Otherwise pin each checker's version and record the commands where the project runs or documents its checks, as the reference describes. Tests stay a separate matter.

When extending a script that already fails the checks, record its diagnostics before editing. Fix each new diagnostic and each one in code you changed, and report how many old ones remain. Run the formatter only on a file that was already formatted.

Then run the script here with representative arguments, and once on a failure path if it has one. When the script changes anything, point it at a scratch directory or use its dry-run mode. Ask the user before any effect beyond the requested work, including deleting files in the checkout. If no run is safe, skip it and say so.

Done when no check reports a blocking diagnostic, the check can be rerun with pinned checkers, the script has run here with the expected output and exit code, and each applicable blind spot is guarded. Report each operating system as **ran**, **checked** (by a check for that OS) or **unchecked**, and name any check that could not run instead of counting it as passed.
