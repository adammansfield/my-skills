# Rust

A Cargo package with one `src/main.rs`, built with warnings denied and strict Clippy lints.

## Run

Run `cargo run -q --manifest-path <dir>/Cargo.toml -- <args>`.

- **Package, not single file:** single-file `cargo -Zscript` scripts still need nightly as of Rust 1.100, so write a package that stable toolchains run.
- **Files Cargo writes:** Cargo writes `Cargo.lock` and `target/` beside the manifest. Commit `Cargo.lock` and ignore `target/`.
- **Build cost:** every checkout builds into its own `target/`. A small script compiles in a second or two.

```toml
[package]
name = "<script-name>"
version = "0.1.0"
edition = "2024"
publish = false

[lints.rust]
unsafe_code = "forbid"

[lints.clippy]
pedantic = { level = "warn", priority = -1 }
unwrap_used = "warn"
expect_used = "warn"
indexing_slicing = "warn"
let_underscore_must_use = "warn"
```

## Check

```sh
cargo fmt --check
cargo clippy --all-targets -- -D warnings
cargo clippy --all-targets --target x86_64-pc-windows-msvc -- -D warnings
cargo clippy --all-targets --target aarch64-apple-darwin -- -D warnings
cargo clippy --all-targets --target x86_64-unknown-linux-gnu -- -D warnings
```

Fix formatting with `cargo fmt`. The checks need the `clippy` and `rustfmt` components, which rustup's minimal profile leaves out, and each cross-check target's standard library, but not its linker. Record these setup commands beside the checks:

```sh
rustup component add clippy rustfmt
rustup target add x86_64-pc-windows-msvc aarch64-apple-darwin x86_64-unknown-linux-gnu
```

A project that wants one toolchain for all its Rust work can instead pin the channel, components and targets in a root `rust-toolchain.toml`. Rustup reads it from the working directory upward, so users who run a shipped script from elsewhere are unaffected.

## Write

- **Standard-library gaps:** Rust's standard library has no JSON, regex, time formatting, unique temp directories or async runtime. When the script needs one, ask the user, then add the established crate, such as `serde_json` or `regex`, to `[dependencies]`. The first build then downloads it.
- **Programs:** start each by name with `Command::new`, which searches `PATH`; a missing program returns `io::ErrorKind::NotFound`. For a timeout, poll `try_wait` against a deadline and `kill` the child when it passes. While polling, read piped stdout and stderr on separate threads, or send them to `Stdio::null()` or a file: a child that fills its pipe blocks and looks hung.
- **OS-specific code:** put it under `#[cfg(windows)]` and `#[cfg(unix)]`. Each cross-target check compiles its own branch.
- **Concurrency:** use `std::thread::scope` and channels. Data races fail to compile, so concurrent code that builds is free of them.
- **Returning instead of panicking:** return errors with `?` rather than `unwrap` or `expect`, and use `.get()` rather than indexing; the lints above enforce both.

## Blind spots

- **An unchecked exit code.** The compiler makes you handle the `Result` from `Command::status`, but not the exit code inside it. Check `status.success()`.
- **A shell command string.** Pass each argument with `.arg`, so no `sh -c` or `cmd /C` parses the command.

## Ship

Building from source needs a Rust toolchain: about 620 MB with Clippy and rustfmt, plus about 130 MB per extra target. Ship binaries where you can. Run `cargo build --release --target <triple>` for each target. Building on each OS, for example in CI, avoids setting up cross-linkers. A binary that uses only the standard library is under 1 MB.
