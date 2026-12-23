# pyright: strict
"""Index candidate skill loads, or inspect selected loads locally. Run at repo root."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sqlite3
import sys
from collections import deque
from contextlib import closing
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from collections.abc import Iterable

sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "report-skill-usage/scripts")
)
import skill_usage as usage


class Classifier(usage.Classifier):
    def __call__(self, path: str) -> tuple[str, str]:
        if usage.slash(path).lower().startswith((".agents/skills/", ".claude/skills/")):
            path = "./" + path
        return super().__call__(path)


class Scope(NamedTuple):
    since: str
    until: str

    def includes(self, timestamp: str) -> bool:
        if not timestamp:
            return not (self.since or self.until)
        return timestamp[:10] >= self.since and (
            not self.until or timestamp[:10] <= self.until
        )


class Turn(NamedTuple):
    role: str
    text: str
    loaded: str = ""


def claude_turn(row: dict[str, object], *, anchor: str) -> Turn | None:
    role = usage.as_str(row.get("type"))
    if role not in ("assistant", "user") or (row.get("isMeta") and not anchor):
        return None
    message = usage.as_object(row.get("message"))
    parts = usage.texts(message.get("content"))
    if anchor:
        for index, part in enumerate(parts):
            if part.lstrip().startswith(usage.MARKER):
                loaded = "\n".join(parts[index:]).lstrip().partition("\n")[2]
                return Turn(role, "", loaded)
        return None
    return Turn(role, "\n".join(parts))


def codex_turn(row: dict[str, object], *, anchor: str) -> Turn | None:
    if row.get("type") != "response_item":
        return None
    payload = usage.as_object(row.get("payload"))
    if anchor and payload.get("type") in usage.CODEX_CALLS:
        return Turn("read", usage.as_str(payload.get("call_id")))
    role = usage.as_str(payload.get("role"))
    if payload.get("type") != "message" or role not in ("user", "assistant"):
        return None
    parts = usage.texts(payload.get("content"))
    if role != "user":
        return Turn(role, "\n".join(parts))
    request: list[str] = []
    blocks: list[str] = []
    for part in parts:
        block = usage.SKILL_BLOCK.match(part)
        if not block:
            request.append(part)
        elif block.group(1).strip() == anchor and part.rstrip().endswith("</skill>"):
            blocks.append(part[block.end() :].rstrip()[: -len("</skill>")])
    return Turn(role, "\n".join(request), blocks[0] if len(blocks) == 1 else "")


def read_result(row: dict[str, object], call: str) -> str | None:
    payload = usage.as_object(row.get("payload"))
    if (
        row.get("type") != "response_item"
        or payload.get("call_id") != call
        or payload.get("type")
        not in ("function_call_output", "custom_tool_call_output")
    ):
        return None
    output = usage.as_str(payload.get("output"))
    header, separator, body = output.partition("\nOutput:\n")
    return body if separator and "Exit code: 0" in header else output


def log_turns(event: usage.Event, scope: Scope) -> Iterable[tuple[bool, Turn]]:
    if not event.transcript:
        return
    parse = codex_turn if event.harness == "codex" else claude_turn
    path, anchor = event.transcript
    call = ""
    with path.open("rb") as lines:
        for number, line in enumerate(lines):
            row = usage.load_json(usage.decoded(line))
            if not scope.includes(usage.norm_time(row.get("timestamp"))):
                continue
            if call:
                result = read_result(row, call)
                if result is not None:
                    yield False, Turn("result", result)
                    call = ""
                    continue
            turn = parse(row, anchor=event.skill if number == anchor else "")
            if turn and turn.role == "read":
                call = turn.text
            if turn and (turn.text or number == anchor):
                yield number == anchor, turn


T3_WINDOW = """
SELECT i.turn_item_id, i.type, i.payload_json, i.updated_at
FROM orchestration_v2_projection_turn_items AS i
JOIN orchestration_v2_projection_turn_items AS anchor
  ON i.thread_id = anchor.thread_id
 AND i.provider_thread_id IS anchor.provider_thread_id
WHERE anchor.turn_item_id = ?
  AND (i.type IN ('user_message','assistant_message','agent_message')
       OR i.turn_item_id = anchor.turn_item_id)
ORDER BY item_time(i.payload_json, i.updated_at), i.rowid
"""


def item_time(raw: str, updated: str) -> str:
    # SQLite shipped with older Python need not have JSON functions.
    return usage.as_str(usage.load_json(str(raw)).get("startedAt")) or updated


def t3_turns(
    event: usage.Event, userdata: Path, scope: Scope
) -> Iterable[tuple[bool, Turn]]:
    store = userdata / usage.T3_STORE
    with closing(sqlite3.connect(store.as_uri() + "?mode=ro", uri=True)) as db:
        db.create_function("item_time", 2, item_time)
        for item, kind, raw, updated in db.execute(T3_WINDOW, (event.item_id,)):
            payload = usage.load_json(str(raw))
            time = usage.norm_time(payload.get("startedAt")) or usage.norm_time(updated)
            if not scope.includes(time):
                continue
            if not payload:
                yield False, Turn("gap", "")
                continue
            role = "assistant"
            if kind == "user_message" and payload.get("createdBy") != "agent":
                role = "user"
            text = usage.as_str(payload.get("text"))
            if str(item) == event.item_id or text:
                yield str(item) == event.item_id, Turn(role, text)


def resolve(ref: str) -> str:
    sha = usage.git_output(
        Path.cwd(), "rev-parse", "--verify", "--end-of-options", ref + "^{commit}"
    )
    if not sha:
        raise ValueError(f"Cannot resolve commit {ref!r}")
    return sha.strip()


def matches(skill: str, loaded: str, commits: list[str]) -> dict[str, str]:
    result: dict[str, str] = {}
    text = loaded.replace("\r\n", "\n").strip("\n")
    if not text:
        return result
    for sha in commits:
        for base in ("skills", ".agents/skills"):
            blob = usage.git_output(
                Path.cwd(), "cat-file", "blob", f"{sha}:{base}/{skill}/SKILL.md"
            )
            if blob is None:
                continue
            if text == blob.strip("\n"):
                result[sha] = "full"
            elif usage.FRONTMATTER.match(blob) and text == usage.FRONTMATTER.sub(
                "", blob, count=1
            ).strip("\n"):
                result[sha] = "body only"
            break
    return result


def window(
    turns: Iterable[tuple[bool, Turn]], after: int, skill: str, commits: list[str]
) -> dict[str, object]:
    before: deque[dict[str, object]] = deque(maxlen=3)
    following: list[dict[str, object]] = []
    incomplete = False
    found = False
    more = False
    request = ""
    loaded = ""
    for anchor, turn in turns:
        if anchor:
            found = True
            loaded = turn.loaded
            if turn.role == "user":
                request = turn.text
            continue
        if turn.role == "gap":
            incomplete = True
            continue
        if turn.role == "result":
            loaded = turn.text
            continue
        excerpt: dict[str, object] = {
            "role": turn.role,
            "text": turn.text[:1200],
            "clipped": len(turn.text) > 1200,
        }
        if not found:
            before.append(excerpt)
        elif len(following) < after:
            following.append(excerpt)
        else:
            more = True
            break
    if not found:
        raise ValueError("Load unavailable. Refresh the index.")
    return {
        "matches": matches(skill, loaded, commits),
        "request": request[:1200],
        "request_clipped": len(request) > 1200,
        "before": list(before),
        "after": following,
        "more": more,
        "incomplete": incomplete,
    }


def report(args: argparse.Namespace) -> dict[str, object]:
    catalog = {
        p.parent.name
        for base in ("skills", ".agents/skills")
        for p in Path(base).glob("*/SKILL.md")
    }
    if args.skill not in catalog:
        raise ValueError("Unknown skill. Run from the repository root.")
    catalog = {args.skill}
    commits = [resolve(ref) for ref in args.ref]
    options = usage.Options(
        args.claude_dir,
        args.codex_dir,
        args.skills_dir,
        args.t3_dir,
        "",
        "",
        with_prompt=False,
    )
    home = Path.home()
    roots = usage.discover(home, os.environ, options)
    scan = usage.Scan()
    classifier = Classifier(home, roots.skills)
    usage.scan_claude(scan, roots.claude, classifier, want_prompt=False)
    usage.scan_codex(scan, roots.codex, classifier, want_prompt=False)
    if roots.t3:
        usage.scan_t3(scan, roots.t3.resolve(), classifier)
    scope = Scope(args.since or "", args.until or "")
    events = [
        e
        for e in usage.combine(scan, catalog)
        if e.skill in catalog and scope.includes(e.time)
    ]
    counts = dict.fromkeys(sorted(catalog), 0)
    counts.update(usage.count_roots(events, lambda e: e.skill))
    rows: list[dict[str, object]] = []
    for event in sorted(events, key=lambda e: (e.time, e.key)):
        key = hashlib.sha256(
            json.dumps([event.key, event.session, event.time]).encode()
        ).hexdigest()[:24]
        if args.load and key not in args.load:
            continue
        row = dict(event._asdict())
        row["key"] = key
        del row["transcript"], row["item_id"], row["prompt"]
        if args.load:
            turns = (
                t3_turns(event, roots.t3.resolve(), scope)
                if roots.t3 and event.via == "t3"
                else log_turns(event, scope)
            )
            row.update(window(turns, args.after, event.skill, commits))
        rows.append(row)
    if args.load and len(rows) != len(set(args.load)):
        raise ValueError("Unknown or out-of-scope load")
    return {
        "sessions": counts,
        "loads": rows,
        "sources": scan.sources,
        "warnings": scan.warnings,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("claude", "codex", "skills"):
        parser.add_argument(f"--{name}-dir", action="append", type=Path)
    parser.add_argument("--t3-dir", type=Path)
    parser.add_argument("--skill", required=True)
    for option in ("--since", "--until"):
        parser.add_argument(option, type=lambda s: date.fromisoformat(s).isoformat())
    parser.add_argument("--ref", action="append", default=[])
    parser.add_argument("--load", action="append")
    parser.add_argument("--after", type=int, choices=range(1, 21), default=6)
    args = parser.parse_args()
    if args.ref and not args.load:
        parser.error("--ref needs --load")
    if args.since and args.until and args.since > args.until:
        parser.error("--since is later than --until")
    try:
        print(json.dumps(report(args)))
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
