#!/usr/bin/env python3
# pyright: strict
"""Human-in-the-loop reproduction loop.

Copy this file, edit the steps in `run_steps`, and have the user run it in a terminal.

    macOS, Linux:  python3 hitl-loop.py
    Windows:       py hitl-loop.py

Two helpers:
    step("<instruction>")                    show an instruction, wait for Enter
    capture(captured, "KEY", "<question>")   show a question, store the answer under KEY

Prompts go to stderr. At the end, the captured answers are printed to stdout as one JSON
object for the agent to read. The script exits 1 if the user stops early or input ends,
after printing whatever was captured.

Captured answers are printed back where the agent reads them, so capture observations
only, and leave signing in to the user as a `step`.
"""

import io
import json
import sys


class InputEndedError(Exception):
    """Standard input closed before the user answered."""


def _ask(prompt: str) -> str:
    sys.stderr.write(prompt)
    sys.stderr.flush()
    line = sys.stdin.readline()
    if not line:
        raise InputEndedError
    return line.rstrip("\r\n")


def step(instruction: str) -> None:
    sys.stderr.write(f"\n>>> {instruction}\n")
    _ask("    [Enter when done] ")


def capture(captured: dict[str, str], key: str, question: str) -> None:
    sys.stderr.write(f"\n>>> {question}\n")
    captured[key] = _ask("    > ")


def run_steps(captured: dict[str, str]) -> None:
    # --- edit below ---------------------------------------------------------

    step("Open the app at http://localhost:3000 and sign in.")

    capture(
        captured, "ERRORED", "Click the 'Export' button. Did it throw an error? (y/n)"
    )

    capture(captured, "ERROR_MSG", "Paste the error message (or 'none'):")

    # --- edit above ---------------------------------------------------------


def _use_utf8() -> None:
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8")


def main() -> int:
    _use_utf8()
    captured: dict[str, str] = {}
    status = 0
    try:
        run_steps(captured)
    except InputEndedError:
        sys.stderr.write(
            "\nInput ended before every step was answered. Run this in a terminal.\n"
        )
        status = 1
    except KeyboardInterrupt:
        sys.stderr.write("\nStopped before every step was answered.\n")
        status = 1
    sys.stderr.write("\n--- Captured ---\n")
    sys.stdout.write(json.dumps(captured, ensure_ascii=False, indent=2) + "\n")
    return status


if __name__ == "__main__":
    sys.exit(main())
