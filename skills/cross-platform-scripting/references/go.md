# Go

One `package main` file run by `go run`, checked by the compiler and `go vet` for each OS.

## Run

Run `go run script.go`. A single file that uses only the standard library needs no `go.mod`.

- **Caching:** Go 1.24 and newer cache the built executable, so an unchanged script reruns without compiling.
- **First run:** the first run on a machine compiles the standard library and can take tens of seconds.
- **Edits:** an edited script recompiles in under a second.

## Check

```sh
gofmt -l script.go
go vet script.go
GOOS=windows go vet script.go
GOOS=darwin go vet script.go
GOOS=linux go vet script.go
```

`gofmt -l` lists the file if it needs formatting; fix it with `gofmt -w`. It exits 0 either way, so a hook or CI must fail when it prints a file name. `go vet` type-checks before vetting, so each line is also that OS's compile check. In PowerShell, set `$env:GOOS` instead. If the project runs staticcheck or golangci-lint, run that too.

## Write

- Resolve programs with `exec.LookPath`. Start them with `exec.CommandContext(ctx, path, args...)` under a timeout context, and set `cmd.WaitDelay`, such as 5 seconds, so a grandchild that outlives the killed program can't hold its output open.
- Use `path/filepath`, `os.UserHomeDir`, `os.UserConfigDir` and `os.MkdirTemp`.
- Use portable APIs such as `os.Process.Kill`. A symbol that exists on only some OSes, such as `syscall.Kill`, fails the other OSes' checks.
- Fan out with goroutines. Bound them with a buffered channel used as a semaphore, and share one `context` for cancellation. The code that starts a goroutine waits for it (`sync.WaitGroup`) before returning, and collects its error.
- Run concurrent code once with `go run -race script.go`, since data races pass every static check. It needs a C compiler, and its first run takes about 20 seconds.

## Packages

For an approved module, run `go mod init <name>` and `go get <module>` beside the script, and commit `go.mod` and `go.sum`.

## Blind spots

The compiler and `go vet` accept all of these:

- **An ignored `error`.** Handle every returned error. Assign one to `_` only with a comment saying why that is safe.
- **A nil pointer or nil map.** Check before using one that can be nil.
- **A missing map key.** It returns the zero value. Use `v, ok := m[k]`.
- **An out-of-range index.** Check `len` first.
- **A non-exhaustive `switch`.** Give every switch over a set of constants a `default` that returns an error.
- **An unclosed file.** Write `defer f.Close()` right after a successful open.
- **A Unix-only call.** It compiles on Windows and returns a placeholder; for example, `os.Getuid` returns -1. Branch on `runtime.GOOS`.
- **A JSON field missing from the input.** It decodes to the zero value. Use pointer fields or validate after decoding.
- **A shell command string.** Pass each argument separately, so no `sh -c` or `cmd /C` parses the command.

## Ship

As source, users need Go installed; Go 1.24 or newer is needed for executable caching. As binaries, which need nothing installed, build one per target the users run:

```sh
CGO_ENABLED=0 GOOS=<os> GOARCH=<arch> go build -trimpath -ldflags="-s -w" -o <name>-<os>-<arch> script.go
```

Add `.exe` to the output name for Windows. The usual targets are windows/amd64, windows/arm64, darwin/arm64, darwin/amd64, linux/amd64 and linux/arm64. Each binary is about 2 MB and statically linked. The skill that ships the binaries picks the one for the machine it runs on.
