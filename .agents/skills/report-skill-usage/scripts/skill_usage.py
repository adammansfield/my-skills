#!/usr/bin/env python3
# pyright: strict
"""Report how often installed agent skills are used, from local session logs.

Python 3.8+, standard library only. Reads Claude Code transcripts, Codex rollouts and,
when T3 Code is installed, its thread store. Each run merges the skill loads it finds
into a checkout-local usage ledger, so history outlives transcript cleanup. Prints the
report as JSON on stdout.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Iterable, Mapping, NamedTuple, cast

REPO = Path(__file__).resolve().parents[4]
LEDGER_NAME = "skill-usage.json"
MARKER = "Base directory for this skill:"
MARKER_BYTES = MARKER.encode()
RETENTION = timedelta(days=30)
PROMPT_CHARS = 110
GIT_TIMEOUT = 30
TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"

TIME = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d")
DATE = re.compile(r"\d{4}-\d\d-\d\d")
UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
FRONTMATTER = re.compile(r"\A---[ \t]*\n(.*?)\n---", re.DOTALL)
EXPLICIT_ONLY = re.compile(r"(?m)^disable-model-invocation:\s*true\s*$")
SKILL_BLOCK = re.compile(
    r"\s*<skill>\s*<name>([^<]+)</name>\s*<path>([^<]*SKILL\.md)</path>"
)
SKILL_PATH = re.compile(r"[^\s'\"`,()\[\]]*/[^\s'\"`,()\[\]/*]+/SKILL\.md")
SEGMENT = re.compile(r"[;\n|&]|exec_command\(")
READ_VERB = re.compile(r"(?i)\b(?:get-content|gc|cat|sed|head|tail|less|more|bat|nl)\b")
NOT_A_READ = re.compile(
    r"(?i)\bsed\s+-i|\bperl\b|\b(?:set-content|add-content|out-file"
    r"|rg|grep|select-string|find|get-childitem|ls|dir|git)\b"
)
TYPED = re.compile(r"^\s*/([A-Za-z0-9_.:-]+)")
COMMAND = re.compile(
    r"<command-name>([^<]*)</command-name>(?:.*?<command-args>(.*?)</command-args>)?",
    re.DOTALL,
)
MENTION = re.compile(r"(?<![\w$])\$([A-Za-z0-9_-]+)")
CODEX_CALLS = ("function_call", "custom_tool_call", "local_shell_call")
CODEX_FOLDERS = ("sessions", "archived_sessions")
GROUPS = ("installed", "uninstalled", "project", "plugin")

T3_STORE = "statev2.sqlite"
T3_ITEMS = "orchestration_v2_projection_turn_items"
T3_PROVIDER_THREADS = "orchestration_v2_projection_provider_threads"
T3_SUBAGENTS = "orchestration_v2_projection_subagents"
T3_THREADS = "orchestration_v2_projection_threads"
T3_PROJECTS = "projection_projects"
T3_TABLES = {
    T3_ITEMS: (
        "turn_item_id",
        "thread_id",
        "provider_thread_id",
        "type",
        "status",
        "updated_at",
        "payload_json",
    ),
    T3_PROVIDER_THREADS: (
        "provider_thread_id",
        "thread_id",
        "driver",
        "provider_instance_id",
        "payload_json",
    ),
    T3_SUBAGENTS: ("thread_id", "child_thread_id"),
}
T3_FOLDERS = {
    T3_THREADS: ("thread_id", "project_id"),
    T3_PROJECTS: ("project_id", "workspace_root"),
}
T3_ITEM_QUERY = """
SELECT turn_item_id, thread_id, provider_thread_id, type, status, updated_at,
  payload_json
FROM orchestration_v2_projection_turn_items
WHERE (type = 'dynamic_tool' AND payload_json LIKE '%"toolName":"Skill"%')
  OR (type = 'command_execution' AND payload_json LIKE '%SKILL.md%')
  OR type = 'user_message'
"""
T3_OWNER_QUERY = """
SELECT provider_thread_id, thread_id, driver, provider_instance_id, payload_json
FROM orchestration_v2_projection_provider_threads ORDER BY rowid
"""
T3_SUBAGENT_QUERY = """
SELECT thread_id, child_thread_id FROM orchestration_v2_projection_subagents
"""
T3_FOLDER_QUERY = """
SELECT t.thread_id, p.workspace_root FROM orchestration_v2_projection_threads t
JOIN projection_projects p ON p.project_id = t.project_id
"""


class Event(NamedTuple):
    """One skill load. The ledger keeps the fields up to `time`."""

    key: str
    harness: str  # claude or codex
    via: str  # log (the agent's own transcript) or t3
    profile: str
    session: str
    root: str  # the top-level session a subagent session folds into
    skill: str
    origin: str  # user, project, plugin or unknown
    invoker: str  # explicit (the user named it) or model
    context: str  # main or subagent
    evidence: str  # confirmed (a load) or inferred (a Codex SKILL.md read)
    time: str
    folder: str = ""
    prompt: str = ""


LEDGER_FIELDS = Event._fields[:12]


class Skill(NamedTuple):
    name: str
    path: Path
    explicit_only: bool


class Roots(NamedTuple):
    claude: list[Path]
    codex: list[Path]
    skills: list[Path]
    t3: Path | None


class Options(NamedTuple):
    claude_dirs: list[Path] | None
    codex_dirs: list[Path] | None
    skills_dirs: list[Path] | None
    t3_dir: Path | None
    ledger: Path | None
    no_ledger: bool
    since: str
    skill: str
    with_prompt: bool


class Ledger(NamedTuple):
    events: list[Event]
    last_run: str
    readable: bool


class Scan:
    """What one run found across every source."""

    def __init__(self) -> None:
        self.events: list[Event] = []
        self.typed: list[Event] = []  # T3 commands, kept if they name a known skill
        self.sessions: set[str] = set()  # sessions whose own transcript exists
        self.parents: dict[str, str] = {}
        self.sources: list[dict[str, object]] = []
        self.warnings: list[str] = []
        self.unrecognised: set[str] = set()


# JSON helpers: narrow parsed values to typed ones.


def as_object(value: object) -> dict[str, object]:
    return cast("dict[str, object]", value) if isinstance(value, dict) else {}


def as_list(value: object) -> list[object]:
    return cast("list[object]", value) if isinstance(value, list) else []


def as_str(value: object) -> str:
    return value if isinstance(value, str) else ""


def load_json(text: str) -> dict[str, object]:
    try:
        return as_object(json.loads(text))
    except ValueError:
        return {}


def decoded(line: bytes) -> str:
    """Decode a log line; logs are filtered as bytes first, which is much faster."""
    return line.decode("utf-8", errors="replace")


def texts(content: object) -> list[str]:
    """Return the text of a message's content: a string or a list of blocks."""
    if isinstance(content, str):
        return [content]
    blocks = (as_str(as_object(block).get("text")) for block in as_list(content))
    return [text for text in blocks if text]


def norm_time(value: object) -> str:
    """Return a UTC timestamp as YYYY-MM-DDTHH:MM:SSZ, or "" for anything else."""
    match = TIME.match(as_str(value))
    return match.group(0) + "Z" if match else ""


def iso(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime(TIME_FORMAT)


def snippet(text: str) -> str:
    return " ".join(text.split())[:PROMPT_CHARS]


# Finding logs and installed skills.


def resolved(path: Path) -> Path:
    try:
        return path.resolve()
    except (OSError, RuntimeError):
        return path


def unique(paths: Iterable[Path]) -> list[Path]:
    """Keep existing folders, dropping any that resolve to one already kept."""
    seen: set[str] = set()
    found: list[Path] = []
    for path in paths:
        key = os.path.normcase(str(resolved(path)))
        if key not in seen and path.is_dir():
            seen.add(key)
            found.append(path)
    return found


def profiles(
    home: Path, configured: str | None, default: str, marker: str
) -> list[Path]:
    """The configured or default profile, then siblings in `home` holding `marker`."""
    first = Path(configured) if configured else home / default
    siblings = sorted(p for p in home.glob(default + "*") if (p / marker).is_dir())
    return unique([first, *siblings])


def discover(home: Path, environ: Mapping[str, str], options: Options) -> Roots:
    """Find log and skill folders; a folder list in `options` replaces discovery."""
    claude = options.claude_dirs or profiles(
        home, environ.get("CLAUDE_CONFIG_DIR"), ".claude", "projects"
    )
    codex = options.codex_dirs or profiles(
        home, environ.get("CODEX_HOME"), ".codex", "sessions"
    )
    skills = options.skills_dirs or [
        home / ".agents" / "skills",
        *(path / "skills" for path in claude + codex),
    ]
    t3 = options.t3_dir or home / ".t3" / "userdata"
    t3_found = t3 if (t3 / T3_STORE).is_file() else None
    return Roots(unique(claude), unique(codex), unique(skills), t3_found)


def explicit_only(skill_md: Path) -> bool:
    """Whether a skill sets `disable-model-invocation: true`, so it costs no context."""
    try:
        text = skill_md.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    match = FRONTMATTER.match(text.replace("\r\n", "\n"))
    return bool(match and EXPLICIT_ONLY.search(match.group(1)))


def find_installed(skill_dirs: Iterable[Path]) -> dict[str, Skill]:
    found: dict[str, Skill] = {}
    for folder in skill_dirs:
        for path in sorted(folder.iterdir()):
            skill_md = path / "SKILL.md"
            new = not path.name.startswith(".") and path.name not in found
            if new and skill_md.is_file():
                found[path.name] = Skill(path.name, path, explicit_only(skill_md))
    return found


def slash(path: str) -> str:
    return re.sub(r"/+", "/", path.replace("\\", "/")).rstrip("/")


class Classifier:
    """Tell where a skill folder or SKILL.md path comes from."""

    def __init__(self, home: Path, skill_dirs: Iterable[Path]) -> None:
        self.home = slash(str(home))
        prefixes = {
            slash(str(path)).lower()
            for folder in skill_dirs
            for path in (folder, resolved(folder))
        }
        self.prefixes = sorted(prefixes, key=len, reverse=True)

    def __call__(self, path: str) -> tuple[str, str]:
        """Return (origin, skill name).

        The origin is user, plugin, builtin, project, source (a skill's source folder
        in a repository, as when authoring it) or unknown.
        """
        text = slash(path.strip())
        if text.lower().endswith("/skill.md"):
            text = text[: -len("/skill.md")]
        if text.startswith("~/"):
            text = self.home + text[1:]
        name, low = text.rsplit("/", 1)[-1], text.lower()
        for prefix in self.prefixes:
            if low.startswith(prefix + "/"):
                return self.installed_origin(low[len(prefix) + 1 :]), name
        if re.search(r"/\.(?:claude|agents)/skills/[^/]+$", low):
            return "project", name
        if re.search(r"/skills/[^/]+$", low):
            return "source", name
        return "unknown", name

    @staticmethod
    def installed_origin(rest: str) -> str:
        if rest.startswith("synced/"):
            return "plugin"
        if rest.startswith("."):
            return "builtin"
        return "unknown" if "/" in rest else "user"


def folder_label(cwd: str) -> str:
    """The project folder name, or the repository name for app-managed worktrees."""
    parts = [part for part in slash(cwd).split("/") if part]
    lowered = [part.lower() for part in parts]
    if "worktrees" in lowered and lowered.index("worktrees") + 1 < len(parts):
        return parts[lowered.index("worktrees") + 1]
    return parts[-1] if parts else ""


def source_entry(
    harness: str, via: str, path: Path, times: list[str]
) -> dict[str, object]:
    """A scanned source, with the time span its files or rows cover."""
    return {
        "harness": harness,
        "via": via,
        "path": str(path),
        "from": min(times) if times else None,
        "to": max(times) if times else None,
    }


def mtimes(files: list[Path]) -> list[str]:
    stamps = (path.stat().st_mtime for path in files)
    return [iso(datetime.fromtimestamp(stamp, tz=timezone.utc)) for stamp in stamps]


# Claude Code transcripts.


class ClaudeFile:
    """A transcript: `<session>.jsonl`, or `<session>/subagents/agent-<id>.jsonl`."""

    def __init__(
        self, scan: Scan, path: Path, profile: str, classify: Classifier
    ) -> None:
        self.scan = scan
        self.path = path
        self.profile = profile
        self.classify = classify
        self.subagent = path.parent.name == "subagents"
        self.session = path.parent.parent.name if self.subagent else path.stem
        self.prompt = ""

    def read(self, *, want_prompt: bool) -> None:
        self.scan.sessions.add(self.session)
        with self.path.open("rb") as lines:
            for number, line in enumerate(lines):
                if MARKER_BYTES in line and b'"isMeta"' in line:
                    self.marker(load_json(decoded(line)), number)
                elif want_prompt and b'"user"' in line and b'"isMeta"' not in line:
                    self.note_prompt(load_json(decoded(line)))

    def note_prompt(self, entry: dict[str, object]) -> None:
        if entry.get("type") != "user" or entry.get("isMeta"):
            return
        if "toolUseResult" in entry:
            return
        for text in texts(as_object(entry.get("message")).get("content")):
            opening = text.lstrip()
            command = COMMAND.search(text)
            if command:
                self.prompt = snippet(f"{command.group(1)} {command.group(2) or ''}")
            elif opening and not opening.startswith(("<system-reminder>", "<local-")):
                self.prompt = snippet(text)

    def marker(self, entry: dict[str, object], number: int) -> None:
        """Record the skill load that a base-directory marker entry announces."""
        if entry.get("type") != "user" or not entry.get("isMeta"):
            return
        content = as_object(entry.get("message")).get("content")
        found = [t.lstrip() for t in texts(content) if t.lstrip().startswith(MARKER)]
        if not found:
            return
        base = found[0][len(MARKER) :].split("\n", 1)[0].strip()
        origin, name = self.classify(base)
        if origin == "unknown":
            self.scan.unrecognised.add(base)
        if origin in ("builtin", "source") or not name:
            return
        tool_use = as_str(entry.get("sourceToolUseID"))
        time = norm_time(entry.get("timestamp"))
        # A resumed or forked session copies earlier entries; a typed command keyed
        # by its time and skill counts once across the copies.
        typed_id = f"typed:{time}:{name}" if time else f"{self.path}:{number}"
        session = as_str(entry.get("sessionId")) or self.session
        subagent = self.subagent or entry.get("isSidechain") is True
        self.scan.events.append(
            Event(
                key="claude:" + (tool_use or typed_id),
                harness="claude",
                via="log",
                profile=self.profile,
                session=session,
                root=session,
                skill=name,
                origin=origin,
                invoker="model" if tool_use else "explicit",
                context="subagent" if subagent else "main",
                evidence="confirmed",
                time=time,
                folder=folder_label(as_str(entry.get("cwd"))),
                prompt=self.prompt,
            )
        )


def scan_claude(
    scan: Scan, profile_dirs: list[Path], classify: Classifier, *, want_prompt: bool
) -> None:
    for root in unique(path / "projects" for path in profile_dirs):
        files = sorted(root.rglob("*.jsonl"))
        scan.sources.append(source_entry("claude", "log", root, mtimes(files)))
        for path in files:
            reader = ClaudeFile(scan, path, root.parent.name, classify)
            reader.read(want_prompt=want_prompt)


# Codex rollouts.


def joined(value: object) -> str:
    if isinstance(value, str):
        return value
    return " ".join(as_str(part) for part in as_list(value))


def command_text(payload: dict[str, object]) -> str:
    """The command a Codex tool call ran, from its arguments, input or action."""
    for key in ("arguments", "input"):
        value = payload.get(key)
        if isinstance(value, str):
            decoded_value = load_json(value)
            command = decoded_value.get("command") or decoded_value.get("cmd")
            return joined(command) or value
    return joined(as_object(payload.get("action")).get("command"))


def skill_reads(command: str) -> list[str]:
    """The SKILL.md paths a command reads, judging each command segment on its own.

    A segment counts when it names a SKILL.md and runs a read command but no search or
    edit command, so globbing, searching and patching skills are not taken for use.
    """
    text = command.replace("\\\\", "\\").replace("\\", "/")
    if "apply_patch" in text:
        return []
    found: list[str] = []
    for segment in SEGMENT.split(text):
        rest = SKILL_PATH.sub(" ", segment)
        if READ_VERB.search(rest) and not NOT_A_READ.search(rest):
            found += SKILL_PATH.findall(segment)
    return list(dict.fromkeys(found))


class CodexFile:
    """A Codex rollout, whose first entry is its session_meta."""

    def __init__(
        self, scan: Scan, path: Path, profile: str, classify: Classifier
    ) -> None:
        self.scan = scan
        self.path = path
        self.profile = profile
        self.classify = classify
        match = UUID.search(path.name)
        self.session = match.group(0) if match else path.stem
        self.subagent = False
        self.cwd = ""
        self.prompt = ""
        self.explicit: set[str] = set()

    def read(self, *, want_prompt: bool) -> None:
        wanted = (
            b"SKILL.md",
            b"<skill>",
            *((b'"role":"user"',) if want_prompt else ()),
        )
        with self.path.open("rb") as lines:
            for number, line in enumerate(lines):
                if b'"session_meta"' in line:
                    self.meta(load_json(decoded(line)))
                elif any(token in line for token in wanted):
                    self.item(load_json(decoded(line)), number)
        self.scan.sessions.add(self.session)

    def meta(self, entry: dict[str, object]) -> None:
        payload = as_object(entry.get("payload"))
        self.session = as_str(payload.get("id")) or self.session
        self.cwd = as_str(payload.get("cwd"))
        source = as_object(as_object(payload.get("source")).get("subagent"))
        spawn = as_object(source.get("thread_spawn"))
        parent = as_str(payload.get("parent_thread_id"))
        parent = parent or as_str(spawn.get("parent_thread_id"))
        self.subagent = bool(parent) or payload.get("thread_source") == "subagent"
        if parent and parent != self.session:
            self.scan.parents[self.session] = parent

    def item(self, entry: dict[str, object], number: int) -> None:
        payload = as_object(entry.get("payload"))
        if entry.get("type") != "response_item":
            return
        time = norm_time(entry.get("timestamp"))
        if payload.get("type") == "message" and payload.get("role") == "user":
            for text in texts(payload.get("content")):
                self.message(text, number, time)
        elif payload.get("type") in CODEX_CALLS:
            call = as_str(payload.get("call_id")) or f"{self.session}:{number}"
            for path in skill_reads(command_text(payload)):
                origin, name = self.classify(path)
                if (
                    origin in ("user", "project", "plugin")
                    and name not in self.explicit
                ):
                    self.add(f"codex:{call}:{name}", name, origin, time, inferred=True)

    def message(self, text: str, number: int, time: str) -> None:
        """Record a skill that Codex injected because the user named it.

        Codex puts the skill in a text item of its own that opens with a <skill> block.
        """
        block = SKILL_BLOCK.match(text)
        if block:
            name = block.group(1).strip()
            self.explicit.add(name)
            origin = self.classify(block.group(2))[0]
            key = f"codex:{self.session}:{number}:{name}"
            self.add(key, name, origin, time, inferred=False)
        elif text.strip() and not text.lstrip().startswith("<"):
            self.prompt = snippet(text)

    def add(
        self, key: str, name: str, origin: str, time: str, *, inferred: bool
    ) -> None:
        self.scan.events.append(
            Event(
                key=key,
                harness="codex",
                via="log",
                profile=self.profile,
                session=self.session,
                root=self.session,
                skill=name,
                origin="unknown" if origin in ("builtin", "source") else origin,
                invoker="model" if inferred else "explicit",
                context="subagent" if self.subagent else "main",
                evidence="inferred" if inferred else "confirmed",
                time=time,
                folder=folder_label(self.cwd),
                prompt=self.prompt,
            )
        )


def scan_codex(
    scan: Scan, profile_dirs: list[Path], classify: Classifier, *, want_prompt: bool
) -> None:
    folders = (path / sub for path in profile_dirs for sub in CODEX_FOLDERS)
    for root in unique(folders):
        files = sorted(root.rglob("rollout-*.jsonl"))
        scan.sources.append(source_entry("codex", "log", root, mtimes(files)))
        for path in files:
            reader = CodexFile(scan, path, root.parent.name, classify)
            reader.read(want_prompt=want_prompt)


# T3 Code's thread store.


class Owner(NamedTuple):
    """The agent session behind a T3 provider thread."""

    session: str
    harness: str
    profile: str
    thread: str


def harness_of(driver: str) -> str:
    lowered = driver.lower()
    return "claude" if "claude" in lowered else "codex" if "codex" in lowered else ""


def t3_missing(
    db: sqlite3.Connection, tables: Mapping[str, tuple[str, ...]]
) -> list[str]:
    """The tables and columns in `tables` that the store lacks."""
    missing: list[str] = []
    for table, columns in tables.items():
        query = "SELECT name FROM pragma_table_info(?)"
        found = {str(row[0]) for row in db.execute(query, (table,))}
        if not found:
            missing.append(table)
        missing += [
            f"{table}.{column}" for column in columns if found and column not in found
        ]
    return missing


class T3Reader:
    """Skill loads in T3 Code's store: Skill calls, SKILL.md reads, typed commands."""

    def __init__(
        self, scan: Scan, db: sqlite3.Connection, classify: Classifier
    ) -> None:
        self.scan = scan
        self.db = db
        self.classify = classify
        self.owners: dict[str, Owner] = {}
        self.thread_sessions: dict[str, list[str]] = {}
        self.workspaces: dict[str, str] = {}
        self.local: dict[tuple[str, str], bool] = {}
        self.times: list[str] = []

    def read(self, store: Path) -> None:
        self.read_owners()
        self.read_subagents()
        if not t3_missing(self.db, T3_FOLDERS):
            self.read_workspaces()
        for row in self.db.execute(T3_ITEM_QUERY):
            self.item(["" if value is None else str(value) for value in row])
        self.scan.sources.append(source_entry("claude+codex", "t3", store, self.times))

    def read_owners(self) -> None:
        for provider_thread, thread, driver, instance, payload in self.db.execute(
            T3_OWNER_QUERY
        ):
            native = as_object(load_json(str(payload or "")).get("nativeThreadRef"))
            session = as_str(native.get("nativeId"))
            harness = harness_of(str(driver or ""))
            if session and harness:
                owner = Owner(session, harness, str(instance or ""), str(thread))
                self.owners[str(provider_thread)] = owner
                self.thread_sessions.setdefault(str(thread), []).append(session)

    def read_subagents(self) -> None:
        for thread, child in self.db.execute(T3_SUBAGENT_QUERY):
            parents = self.thread_sessions.get(str(thread), [])
            for session in self.thread_sessions.get(str(child), []):
                if parents and session != parents[0]:
                    self.scan.parents.setdefault(session, parents[0])

    def read_workspaces(self) -> None:
        for thread, root in self.db.execute(T3_FOLDER_QUERY):
            self.workspaces[str(thread)] = str(root or "")

    def origin(self, owner: Owner, command: str) -> str:
        """Guess a skill's origin, since T3 records no skill path.

        A `plugin:name` command is a plugin; a skill found in the thread's project is
        project-local.
        """
        if ":" in command:
            return "plugin"
        workspace = self.workspaces.get(owner.thread)
        if not workspace:
            return "unknown"
        key = (workspace, command)
        if key not in self.local:
            folders = (Path(workspace) / d / "skills" for d in (".claude", ".agents"))
            self.local[key] = any((f / command / "SKILL.md").is_file() for f in folders)
        return "project" if self.local[key] else "unknown"

    def item(self, row: list[str]) -> None:
        item_id, thread, provider_thread, kind, status, updated, payload_json = row
        owner = self.owners.get(provider_thread)
        if owner is None and self.thread_sessions.get(thread):
            owner = next(o for o in self.owners.values() if o.thread == thread)
        if owner is None:
            return
        payload = load_json(payload_json)
        time = norm_time(payload.get("startedAt")) or norm_time(updated)
        if kind == "dynamic_tool":
            self.times.append(time)
            self.skill_call(owner, item_id, payload, time)
        elif kind == "command_execution":
            self.times.append(time)
            succeeded = status == "completed" and payload.get("exitCode") in (None, 0)
            if owner.harness == "codex" and succeeded:
                self.skill_read(owner, item_id, payload, time)
        elif payload.get("createdBy") != "agent":
            self.typed(owner, item_id, as_str(payload.get("text")), time)

    def skill_call(
        self, owner: Owner, item_id: str, payload: dict[str, object], time: str
    ) -> None:
        skill = as_str(as_object(payload.get("input")).get("skill"))
        if not skill or as_object(payload.get("output")).get("success") is False:
            return
        native = as_str(as_object(payload.get("nativeItemRef")).get("nativeId"))
        key = f"{owner.harness}:{native}" if native else f"t3:{item_id}"
        name = skill.split(":")[-1]
        event = self.event(owner, key, name, self.origin(owner, skill), time)
        self.scan.events.append(event._replace(invoker="model"))

    def skill_read(
        self, owner: Owner, item_id: str, payload: dict[str, object], time: str
    ) -> None:
        for path in skill_reads(as_str(payload.get("input"))):
            origin, name = self.classify(path)
            if origin in ("user", "project", "plugin"):
                event = self.event(owner, f"t3:{item_id}:{name}", name, origin, time)
                self.scan.events.append(
                    event._replace(invoker="model", evidence="inferred")
                )

    def typed(self, owner: Owner, item_id: str, text: str, time: str) -> None:
        typed = TYPED.match(text)
        commands = [typed.group(1)] if typed else []
        if owner.harness == "codex":
            commands += MENTION.findall(text)
        for command in dict.fromkeys(commands):
            name = command.split(":")[-1]
            origin = self.origin(owner, command)
            key = f"t3:{item_id}:{name}"
            self.scan.typed.append(self.event(owner, key, name, origin, time))

    def event(self, owner: Owner, key: str, name: str, origin: str, time: str) -> Event:
        return Event(
            key=key,
            harness=owner.harness,
            via="t3",
            profile=owner.profile,
            session=owner.session,
            root=owner.session,
            skill=name,
            origin=origin,
            invoker="explicit",
            context="main",
            evidence="confirmed",
            time=time,
            folder=folder_label(self.workspaces.get(owner.thread, "")),
        )


def scan_t3(scan: Scan, userdata: Path, classify: Classifier) -> None:
    """Read T3's store read-only; on an unexpected schema, warn and skip it."""
    store = userdata / T3_STORE
    try:
        with closing(sqlite3.connect(store.as_uri() + "?mode=ro", uri=True)) as db:
            missing = t3_missing(db, T3_TABLES)
            if missing:
                found = ", ".join(missing)
                scan.warnings.append(f"unrecognised T3 schema in {store}: no {found}")
                return
            T3Reader(scan, db, classify).read(store)
    except sqlite3.Error as error:
        scan.warnings.append(f"could not read {store}: {error}")


# Merging, the ledger and the report.


def root_of(session: str, parents: Mapping[str, str]) -> str:
    seen = {session}
    while session in parents and parents[session] not in seen:
        session = parents[session]
        seen.add(session)
    return session


def fold(events: Iterable[Event], parents: Mapping[str, str]) -> list[Event]:
    """Fold each subagent session's loads into its top-level session."""
    folded: list[Event] = []
    for event in events:
        root = root_of(event.session, parents)
        context = "subagent" if root != event.session else event.context
        folded.append(event._replace(root=root, context=context))
    return folded


def combine(scan: Scan, ledger: list[Event], installed: Iterable[str]) -> list[Event]:
    """Merge this run's loads into the ledger's.

    A session's own transcript wins over T3: T3 loads are dropped when the transcript
    holds the same call or still exists for that session.
    """
    confirmed = (e.skill for e in scan.events + ledger if e.evidence == "confirmed")
    known = set(installed) | set(confirmed)
    typed = [event for event in scan.typed if event.skill in known]
    merged = {event.key: event for event in ledger}
    for event in fold(scan.events + typed, scan.parents):
        current = merged.get(event.key)
        if current is None or current.via == "t3" or event.via == "log":
            merged[event.key] = event
    logged = {event.session for event in merged.values() if event.via == "log"}
    log_sessions = scan.sessions | logged
    return [
        event
        for event in merged.values()
        if event.via == "log" or event.session not in log_sessions
    ]


def git_output(repo: Path, *args: str) -> str | None:
    git = shutil.which("git")
    if git is None:
        return None
    try:
        result = subprocess.run(
            [git, "-C", str(repo), *args],
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=GIT_TIMEOUT,
        )
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError):
        return None
    return result.stdout


def default_ledger(repo: Path) -> Path | None:
    """The ledger in the checkout's Git directory; Git neither tracks nor shares it."""
    output = git_output(repo, "rev-parse", "--git-path", LEDGER_NAME)
    if output is None:
        return None
    path = Path(output.strip())
    return path if path.is_absolute() else repo / path


def load_ledger(path: Path) -> Ledger:
    """Read the ledger. A missing one is empty; an unreadable one is not overwritten."""
    if not path.exists():
        return Ledger([], "", readable=True)
    try:
        data = as_object(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return Ledger([], "", readable=False)
    rows = data.get("events")
    events: list[Event] = []
    for row in as_list(rows):
        values = [as_str(as_object(row).get(name)) for name in LEDGER_FIELDS]
        if all(values[:-1]):
            events.append(Event(*values))
    return Ledger(events, as_str(data.get("last_run")), readable=isinstance(rows, list))


def save_ledger(path: Path, events: Iterable[Event], now: str) -> None:
    ordered = sorted(events, key=lambda event: (event.time, event.key))
    rows = [dict(zip(LEDGER_FIELDS, event)) for event in ordered]
    content = json.dumps({"version": 1, "last_run": now, "events": rows}, indent=1)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=str(path.parent), delete=False
    ) as stream:
        temporary = Path(stream.name)
        stream.write(content + "\n")
    try:
        temporary.replace(path)
    finally:
        if temporary.exists():
            temporary.unlink()


def update_ledger(
    scan: Scan, path: Path | None, installed: Iterable[str], now: datetime
) -> tuple[list[Event], Ledger]:
    """Merge this run into the ledger at `path`, if any, and warn about gaps."""
    ledger = load_ledger(path) if path else Ledger([], "", readable=False)
    events = combine(scan, ledger.events, installed)
    if path and not ledger.readable:
        scan.warnings.append(
            f"the ledger at {path} is unreadable; it was left unchanged"
        )
    elif path:
        save_ledger(path, events, iso(now))
    if ledger.last_run:
        last = datetime.strptime(ledger.last_run, "%Y-%m-%dT%H:%M:%S%z")
        if now - last > RETENTION:
            scan.warnings.append(
                "the previous run was over 30 days ago, so Claude Code loads made"
                " outside T3 during the gap may be missing"
            )
    return events, ledger


def added_dates(repo: Path, installed: Mapping[str, Skill]) -> dict[str, str]:
    """When each installed skill linked from `repo/skills` was first committed there."""
    skills_dir = os.path.normcase(str(resolved(repo / "skills")))
    dates: dict[str, str] = {}
    for name, skill in installed.items():
        target = resolved(skill.path)
        if os.path.normcase(str(target.parent)) != skills_dir:
            continue
        path = f"skills/{target.name}/SKILL.md"
        log = git_output(
            repo, "log", "--diff-filter=A", "--follow", "--format=%aI", "--", path
        )
        lines = (log or "").split()
        if lines:
            dates[name] = lines[-1]
    return dates


def origin_hints(events: Iterable[Event]) -> dict[str, str]:
    """Each skill's most common known origin, for loads that record none, as in T3."""
    counts: dict[str, dict[str, int]] = {}
    for event in events:
        if event.origin != "unknown":
            seen = counts.setdefault(event.skill, {})
            seen[event.origin] = seen.get(event.origin, 0) + 1
    return {name: max(seen, key=lambda o: seen[o]) for name, seen in counts.items()}


def group_of(
    event: Event, installed: Mapping[str, Skill], hints: Mapping[str, str]
) -> str:
    origin = event.origin
    if origin == "unknown":
        origin = hints.get(event.skill, "unknown")
    if origin in ("user", "unknown") and event.skill in installed:
        return "installed"
    return origin if origin in ("project", "plugin") else "uninstalled"


def count_roots(events: Iterable[Event], key: Callable[[Event], str]) -> dict[str, int]:
    roots: dict[str, set[str]] = {}
    for event in events:
        roots.setdefault(key(event), set()).add(event.root)
    return {value: len(sessions) for value, sessions in sorted(roots.items())}


def usage(name: str, events: list[Event]) -> dict[str, object]:
    """Counts for one skill. Sessions are distinct top-level sessions."""
    confirmed = [event for event in events if event.evidence == "confirmed"]
    inferred = [event for event in events if event.evidence == "inferred"]
    roots = {event.root for event in confirmed}
    return {
        "name": name,
        "sessions": len(roots),
        "loads": len(confirmed),
        "by_invoker": count_roots(confirmed, lambda e: e.invoker),
        "by_context": count_roots(confirmed, lambda e: e.context),
        "by_harness": count_roots(confirmed, lambda e: e.harness),
        "inferred_sessions": len({event.root for event in inferred} - roots),
        "last_used": max((event.time for event in confirmed), default="") or None,
        "last_inferred": max((event.time for event in inferred), default="") or None,
    }


def summarize(
    events: list[Event],
    history: list[Event],
    installed: Mapping[str, Skill],
    added: Mapping[str, str],
) -> dict[str, object]:
    """Group `events` by skill; `history` holds all loads, for origins and first use."""
    hints = origin_hints(history)
    grouped: dict[str, dict[str, list[Event]]] = {group: {} for group in GROUPS}
    for event in events:
        group = group_of(event, installed, hints)
        grouped[group].setdefault(event.skill, []).append(event)
    first: dict[str, str] = {}
    for event in history:
        if event.time and event.time < first.get(event.skill, "~"):
            first[event.skill] = event.time
    rows: list[dict[str, object]] = []
    for name, skill in installed.items():
        row = usage(name, grouped["installed"].get(name, []))
        row.update(
            explicit_only=skill.explicit_only,
            added=added.get(name),
            first_used=first.get(name),
        )
        rows.append(row)
    rows.sort(key=lambda row: (-cast("int", row["sessions"]), str(row["name"])))
    report: dict[str, object] = {"installed": rows}
    for group in GROUPS[1:]:
        report[group] = [
            usage(name, found) for name, found in sorted(grouped[group].items())
        ]
    return report


def uses(
    events: list[Event], name: str, *, with_prompt: bool
) -> list[dict[str, object]]:
    """Each load of one skill, oldest first."""
    shown = ("time", "harness", "via", "profile", "folder", "origin", "invoker")
    shown += ("context", "evidence")
    rows: list[dict[str, object]] = []
    ordered = sorted(
        (e for e in events if e.skill == name), key=lambda e: (e.time, e.key)
    )
    for event in ordered:
        row: dict[str, object] = {field: getattr(event, field) for field in shown}
        row["session"] = event.root
        if with_prompt:
            row["prompt"] = event.prompt
        rows.append(row)
    return rows


def build_report(
    options: Options, home: Path, environ: Mapping[str, str], repo: Path, now: datetime
) -> dict[str, object]:
    roots = discover(home, environ, options)
    installed = find_installed(roots.skills)
    classify = Classifier(home, roots.skills)
    scan = Scan()
    scan_claude(scan, roots.claude, classify, want_prompt=options.with_prompt)
    scan_codex(scan, roots.codex, classify, want_prompt=options.with_prompt)
    if roots.t3 is not None:
        scan_t3(scan, roots.t3, classify)
    path = None if options.no_ledger else options.ledger or default_ledger(repo)
    events, ledger = update_ledger(scan, path, installed, now)
    shown = [event for event in events if event.time >= options.since]
    ledger_info = None
    if path:
        ledger_info = {"path": str(path), "previous_run": ledger.last_run or None}
        ledger_info["events"] = len(events)
    report: dict[str, object] = {
        "generated": iso(now),
        "since": options.since or None,
        "sources": scan.sources,
        "ledger": ledger_info,
        "warnings": scan.warnings,
        "unrecognised_paths": sorted(scan.unrecognised),
    }
    if options.skill:
        found = uses(shown, options.skill, with_prompt=options.with_prompt)
        report.update(skill=options.skill, uses=found)
    else:
        report.update(summarize(shown, events, installed, added_dates(repo, installed)))
    return report


def parse_options(argv: list[str] | None) -> Options:
    parser = argparse.ArgumentParser(description=__doc__)
    folder_help = "; repeatable, replacing discovery"
    parser.add_argument(
        "--claude-dir",
        type=Path,
        action="append",
        help="Claude Code config folder" + folder_help,
    )
    parser.add_argument(
        "--codex-dir",
        type=Path,
        action="append",
        help="Codex home folder" + folder_help,
    )
    parser.add_argument(
        "--skills-dir",
        type=Path,
        action="append",
        help="installed skills folder" + folder_help,
    )
    parser.add_argument("--t3-dir", type=Path, help="T3 Code user data folder")
    parser.add_argument("--ledger", type=Path, help="usage ledger file")
    parser.add_argument(
        "--no-ledger", action="store_true", help="neither read nor update the ledger"
    )
    parser.add_argument("--since", default="", help="count loads from this YYYY-MM-DD")
    parser.add_argument("--skill", default="", help="list each load of this skill")
    parser.add_argument(
        "--with-prompt",
        action="store_true",
        help="with --skill, add the user message before each load",
    )
    args = parser.parse_args(argv)
    since = cast("str", args.since)
    if since and not DATE.fullmatch(since):
        parser.error("--since takes a date as YYYY-MM-DD")
    return Options(
        claude_dirs=cast("list[Path] | None", args.claude_dir),
        codex_dirs=cast("list[Path] | None", args.codex_dir),
        skills_dirs=cast("list[Path] | None", args.skills_dir),
        t3_dir=cast("Path | None", args.t3_dir),
        ledger=cast("Path | None", args.ledger),
        no_ledger=cast("bool", args.no_ledger),
        since=since,
        skill=cast("str", args.skill),
        with_prompt=cast("bool", args.with_prompt),
    )


def main(argv: list[str] | None = None) -> int:
    options = parse_options(argv)
    now = datetime.now(timezone.utc)
    report = build_report(options, Path.home(), os.environ, REPO, now)
    json.dump(report, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
