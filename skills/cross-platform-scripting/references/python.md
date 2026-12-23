# Python

Python checked by Pyright in strict mode and Ruff with every rule selected.

## Run

Use `python3 script.py` on macOS and Linux. On Windows, use `py script.py`, or `python script.py` where the `py` launcher is absent.

Support a **floor**: the oldest Python version the script must run on. Use the floor the user names, else the project's `requires-python`, else the `python3` that macOS's Command Line Tools install, the oldest interpreter users are likely to have without installing one. Look that version up when choosing; it was 3.9 in December 2026. A `.python-version` file picks an interpreter, not the floor. Record the floor's reason where the floor is stated, so nobody raises it past what users have. The checks below target the floor, so newer APIs and syntax become errors.

## Check

Put this comment at the top of the script, after any shebang, so strict mode travels with the file:

```python
# pyright: strict
```

Run the following, with `3.9` standing in for the floor. Use the project's pinned Pyright and Ruff and its check command if it has them. Otherwise pin each version in the commands, as `uvx ruff@<version>` and `uvx pyright@<version>`, and record the commands where the project runs or documents its checks. Format first, since the formatter fixes most line-length findings:

```sh
ruff format --target-version py39 script.py
ruff check --target-version py39 --select ALL --ignore D,T201,COM812,INP001,CPY001,PLR2004,EM101,EM102,TRY003,S603 script.py
pyright --pythonversion 3.9 --pythonplatform Linux script.py
pyright --pythonversion 3.9 --pythonplatform Windows script.py
pyright --pythonversion 3.9 --pythonplatform Darwin script.py
```

The ignored rules cover docstrings, `print`, magic numbers, exception-message style, package layout, and S603, which flags every subprocess call. In a hook or CI, run `ruff format --check` instead, so a check never rewrites files.

Ruff checks the executable bit (EXE001, EXE002) only on Linux and macOS, so a script with a shebang passes on Windows and fails there. Record the bit in Git with `git update-index --chmod=+x script.py`, which works on Windows too.

## Write

- Use `shutil.which` to resolve programs, `pathlib.Path` for paths, and `tempfile.TemporaryDirectory()` for scratch space.
- Run programs with `subprocess.run([path, *args], check=True, capture_output=True, text=True, encoding="utf-8", timeout=...)`, and handle `CalledProcessError` and `TimeoutExpired`. On timeout, `subprocess.run` kills the program. Pass `check=False` only when the code branches on `returncode`.
- Pass `encoding="utf-8"` to every `open` and `Path.read_text`. Before Python 3.15, Windows defaults to the locale encoding.
- Guard OS-specific calls with `sys.platform` comparisons, such as `if sys.platform == "win32":`. Pyright evaluates these for each `--pythonplatform`, so a guarded call checks clean on the other platforms.
- Run subprocesses and I/O concurrently with `concurrent.futures.ThreadPoolExecutor`: threads release the GIL while they wait. CPU-bound work needs `ProcessPoolExecutor`. For many concurrent waits, use `asyncio` with `asyncio.TaskGroup` (Python 3.11 and newer; below that, `asyncio.gather` with `return_exceptions=True`) and `asyncio.create_subprocess_exec`.
- Put the entry point under `if __name__ == "__main__":`. Multiprocessing on Windows and macOS re-imports the script.

## Packages

Declare an approved package in the script's inline metadata block (PEP 723) and run the script with `uv run script.py`; users then need uv. Add `--pythonpath "$(uv python find --script script.py)"` to each Pyright command, so Pyright sees the package's types.

## Blind spots

- `json.loads` returns `Any`. Narrow parsed JSON with `isinstance` checks into typed values; `cast` only silences the checker.
- Dictionary keys and list indexes are unchecked. Use `.get()` and handle `None`, and check lengths before indexing.

## Ship

Ship the `.py` file. Users need CPython at or above the floor; Windows includes none, and macOS has one only once the Command Line Tools are installed. Pyright and Ruff are needed only for development.
