# pyright: standard
"""Exercise the report-skill-usage internal skill's script on synthetic session logs."""

import importlib.machinery
import importlib.util
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

if sys.platform == "win32":
    import _winapi

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / ".agents/skills/report-skill-usage/scripts/skill_usage.py"
)
SPEC = importlib.util.spec_from_file_location("skill_usage", SCRIPT)
if SPEC is None or not isinstance(SPEC.loader, importlib.machinery.SourceFileLoader):
    raise ImportError("cannot load skill_usage.py")
usage = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(usage)

NOW = datetime(2026, 6, 15, tzinfo=timezone.utc)


def write_jsonl(path, entries):
    path.parent.mkdir(parents=True, exist_ok=True)
    # The agents write compact JSON, which the script's byte filters rely on.
    path.write_text(
        "".join(json.dumps(e, separators=(",", ":")) + "\n" for e in entries),
        encoding="utf-8",
    )


def marker(base, session, time, tool_use=None, *, sidechain=False):
    """The meta entry Claude Code writes when a skill loads."""
    entry = {
        "type": "user",
        "isMeta": True,
        "isSidechain": sidechain,
        "sessionId": session,
        "uuid": "u-" + time,
        "timestamp": time,
        "cwd": "/work/sample-project",
        "message": {
            "role": "user",
            "content": [{"type": "text", "text": f"{usage.MARKER} {base}\n\nbody"}],
        },
    }
    if tool_use:
        entry["sourceToolUseID"] = tool_use
    return entry


def user_text(text, time):
    return {
        "type": "user",
        "timestamp": time,
        "message": {"role": "user", "content": text},
    }


def link(path, target):
    """Link a folder, as a symlink or else a Windows junction; skip the test if neither
    works."""
    try:
        path.symlink_to(target, target_is_directory=True)
    except OSError as error:
        if sys.platform != "win32":
            raise unittest.SkipTest("cannot create folder links here") from error
        _winapi.CreateJunction(str(target), str(path))


class Report(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.home = self.root / "home"
        self.skills = self.home / ".agents" / "skills"
        self.add_skill("alpha")
        self.add_skill("beta", explicit_only=True)
        self.add_skill("gamma")
        self.add_skill("idle")
        self.projects = self.home / ".claude" / "projects" / "sample-project"

    def add_skill(self, name, *, explicit_only=False):
        folder = self.skills / name
        folder.mkdir(parents=True)
        extra = "disable-model-invocation: true\n" if explicit_only else ""
        (folder / "SKILL.md").write_text(
            f"---\nname: {name}\n{extra}---\n", encoding="utf-8"
        )

    def report(self, environ=None, **changes):
        options = usage.Options(
            None, None, None, None, "", "", with_prompt=False
        )._replace(**changes)
        return usage.build_report(
            options, self.home, environ or {}, self.root / "no-repo", NOW
        )

    def installed(self, report):
        return {row["name"]: row for row in report["installed"]}

    def test_counts_claude_loads_by_invoker_and_folds_subagents_into_their_session(
        self,
    ):
        write_jsonl(
            self.projects / "s1.jsonl",
            [
                marker(
                    self.skills / "alpha",
                    "s1",
                    "2026-06-01T10:00:00Z",
                    tool_use="toolu_1",
                ),
                marker(self.skills / "beta", "s1", "2026-06-01T11:00:00Z"),
                # A request copy quotes the marker but is not a load.
                {
                    "type": "api-request-blob",
                    "message": "{} {}".format(usage.MARKER, self.skills / "gamma"),
                    "isMeta": True,
                },
            ],
        )
        write_jsonl(
            self.projects / "s1" / "subagents" / "agent-a1.jsonl",
            [
                marker(
                    self.skills / "alpha",
                    "s1",
                    "2026-06-01T12:00:00Z",
                    tool_use="toolu_2",
                    sidechain=True,
                ),
            ],
        )
        rows = self.installed(self.report())
        alpha, beta = rows["alpha"], rows["beta"]
        self.assertEqual((alpha["sessions"], alpha["loads"]), (1, 2))
        self.assertEqual(alpha["by_invoker"], {"model": 1})
        self.assertEqual(alpha["by_context"], {"main": 1, "subagent": 1})
        self.assertEqual(alpha["last_used"], "2026-06-01T12:00:00Z")
        self.assertEqual(
            (beta["by_invoker"], beta["explicit_only"]), ({"explicit": 1}, True)
        )
        self.assertEqual((rows["gamma"]["sessions"], rows["idle"]["sessions"]), (0, 0))
        self.assertIsNone(rows["idle"]["last_used"])

    def test_counts_a_typed_command_once_across_copies_of_a_resumed_session(self):
        load = marker(self.skills / "beta", "s1", "2026-06-01T11:00:00Z")
        write_jsonl(self.projects / "s1.jsonl", [load])
        write_jsonl(
            self.projects / "s2.jsonl", [dict(load, sessionId="s2", uuid="copied")]
        )
        self.assertEqual(self.installed(self.report())["beta"]["loads"], 1)

    def test_sorts_project_plugin_and_uninstalled_skills_into_their_own_groups(self):
        plugin = self.home / ".claude" / "skills" / "synced" / "u1" / "helper"
        plugin.mkdir(parents=True)
        write_jsonl(
            self.projects / "s1.jsonl",
            [
                marker(
                    self.root / "work" / ".claude" / "skills" / "local-tool",
                    "s1",
                    "2026-06-01T10:00:00Z",
                ),
                marker(plugin, "s1", "2026-06-01T10:01:00Z"),
                marker(self.skills / "retired", "s1", "2026-06-01T10:02:00Z"),
                marker(
                    self.root / "elsewhere" / "mystery", "s1", "2026-06-01T10:03:00Z"
                ),
            ],
        )
        report = self.report()
        names = {
            group: [row["name"] for row in report[group]]
            for group in ("project", "plugin", "uninstalled")
        }
        self.assertEqual(
            names,
            {
                "project": ["local-tool"],
                "plugin": ["helper"],
                "uninstalled": ["mystery", "retired"],
            },
        )
        self.assertEqual(len(report["unrecognised_paths"]), 1)

    def test_discovers_sibling_profiles_and_reads_a_linked_folder_once(self):
        write_jsonl(
            self.projects / "s1.jsonl",
            [marker(self.skills / "alpha", "s1", "2026-06-01T10:00:00Z")],
        )
        other = self.home / ".claude_alt" / "projects" / "p"
        write_jsonl(
            other / "s2.jsonl",
            [marker(self.skills / "beta", "s2", "2026-06-02T10:00:00Z")],
        )
        (self.home / ".codex" / "sessions").mkdir(parents=True)
        (self.home / ".codex_alt").mkdir()
        link(self.home / ".codex_alt" / "sessions", self.home / ".codex" / "sessions")
        report = self.report(environ={"CLAUDE_CONFIG_DIR": str(self.home / ".claude")})
        claude = [s for s in report["sources"] if s["harness"] == "claude"]
        codex = [s for s in report["sources"] if s["harness"] == "codex"]
        self.assertEqual((len(claude), len(codex)), (2, 1))
        rows = self.installed(report)
        self.assertEqual((rows["alpha"]["sessions"], rows["beta"]["sessions"]), (1, 1))

    def codex_rollout(self, name, session, entries, parent=None):
        meta = {"id": session, "cwd": "/work/sample-project"}
        if parent:
            meta.update(thread_source="subagent", parent_thread_id=parent)
        path = (
            self.home
            / ".codex"
            / "sessions"
            / "2026"
            / "06"
            / "01"
            / f"rollout-{name}-{session}.jsonl"
        )
        write_jsonl(path, [{"type": "session_meta", "payload": meta}, *entries])

    def codex_call(self, command, call_id, time="2026-06-01T10:05:00Z"):
        payload = {
            "type": "custom_tool_call",
            "name": "exec",
            "call_id": call_id,
            "input": 'tools.exec_command({cmd:"' + command + '"})',
        }
        return {"type": "response_item", "timestamp": time, "payload": payload}

    def codex_user(self, text, time="2026-06-01T10:00:00Z"):
        payload = {
            "type": "message",
            "role": "user",
            "content": [{"type": "input_text", "text": text}],
        }
        return {"type": "response_item", "timestamp": time, "payload": payload}

    def test_counts_codex_skill_blocks_as_confirmed_and_skill_reads_as_inferred(self):
        skills = self.skills.as_posix()
        main = "11111111-1111-1111-1111-111111111111"
        child = "22222222-2222-2222-2222-222222222222"
        self.codex_rollout(
            "a",
            main,
            [
                self.codex_user(
                    f"<skill>\n<name>alpha</name>\n<path>{skills}/alpha/SKILL.md</path>\n---"
                ),
                # Quoting the block format in a message is not a load.
                self.codex_user(
                    "The format is <skill><name>quoted</name><path>x/SKILL.md</path>."
                ),
                self.codex_call(
                    f"Get-Content -Raw '{skills}/gamma/SKILL.md'", "call_1"
                ),
                self.codex_call(
                    "Get-Content '/work/repo/skills/beta/SKILL.md'", "call_2"
                ),
                self.codex_call(f"rg --files -g '*/SKILL.md' {skills}", "call_3"),
                self.codex_call(
                    f"Get-Content '{skills}/beta/SKILL.md'; git status",
                    "call_4",
                ),
            ],
        )
        self.codex_rollout(
            "b",
            child,
            [self.codex_call(f"cat {skills}/gamma/SKILL.md", "call_5")],
            parent=main,
        )
        rows = self.installed(self.report())
        self.assertEqual(
            (rows["alpha"]["sessions"], rows["alpha"]["by_invoker"]),
            (1, {"explicit": 1}),
        )
        self.assertEqual(
            (rows["gamma"]["sessions"], rows["gamma"]["inferred_sessions"]), (0, 1)
        )
        self.assertEqual(rows["beta"]["inferred_sessions"], 1)
        self.assertNotIn(
            "quoted", [row["name"] for row in self.report()["uninstalled"]]
        )

    def test_skill_reads_judge_each_command_segment(self):
        self.assertEqual(
            usage.skill_reads("cat a/x/SKILL.md b/y/SKILL.md"),
            ["a/x/SKILL.md", "b/y/SKILL.md"],
        )
        self.assertEqual(
            usage.skill_reads("Get-Content a/x/SKILL.md; rg foo"), ["a/x/SKILL.md"]
        )
        self.assertEqual(usage.skill_reads("rg --files -g */SKILL.md ."), [])
        self.assertEqual(usage.skill_reads("sed -i s/a/b/ a/x/SKILL.md"), [])
        self.assertEqual(
            usage.skill_reads("apply_patch <<'EOF'\n*** Update File: a/x/SKILL.md"), []
        )
        self.assertEqual(
            usage.skill_reads("Get-Content 'C:\\\\skills\\\\x\\\\SKILL.md'"),
            ["C:/skills/x/SKILL.md"],
        )

    def t3_store(self, tables=usage.T3_TABLES):
        userdata = self.home / ".t3" / "userdata"
        userdata.mkdir(parents=True)
        db = sqlite3.connect(str(userdata / usage.T3_STORE))
        for table, columns in tables.items():
            db.execute("CREATE TABLE {} ({})".format(table, ", ".join(columns)))
        self.addCleanup(db.close)
        return db

    def t3_thread(self, db, thread, session, driver):
        payload = json.dumps(
            {"nativeThreadRef": {"driver": driver, "nativeId": session}}
        )
        db.execute(
            "INSERT INTO orchestration_v2_projection_provider_threads "
            "VALUES (?, ?, ?, ?, ?)",
            ("p-" + thread, thread, driver, driver + "Instance", payload),
        )

    def t3_item(self, db, item, thread, kind, payload):
        payload = json.dumps(
            dict(payload, startedAt="2026-06-01T09:00:00Z"), separators=(",", ":")
        )
        db.execute(
            "INSERT INTO orchestration_v2_projection_turn_items "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                item,
                thread,
                "p-" + thread,
                kind,
                "completed",
                "2026-06-01T09:00:00Z",
                payload,
            ),
        )

    def test_t3_fills_in_sessions_whose_transcripts_are_gone(self):
        write_jsonl(
            self.projects / "live.jsonl",
            [
                marker(
                    self.skills / "alpha",
                    "live",
                    "2026-06-01T10:00:00Z",
                    tool_use="toolu_live",
                ),
            ],
        )
        db = self.t3_store()
        self.t3_thread(db, "t-live", "live", "claudeAgent")
        self.t3_thread(db, "t-gone", "gone", "claudeAgent")
        self.t3_thread(db, "t-child", "child", "claudeAgent")
        self.t3_thread(db, "t-codex", "codex-gone", "codex")
        db.execute(
            "INSERT INTO orchestration_v2_projection_subagents VALUES (?, ?)",
            ("t-gone", "t-child"),
        )
        skill = {"toolName": "Skill", "output": {"success": True}}
        self.t3_item(
            db,
            "i1",
            "t-live",
            "dynamic_tool",
            dict(
                skill,
                input={"skill": "alpha"},
                nativeItemRef={"nativeId": "toolu_live"},
            ),
        )
        self.t3_item(
            db, "i2", "t-gone", "dynamic_tool", dict(skill, input={"skill": "beta"})
        )
        self.t3_item(
            db,
            "i3",
            "t-gone",
            "user_message",
            {"text": "/beta now", "createdBy": "user"},
        )
        self.t3_item(
            db,
            "i4",
            "t-gone",
            "user_message",
            {"text": "/compact", "createdBy": "user"},
        )
        self.t3_item(
            db, "i5", "t-child", "dynamic_tool", dict(skill, input={"skill": "gamma"})
        )
        read = f"pwsh -Command \"Get-Content '{self.skills.as_posix()}/idle/SKILL.md'\""
        self.t3_item(
            db, "i6", "t-codex", "command_execution", {"input": read, "exitCode": 0}
        )
        self.t3_item(
            db, "i7", "t-codex", "command_execution", {"input": read, "exitCode": 1}
        )
        self.t3_item(
            db,
            "i8",
            "t-codex",
            "user_message",
            {"text": "use $alpha please", "createdBy": "user"},
        )
        db.commit()
        report = self.report()
        rows = self.installed(report)
        self.assertEqual(report["warnings"], [])
        self.assertEqual((rows["alpha"]["sessions"], rows["alpha"]["loads"]), (2, 2))
        self.assertEqual(rows["beta"]["by_invoker"], {"explicit": 1, "model": 1})
        self.assertEqual(rows["gamma"]["by_context"], {"subagent": 1})
        self.assertEqual(rows["idle"]["inferred_sessions"], 1)
        self.assertNotIn("compact", [row["name"] for row in report["uninstalled"]])

    def test_skips_t3_with_an_unrecognised_schema(self):
        tables = dict(usage.T3_TABLES)
        del tables["orchestration_v2_projection_subagents"]
        self.t3_store(tables).commit()
        write_jsonl(
            self.projects / "s1.jsonl",
            [marker(self.skills / "alpha", "s1", "2026-06-01T10:00:00Z")],
        )
        report = self.report()
        self.assertIn("unrecognised T3 schema", report["warnings"][0])
        self.assertEqual(self.installed(report)["alpha"]["sessions"], 1)

    def test_lists_each_use_of_one_skill_since_a_date(self):
        write_jsonl(
            self.projects / "s1.jsonl",
            [
                user_text(
                    "<command-message>beta</command-message>\n<command-name>/beta</command-name>\n"
                    "<command-args>with args</command-args>",
                    "2026-05-01T09:59:00Z",
                ),
                marker(self.skills / "beta", "s1", "2026-05-01T10:00:00Z"),
                user_text("please do the thing", "2026-06-01T09:59:00Z"),
                marker(
                    self.skills / "beta",
                    "s1",
                    "2026-06-01T10:00:00Z",
                    tool_use="toolu_1",
                ),
            ],
        )
        listed = self.report(skill="beta", with_prompt=True)["uses"]
        self.assertEqual(
            [(u["invoker"], u["prompt"]) for u in listed],
            [("explicit", "/beta with args"), ("model", "please do the thing")],
        )
        self.assertEqual(listed[0]["folder"], "sample-project")
        recent = self.report(skill="beta", since="2026-05-15")["uses"]
        self.assertEqual([u["time"] for u in recent], ["2026-06-01T10:00:00Z"])
        self.assertNotIn("prompt", recent[0])

    def test_dates_skills_linked_from_the_repository_by_their_first_commit(self):
        repo = self.root / "repo"
        (repo / "skills" / "alpha").mkdir(parents=True)
        (repo / "skills" / "alpha" / "SKILL.md").write_text("---\nname: alpha\n---\n")
        env = dict(
            os.environ,
            GIT_AUTHOR_DATE="2026-01-02T03:04:05+00:00",
            GIT_COMMITTER_DATE="2026-01-02T03:04:05+00:00",
        )
        identity = ["-c", "user.name=T", "-c", "user.email=t@example.invalid"]
        for args in (
            ["init", "-q"],
            ["add", "."],
            [*identity, "commit", "-qm", "Add alpha"],
        ):
            subprocess.run(
                ["git", "-C", str(repo), *args],  # noqa: S607 - Git from PATH, as in the script
                check=True,
                env=env,
            )
        options = usage.Options(
            None, None, [repo / "skills"], None, "", "", with_prompt=False
        )
        report = usage.build_report(options, self.home, {}, repo, NOW)
        self.assertTrue(
            report["installed"][0]["added"].startswith("2026-01-02T03:04:05")
        )


if __name__ == "__main__":
    unittest.main()
