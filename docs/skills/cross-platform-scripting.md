# Cross-Platform Scripting

Chooses a language for a cross-platform script that a skill or repository ships, then has the agent write it on the standard library and check it strictly before the first run, so every agent picks the same language and the same strict checks for the same situation.

## Invocation

Follow the implicit user- and model-invoked pattern in [skill mechanics](../../skills/writing-for-agents/references/SKILL-MECHANICS.md#invocation), with the description `Use when the user requests "cross-platform script" or wants to write, extend or choose the language of a script that a skill or repository ships.`

- The model branch covers only scripts a skill or repository ships: scripts committed for other people or agents to run. The phrase "cross-platform script" lets the user apply the skill to any other script.
  - _Why:_ consistency matters most for shipped scripts, including one inside a skill the agent is authoring. Scratch and helper scripts the agent writes to finish its own task stay with its default judgment, which a broader trigger would override at the cost of provisioning checkers for throwaway code.
- Extending a shipped script is in scope.
  - _Why:_ edits introduce the same defects as new code, and the Check step keeps an extension proportionate (see below).
- The skill stays model-callable, so another skill that ships a helper script can name it.

## Evidence

The behavior below comes from a December 2026 comparison of the five languages, which is unpublished. It ran on one x86-64 Ubuntu 20.04 machine (old, 2 cores), with Python 3.15, Node 26 with TypeScript 7, Go 1.27, .NET 11 and Rust 1.100. Each language had equivalent standard-library-only programs, a defect suite of 21 bug categories with valid controls, and probes of 28 standard-library features. Every script was timed cold, unchanged, edited and precompiled.

On 2026-12-15, every command in the references was run on the same machine with Go 1.27.5, Rust 1.100.1, .NET SDK 10.0.405, Bun 1.4.5, TypeScript 7.0.2, Ruff 0.17.7 and Pyright 1.1.414. Windows, macOS and WSL were never run: their claims come from documentation or from the cross-platform static checks, run on Linux. Each _Why:_ below marks which kind of evidence it rests on.

The repeatable-check and floor rules were added on 2026-12-23, after this repository's own scripts showed the gaps. Their Windows claims were validated on Windows 11 with Node 26.15 and Python 3.12; the rest come from documentation, as marked.

## Behavior

- Choose by requirement first, then by ecosystem fit:
  1. A language the user names, the language of a script being extended, or the language shared by the existing scripts the new one joins.
  2. Go for a binary that needs nothing installed, or when concurrency is the script's core.
  3. Rust when compile-time guarantees come first.
  4. C# in a C# repository whose effective SDK, from `dotnet --version` run inside it, is 10 or newer.
  5. TypeScript when the project already uses Node or Bun, not counting a `package.json` that exists only to run checks.
  6. Python otherwise.
  - _Why:_ this is the user's ranking after the comparison. Python scored highest in six of seven weighted profiles and in a check scored on measured data alone:
    - No rebuild after edits: 26–111 ms runs.
    - The broadest standard library: 27/28 features.
    - The configuration the skill uses caught 17 of 21 defects: 14 by Pyright and 3 by Ruff.
  - _Why:_ matching a new script to the scripts beside it keeps one language per folder, which matters more than ecosystem fit.
  - _Why:_ TypeScript's `tsc` caught 15 of 21 in about 0.4 s, but Node has the weaker standard library (18/28), and nothing checks a script unless `tsc` runs.
  - _Why:_ the repeatable TypeScript check can add a root `package.json` to a project that had none; counting it would steer every later script to TypeScript.
  - _Why:_ Go caches `go run` executables (reruns in 126–151 ms) and cross-compiles static binaries, but its checks miss ignored errors, nil dereferences and non-exhaustive switches.
  - _Why:_ Rust's compiler caught 14 of 21 defects as errors or warnings, the most, but its standard library covered 7/28 features.
  - _Why:_ file-based apps need SDK 10 or later, and a `global.json` pinning an older SDK made `dotnet script.cs` exit 155 in validation.
- Point to one reference per language from the Choose step, and have the agent read only the chosen one. The skill has three steps: Choose, Write, Check.
  - _Why:_ each run needs one language's commands, so the others stay disclosed. A separate setup step held only the pointer.
- For a language without a reference, apply the shared rules and the language's standard linter, and tell the user what the missing reference means for portability.
  - _Why:_ rule 1 honors a named language, such as bash or PowerShell, that the references don't cover.
- Prefer the standard library, ask before adding a package, and give each reference one way to add an approved package.
  - _Why:_ in the offline test, cold runs needed no network in every language except C# with an empty NuGet cache. A dependency adds a download and, outside C# and PEP 723, a manifest.
- Run programs directly, by name where the language searches `PATH`, and kill a program whose timeout expires.
  - _Why:_ validated: Node, .NET and Rust search `PATH` for a bare name and report a missing program as `ENOENT`, `Win32Exception` and `NotFound`, so a hand-written lookup adds code without adding safety. On Windows, Node finds only `.exe` and `.com` files (libuv source).
  - _Why:_ validated: cancelling .NET's `WaitForExitAsync` leaves the program running; `Kill(entireProcessTree: true)` ended it and its grandchild. Go's `CommandContext` blocked for 36 s on a surviving grandchild until `WaitDelay` was set. Rust's `try_wait` loop timed out falsely when unread output filled the 64 KiB pipe.
- Prefer APIs that exist on every OS, and branch around the rest at runtime or at compile time.
  - _Why:_ a runtime branch cannot hide a symbol that fails to compile on another OS, such as Go's `syscall.Kill` or Rust's `std::os::unix`.
- Run waits concurrently only when running them in sequence would noticeably slow the script, with a bound, a fixed output order and every failure reported. Choose Go when concurrency is the script's core, and give every reference its concurrency idiom.
  - _Why:_ concurrency adds synchronization and interleaved-output bugs to scripts that gain nothing from it.
  - _Why:_ Go's goroutines, `context` and `exec.CommandContext` make fan-out, timeouts and cancellation the default style, and they give true parallelism.
  - _Why:_ most scripts only wait on processes and I/O, which every standard library handles. Python threads release the GIL while waiting, so Python stays the default.
  - _Why:_ static checks differ on concurrency bugs:
    - Rust rejects data races at compile time.
    - Pyright, C# (CS4014) and Rust (`unused_must_use`) caught the un-awaited async call in the defect suite.
    - `tsc` and Go missed it.
    - Go finds data races only at runtime, with `-race`.
  - _Why:_ `Promise.all` rejects early but leaves the other tasks running, so the TypeScript reference cancels through an `AbortSignal`.
- Run the reference's checks and the project's own configured checkers, and finish with zero blocking diagnostics. Report each OS as ran, checked or unchecked, and name a check that could not run.
  - _Why:_ the project's checkers carry its own requirements, and the skill's checks are the consistent minimum.
  - _Why:_ advisory passes, such as .NET's `latest-all`, flag correct code, so only blocking diagnostics gate the work. TypeScript has no per-OS check, and nothing ran on Windows or macOS, so a single "passed" would overstate the evidence.
- When extending a script that already fails the checks, fix each new diagnostic and each one in changed code, report the rest, and format only an already formatted file.
  - _Why:_ a strict check on an older script can demand a rewrite the user didn't ask for.
- Run the script once with representative arguments and once on a failure path, against a scratch directory or in a dry-run mode, and ask before any effect beyond the requested work.
  - _Why:_ a shipped script may delete, deploy or reconfigure, and the check run must not do so by accident.
- Require no tests beyond the project's own requirements.
  - _Why:_ static checks plus a representative run are the gate the comparison measured. Tests belong to a separate request.
- Leave the check repeatable: use the project's pinned checkers and check command, else pin each checker's version and record the commands where the project runs or documents its checks. Count it in the done condition.
  - _Why:_ in this repository, `t3-git-sweep`'s `sweep.mts` shipped with no committed `package.json` or check command, so nothing could rerun its `tsc` check. A check nobody can rerun lapses with the next edit.
  - _Why:_ pinned versions keep a new checker release from failing an unchanged script.
- List each checker's blind spots and require code that guards those that apply.
  - _Why:_ these are the defect-suite cases that each checker passed and that failed at runtime or went unnoticed. Unchecked parsed JSON was one in every language.
- Keep a number in the skill only where it changes what the agent does: an expected wait or a size that bears on shipping source or binaries. Benchmark comparisons stay here.
  - _Why:_ the benchmark machine was a 2012 two-core APU, so absolute timings don't transfer.
- In Python, use the floor the user names, else the project's `requires-python`, else the `python3` that macOS's Command Line Tools install, looked up when choosing. Record the floor's reason where it is stated.
  - _Why:_ `.python-version` selects an interpreter, which can be newer than the oldest version users run.
  - _Why:_ the earlier default, the oldest CPython still receiving security fixes, gave `babysit-pr`'s script a 3.11 floor that macOS users and Ubuntu 22.04 (3.10) could not run without installing Python. Documented: in 2026 the Command Line Tools still install 3.9.6 as `/usr/bin/python3`, the oldest interpreter a user is likely to have, while Windows ships none, RHEL 9 and Debian 11 ship 3.9, and later Debian and Ubuntu releases 3.10 or newer.
  - _Why:_ a stale floor errs safely while it is too low, since every newer interpreter still runs the script; it does harm only when raised past what users have. A recorded reason guards that edit, so floors need no periodic review, and checkers that drop a floor fail loudly.
- In Python, pin Pyright and Ruff, as the project's own pins or as `uvx tool@<version>`, and run `ruff format --check` in a hook or CI.
  - _Why:_ unpinned `uvx` fetches the latest release, so a new rule can fail an unchanged script. `ruff format` without `--check` rewrites files, which a check must never do.
- In Python, say that Ruff checks the executable bit only on Linux and macOS, and record it with `git update-index --chmod=+x`.
  - _Why:_ observed in this repository's CI on 2026-12-23: six scripts with shebangs, stored without the bit, passed Ruff on Windows and failed EXE001 on Linux. `git update-index` sets the mode Git checks out, which Windows working files cannot carry.
- In Python, put `# pyright: strict` in the file, and pass the floor version and each platform on the command line. Leave `reportUnreachable` off.
  - _Why:_ tested. The comment needs no config file beside the script, overrides a project config set to `basic`, and caught 14 of the 21 defect cases with no false positives on any platform. With `reportUnreachable=error`, Pyright flagged ordinary `sys.platform` guards as unreachable, differently on each platform. It also flagged the standard `assert_never` fallback arm. Leaving it off loses only the "code after return" case.
  - _Why:_ the `--pythonplatform Windows` check caught a Unix-only call that the Linux check passed. The CLI accepts one platform per run, so the reference runs three.
- In Python, run Ruff with every rule selected, minus style-only rules and S603, and format before linting. Default to `check=True`.
  - _Why:_ Ruff found the ignored subprocess status (PLW1510), the unmanaged file handle (SIM115) and `shell=True` (S602), which Pyright missed. Formatting first cleared the only findings left on the benchmark scripts, which were line-length.
  - _Why:_ an explicit `check=False` satisfies PLW1510 even when the code never reads `returncode`. Validated: `check=True` with `CalledProcessError` handling passes every check.
- In Python, check a script with approved PEP 723 packages using `--pythonpath "$(uv python find --script script.py)"`.
  - _Why:_ validated: without the script's environment, Pyright reported the packages' imports as unknown.
- In TypeScript, name scripts `.mts` and check them with `tsc` flags rather than a `tsconfig.json`, including `--ignoreConfig`.
  - _Why:_ tested. `tsc` treats `.ts` files as CommonJS unless the nearest `package.json` sets `"type": "module"`, and it then rejected every import. `.mts` passed both `tsc` and Node's type stripping.
  - _Why:_ a `tsconfig.json` beside the script could overwrite a project's own and sweep in unrelated scripts. Flags match Python's approach and ship nothing beside the script. Validated: with files on the command line, `tsc` 7 stopped with TS5112 when any `tsconfig.json` sat in the working directory or a parent, and `--ignoreConfig` fixed that. It works from TypeScript 6; TypeScript 5.9 rejects the flag.
  - _Why:_ `--strict` is the default only from TypeScript 6, so it stays explicit; `--noEmit` is required, or `tsc` writes `.mjs` files.
- In TypeScript, reuse the project's package manager and check command; else create a private root `package.json`, never in a folder that ships, with `typescript` and `@types/node` pinned exactly, the types from the Node floor's release line, a committed lockfile, and a `"check"` script. Tell the user a fresh clone needs `npm ci`.
  - _Why:_ the earlier "a `package.json` beside the script" put a manifest inside a shipped folder, such as a skill's, where users install it.
  - _Why:_ documented: `npm exec -p` exposes a temporary package's binaries on `PATH`, but `tsc` finds types only in enclosing `node_modules/@types` folders, so a manifest-free pinned `npx` misses `@types/node`.
  - _Why:_ types from a newer Node line accept APIs the floor lacks; DefinitelyTyped versions follow the runtime's, so the floor's line approximates its API.
- For several scripts, allow a config named for the check, such as `tsconfig.check.json`, whose `include` globs the script folders, run with `tsc -p`.
  - _Why:_ it spares a file list that drifts as scripts are added. Selected by name, it neither overrides nor is overridden by the project's `tsconfig.json`, which keeps the reasons for `--ignoreConfig` intact.
  - _Why:_ npm runs scripts through `cmd.exe` on Windows, which does not expand globs, so a glob on the `tsc` command line fails there.
- Keep tests out of `"check"`, and add a `"test"` script only when the project has tests and nothing runs them.
  - _Why:_ a check must be safe to run before the script ever has, and a hook may select tests separately.
- In TypeScript on Windows, run a `.cmd`-only program through `cmd.exe /d /s /c` with its quoted path, validated arguments and `windowsVerbatimArguments`, and raise `maxBuffer` for large output.
  - _Why:_ validated with Node 26.15 on Windows: spawning a `.cmd` launcher directly failed with `EINVAL`, and the `cmd.exe` form ran it.
  - _Why:_ validated: 2 MiB of output from `spawnSync` failed with `ENOBUFS` at the default 1 MiB `maxBuffer`, and succeeded once it was raised.
- In a Bun project, run with `bun script.mts` and check with `bunx tsc` and the same flags.
  - _Why:_ validated with Bun 1.4.5. `bun check` works, but it has no `--ignoreConfig` and always loads the nearest `tsconfig.json`.
- In Go, fail a hook or CI run when `gofmt -l` prints a file name.
  - _Why:_ documented in the gofmt source: `-l` exits 0 whether or not files need formatting.
- In Go, run `go run script.go` without `-trimpath`, and keep `-trimpath` for `go build`.
  - _Why:_ validated: `-trimpath` does let a second clone reuse the cached executable, but the saving is about 0.3 s per new clone, too little to lengthen every documented run command.
- In Rust, write a Cargo package with the given lint table rather than a `-Zscript` single file.
  - _Why:_ `cargo -Zscript` needs nightly as of Rust 1.100 (rust-lang/cargo#12207).
  - _Why:_ the opt-in lints `unwrap_used`, `expect_used` and `indexing_slicing` caught missing keys, out-of-range indexes and unchecked `Option`s, with no false positives on the controls.
  - _Why:_ checking for a Windows target caught a Unix-only call that the Linux build passed. Validated: Clippy checks foreign targets without their linkers, but rustup's minimal profile lacks `rustfmt`.
- In Rust, record the `rustup component add` and `rustup target add` commands beside the checks, and leave a root `rust-toolchain.toml` to projects that want one toolchain.
  - _Why:_ the commands make the checks repeatable without imposing a version. A toolchain file governs all the project's Rust work and can trigger downloads.
  - _Why:_ documented: rustup reads overrides from the working directory upward, so `cargo run --manifest-path` from elsewhere ignores the project's pin.
- In C#, run with `dotnet script.cs -- <args>`, and add `NuGetAudit=false` for offline use.
  - _Why:_ validated: without `--`, `dotnet` took `-c x` as its own option and the script received no arguments. The comparison's 2.3 s slowdown without `--` did not reproduce.
  - _Why:_ with `TreatWarningsAsErrors`, NU1900 failed offline builds when the audit could not download vulnerability data.
  - _Why:_ file-based apps default to Native AOT, so reflection-based JSON raised IL2026/IL3050, which became errors.
  - _Why:_ validated: a parent directory's `Directory.Build.props` applied to the script, and a `#:property` line overrode it.
- Treat .NET's `AnalysisLevel=latest-all` as advisory, run with `--no-incremental`.
  - _Why:_ it found the resource leak (CA2000), but flagged CA1849 and CA2007 on a correct async control. Validated: without `--no-incremental`, a script built earlier skipped compiling and reported nothing, and CA2000 missed objects returned by `Process.Start`.
