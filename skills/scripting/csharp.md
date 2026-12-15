# C#

A .NET 10+ file-based app: one `.cs` file that `dotnet` builds and runs, with warnings treated as errors.

## Run

Run `dotnet script.cs -- <args>`, keeping the `--`. Without it, `dotnet` takes arguments that match its own options, such as `-c`.

Expect builds:

- **First run on a machine:** downloads about 90 MB of NuGet packages, so it needs the network.
- **New script, clone or worktree:** builds for a few seconds. The build cache is keyed on the file's full path.
- **After an edit:** rebuilds in about a second.

Start the file with:

```csharp
#:property TreatWarningsAsErrors=true
```

If the script must run offline, also add `#:property NuGetAudit=false`. With warnings as errors, an offline build otherwise fails when NuGet's vulnerability audit can't download its data (NU1900).

File-based apps inherit `Directory.Build.props`, `global.json` and NuGet configuration from parent directories, so the repository's build settings apply; a `#:property` line in the script overrides an inherited property. A `global.json` that pins an SDK older than 10 makes the run fail with "A compatible .NET SDK was not found".

File-based apps enable nullable reference types and compile for Native AOT by default. Serialize JSON with a source-generated `JsonSerializerContext`, or with `JsonNode`. Reflection-based serialization raises AOT warnings IL2026 and IL3050, and warnings are errors here.

## Check

Run `dotnet build script.cs`. The build is the check: compiler errors, nullable and exhaustiveness warnings, and the platform analyzer CA1416 all fail it. CA1416 flags Windows-only and Unix-only APIs used without an OS guard.

For an advisory pass, run `dotnet build script.cs --no-incremental -p:AnalysisLevel=latest-all -p:TreatWarningsAsErrors=false` and fix any CA2000 warnings (objects never disposed). Without `--no-incremental`, a script already built reports nothing. That level also flags correct code (CA1849, CA2007), so leave those alone.

## Write

- Start programs with `ProcessStartInfo`, giving the program's bare name, filling `ArgumentList` and setting `UseShellExecute = false`. .NET searches `PATH`, and a missing program throws `Win32Exception`.
- Wait with `WaitForExitAsync` and a `CancellationToken` that times out. Cancelling stops only the wait, so then call `Kill(entireProcessTree: true)`.
- Run independent waits with `Task.WhenAll`, or `Parallel.ForEachAsync` with `MaxDegreeOfParallelism` set, and pass one `CancellationToken` through every task.
- Use `Path.Combine`, `Path.GetTempPath`, `Environment.GetFolderPath`, and `File.ReadAllText(path, Encoding.UTF8)`.

## Packages

Add an approved package with `#:package <Name>@<version>` at the top of the file.

## Blind spots

The default build accepts all of these:

- **A missing dictionary key or an out-of-range index.** Both throw at runtime. Use `TryGetValue`, and check `Count` before indexing.
- **An unchecked exit code.** Check `ExitCode` after the process exits.
- **Unvalidated JSON.** `JsonNode` lookups return null for missing keys and throw on the wrong type. Check each one.
- **An undisposed object.** CA2000 is off by default, and it misses objects returned by factory methods such as `Process.Start`. Wrap every `IDisposable` in `using`.
- **A shell command string.** `cmd /c` and `sh -c` hand the string to a shell. Pass arguments through `ArgumentList` instead.

## Ship

Users need the .NET 10 or newer SDK, about 630 MB; the runtime alone can't run a `.cs` file. The first run on a fresh machine downloads packages, so it fails offline.

`dotnet publish script.cs` produces a Native AOT executable of about 2.5 MB in `artifacts/<name>/`, beside a `.dbg` debug file, and it needs nothing installed. It builds only for the current OS, which needs its C toolchain: clang or gcc on Linux, Xcode on macOS, MSVC on Windows. Build on each OS.
