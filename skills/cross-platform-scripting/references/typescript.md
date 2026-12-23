# TypeScript

TypeScript that Node or Bun runs directly by stripping types, checked by `tsc` in strict mode.

## Run

Name the script with `.mts`, so Node and `tsc` both treat it as an ES module whatever the nearest `package.json` says. Run `node script.mts`. Node 22.18 or newer strips types by default; older versions fail. In a Bun project run `bun script.mts`, and import only `node:` built-in modules so the script runs under both.

Neither runtime checks types, so the check below is the script's only type check. Stripping erases types and nothing else:

- Use no `enum`, `namespace` or constructor parameter properties.
- Import local files with their `.mts` extension.

For a script that Node runs many times in a row, set `NODE_COMPILE_CACHE` to a cache directory to cut startup.

## Check

Use the project's package manager and check command if it has them. Otherwise create a private `package.json` at the project root, never inside a folder that ships, such as a skill's folder. Pin `typescript` 6 or newer and `@types/node` to exact versions in its `devDependencies`, taking the types from the Node floor's release line, such as `22.18.x` for Node 22.18, so APIs newer than the floor fail the check. Commit the lockfile, put the check in a `"check"` script so a hook, CI or person can run `npm run check`, and tell the user that a fresh clone needs `npm ci` first.

Check explicit files with flags, run from the directory holding `node_modules` or below it, using `bunx tsc` in a Bun project:

```sh
npx tsc --ignoreConfig --noEmit --skipLibCheck --strict --module nodenext --types node --noUncheckedIndexedAccess --exactOptionalPropertyTypes --noImplicitReturns --noImplicitOverride --noFallthroughCasesInSwitch --noPropertyAccessFromIndexSignature --noUnusedLocals --noUnusedParameters --allowUnreachableCode false --erasableSyntaxOnly --verbatimModuleSyntax --rewriteRelativeImportExtensions script.mts
```

`--ignoreConfig` keeps any `tsconfig.json` in this or a parent directory out of the check. From outside the project, add `--typeRoots <project>/node_modules/@types`. If the project runs typescript-eslint, also run it with `@typescript-eslint/no-floating-promises` enabled.

For several scripts, put the same options in a config named for the check, such as `tsconfig.check.json`, with `"noEmit": true` and an `include` that globs the script folders, and make the `"check"` script `tsc -p tsconfig.check.json`. Selected by name, it leaves the project's own `tsconfig.json` alone. Name files or use `include`, never a shell glob: npm runs scripts through `cmd.exe` on Windows, which does not expand them.

Keep tests out of `"check"`. Add a `"test"` script, such as `node --test` with explicit files, only when the project has tests and nothing runs them.

## Write

- Run programs by name with `spawnSync` or `execFile` and an argument array. Node searches `PATH`, and a missing program fails with `ENOENT`.
  - On Windows, Node finds only `.exe` and `.com` files and refuses `.cmd` and `.bat` files without a shell, failing with `EINVAL`, so call a program's `.exe` where one exists. For a program that has only a `.cmd` launcher, run `cmd.exe` with `/d /s /c`, the launcher's quoted path and validated arguments, and set `windowsVerbatimArguments`.
- `spawnSync` and `execFile` buffer at most 1 MiB of output by default; past that they kill the program and fail with `ENOBUFS`. Raise `maxBuffer` for programs that can print more.
- Set `timeout` on `spawnSync`, or pass `signal: AbortSignal.timeout(ms)` to an async call. Either kills the program when time runs out.
- Run independent waits with `Promise.allSettled`, which collects every outcome. `Promise.all` rejects on the first failure but leaves the other tasks running; to stop them, pass one `AbortSignal` to every task and abort it. Bound concurrency with a fixed number of workers taking tasks from a shared queue. CPU-bound work needs `worker_threads`.
- Use `node:path`, `os.tmpdir()` with `fs.mkdtempSync`, and pass `"utf8"` to every file read and write.

## Packages

Add an approved package to the project's `dependencies`. Users then run `npm install` or `bun install` before the first run.

## Blind spots

`tsc` accepts all of these:

- An un-awaited promise. `await` or return every promise.
- An ignored exit status. Check both `status` and `error` from `spawnSync`, or catch the rejection from a promisified `execFile`.
- `JSON.parse` returns `any`. Assign the result to `unknown` and narrow it with checks.
- An unclosed `FileHandle`. Close each one in `finally`, or use whole-file APIs such as `readFileSync`.
- An option valid on only one OS. Node's types describe every OS's API on every OS. Guard OS-specific calls and options with `process.platform`.
- A command passed as a string. `exec` and `shell: true` hand the string to a shell.

## Ship

Ship the `.mts` file. Users need Node 22.18 or newer, or Bun. `typescript` and `@types/node` are needed only for development.
