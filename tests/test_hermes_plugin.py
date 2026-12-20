"""Tests for the RepoQL Hermes Agent companion plugin (plugins/repoql-hermes)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
PLUGIN_DIR = ROOT / "plugins" / "repoql-hermes"
ANTIGRAVITY_SKILLS = ROOT / "plugins" / "repoql-antigravity" / "skills"


def _load_plugin_module():
    spec = importlib.util.spec_from_file_location("repoql_hermes_plugin", PLUGIN_DIR / "__init__.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _FakeState:
    def __init__(self) -> None:
        self._data: dict[str, object] = {}

    def get(self, key: str, default=None):
        return self._data.get(key, default)

    def set(self, key: str, value) -> None:
        self._data[key] = value


class _FakeContext:
    def __init__(
        self,
        session_cwd: str = "",
        *,
        capabilities: set[str] | None = None,
        config: dict[str, object] | None = None,
        side_question_reply: str | None = None,
        post_card_error: Exception | None = None,
    ) -> None:
        self.prompt_sections: dict[str, dict] = {}
        self.middleware: list[tuple[str, object]] = []
        self.hooks: list[tuple[str, object]] = []
        self.commands: dict[str, dict] = {}
        self.skills: dict[str, dict] = {}
        self.session_envs: list[tuple[list[str], object]] = []
        self.unload_callbacks: list[object] = []
        self.state = _FakeState()
        self.side_question_calls: list[tuple[str, str]] = []
        self.posted_cards: list[dict] = []
        self._session_cwd = session_cwd
        self._capabilities = set(capabilities or ())
        self._config = dict(config or {})
        self._side_question_reply = side_question_reply
        self._post_card_error = post_card_error

    def session_cwd(self) -> str:
        return self._session_cwd

    def has_capability(self, capability: str) -> bool:
        return capability in self._capabilities

    def get_config(self, key: str, default=None):
        return self._config.get(key, default)

    def side_question(self, token: str, prompt: str, *, timeout: float = 15.0):
        self.side_question_calls.append((token, prompt))
        return self._side_question_reply

    def post_card(self, card: dict, *, session_key=None, origin=None):
        if self._post_card_error is not None:
            raise self._post_card_error
        self.posted_cards.append(dict(card))
        return {"ok": True, "card_id": card.get("id")}

    def on_unload(self, callback):
        self.unload_callbacks.append(callback)

    def register_session_env(self, names, resolver):
        self.session_envs.append((list(names), resolver))

    def register_system_prompt_section(self, section_id, content, *, position="after_memory", max_chars=4000):
        self.prompt_sections[section_id] = {
            "content": content,
            "position": position,
            "max_chars": max_chars,
        }

    def register_middleware(self, kind, callback):
        self.middleware.append((kind, callback))

    def register_hook(self, hook_name, callback, *, hold_stream=False):
        self.hooks.append((hook_name, callback))

    def register_command(self, name, handler, description="", args_hint="", argument_mode=None, busy_policy=None):
        self.commands[name] = {
            "handler": handler,
            "description": description,
            "args_hint": args_hint,
            "busy_policy": busy_policy,
        }

    def register_skill(self, name, path, description="", frontmatter=None):
        self.skills[name] = {
            "path": Path(path),
            "description": description,
            "frontmatter": dict(frontmatter or {}),
        }


class HermesPluginManifestAndRegistrationTests(unittest.TestCase):
    def test_manifest_is_valid_native_v2_without_external_deps(self):
        manifest_text = (PLUGIN_DIR / "plugin.yaml").read_text(encoding="utf-8")
        self.assertIn("name: repoql", manifest_text)
        self.assertIn("manifest_version: 2", manifest_text)
        self.assertIn("kind: standalone", manifest_text)
        self.assertNotIn("python_dependencies", manifest_text)
        self.assertNotIn("pip_dependencies", manifest_text)
        self.assertFalse((PLUGIN_DIR / "pyproject.toml").exists())

    def test_readme_avoids_curl_pipe_shell_scanner_trigger(self):
        readme = (PLUGIN_DIR / "README.md").read_text(encoding="utf-8")
        self.assertNotRegex(readme, r"curl\s+[^|\n]+\|\s*(ba)?sh")

    def test_register_wires_all_surfaces_and_skills(self):
        mod = _load_plugin_module()
        ctx = _FakeContext()
        mod.register(ctx)

        self.assertIn("repoql", ctx.prompt_sections)
        self.assertEqual(ctx.prompt_sections["repoql"]["position"], "after_memory")
        self.assertLessEqual(ctx.prompt_sections["repoql"]["max_chars"], 4000)

        self.assertEqual([k for k, _ in ctx.middleware], ["tool_request"])
        self.assertEqual([names for names, _ in ctx.session_envs], [["REPOQL_CWD"]])
        self.assertEqual(
            [k for k, _ in ctx.hooks],
            ["transform_tool_result", "post_llm_call", "on_session_finalize", "on_session_delete"],
        )
        self.assertIn("repoql", ctx.commands)
        self.assertEqual(ctx.commands["repoql"]["busy_policy"], "dispatch")

        expected_skills = sorted(p.name for p in ANTIGRAVITY_SKILLS.iterdir() if p.is_dir())
        self.assertEqual(sorted(ctx.skills.keys()), expected_skills)
        for name, info in ctx.skills.items():
            self.assertRegex(name, r"^[a-zA-Z0-9_-]+$")
            self.assertTrue(info["path"].is_file(), f"missing SKILL.md for {name}")
            self.assertTrue(info["description"], f"missing description for {name}")

    def test_skills_match_antigravity_inlined_set(self):
        hermes_files = sorted(
            str(p.relative_to(PLUGIN_DIR / "skills"))
            for p in (PLUGIN_DIR / "skills").rglob("*")
            if p.is_file()
        )
        ag_files = sorted(
            str(p.relative_to(ANTIGRAVITY_SKILLS))
            for p in ANTIGRAVITY_SKILLS.rglob("*")
            if p.is_file()
        )
        self.assertEqual(hermes_files, ag_files)
        for rel in hermes_files:
            self.assertEqual(
                (PLUGIN_DIR / "skills" / rel).read_bytes(),
                (ANTIGRAVITY_SKILLS / rel).read_bytes(),
                f"skill drift in {rel}",
            )


class HermesPluginBehaviorTests(unittest.TestCase):
    def setUp(self):
        self.mod = _load_plugin_module()
        self.mod._SESSION_WORKSPACES.clear()

    def test_orientation_records_workspace_and_renders_imports_uplinks_and_concepts(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "myrepo"
            (repo / ".git").mkdir(parents=True)
            (repo / ".repoql" / "concepts").mkdir(parents=True)
            (repo / ".repoql" / "concepts" / "README.md").write_text(
                "- Always check invariants\n", encoding="utf-8"
            )
            sub = repo / "src" / "app"
            sub.mkdir(parents=True)

            def fake_run(cmd, **_kwargs):
                if cmd[1] == "query":
                    return subprocess.CompletedProcess(
                        cmd, 0, "import\tgithub://org/lib/ (2 concepts)\n", ""
                    )
                if cmd[1] == "uplinks":
                    return subprocess.CompletedProcess(cmd, 0, "Accessible uplinks: team-gcp\n", "")
                return subprocess.CompletedProcess(cmd, 0, "", "")

            with (
                mock.patch.object(self.mod, "_find_rql", return_value="/usr/local/bin/rql"),
                mock.patch("subprocess.run", side_effect=fake_run),
            ):
                rendered = self.mod._render_orientation({"session_id": "sess-1", "cwd": str(sub)})

            self.assertLessEqual(len(rendered), 4000)
            self.assertIn(str(repo.resolve()), rendered)
            self.assertIn("github://org/lib/ (2 concepts)", rendered)
            self.assertIn("Accessible uplinks: team-gcp", rendered)
            self.assertIn("Always check invariants", rendered)
            self.assertEqual(self.mod._get_session_workspace("sess-1"), str(repo.resolve()))

    def test_orientation_truncates_safely_within_4000_chars(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "bigrepo"
            (repo / ".git").mkdir(parents=True)
            (repo / ".repoql" / "concepts").mkdir(parents=True)
            (repo / ".repoql" / "concepts" / "README.md").write_text("x" * 10000, encoding="utf-8")

            with mock.patch.object(self.mod, "_find_rql", return_value=None):
                rendered = self.mod._render_orientation({"session_id": "sess-big", "cwd": str(repo)})

            self.assertLessEqual(len(rendered), 4000)
            self.assertIn("truncated", rendered)

    def test_workspace_middleware_injects_only_when_safe(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "proj"
            (repo / ".git").mkdir(parents=True)
            resolved = str(repo.resolve())
            self.mod._remember_session_workspace("s1", resolved)

            # Injects workspace on mcp__repoql__explore
            res = self.mod._inject_workspace_middleware(
                tool_name="mcp__repoql__explore",
                args={"uriGlob": "file:///**", "keywords": "auth"},
                session_id="s1",
            )
            self.assertEqual(res, {"args": {"uriGlob": "file:///**", "keywords": "auth", "workspace": resolved}, "source": "repoql"})

            # Never overrides explicit workspace
            self.assertIsNone(
                self.mod._inject_workspace_middleware(
                    tool_name="mcp__repoql__read",
                    args={"uriGlob": "file:///a.py", "workspace": "/other/repo"},
                    session_id="s1",
                )
            )

            # Never injects when uplink is specified
            self.assertIsNone(
                self.mod._inject_workspace_middleware(
                    tool_name="mcp__repoql__read",
                    args={"uriGlob": "file:///a.py", "uplink": "team-gcp"},
                    session_id="s1",
                )
            )

            # Never injects on host switch command
            self.assertIsNone(
                self.mod._inject_workspace_middleware(
                    tool_name="mcp__repoql__command",
                    args={"command": "host switch '/other/repo'"},
                    session_id="s1",
                )
            )

            # Still injects on other commands like host status
            res_cmd = self.mod._inject_workspace_middleware(
                tool_name="mcp__repoql__command",
                args={"command": "host status"},
                session_id="s1",
            )
            self.assertEqual(res_cmd["args"]["workspace"], resolved)

            # Ignores non-repoql tools
            self.assertIsNone(
                self.mod._inject_workspace_middleware(
                    tool_name="read_file",
                    args={"path": "README.md"},
                    session_id="s1",
                )
            )

            # Cleanup drops session
            self.mod._on_session_cleanup(session_id="s1")
            self.assertIsNone(self.mod._get_session_workspace("s1"))

    def _fire(self, ctx, hook_name, **payload):
        for name, callback in ctx.hooks:
            if name == hook_name:
                callback(**payload)

    def test_capture_cooldown_and_in_flight_guard_last_the_session_not_the_turn(self):
        ctx = _FakeContext(config={"capture_cadence": "every_turn"})
        self.mod.register(ctx)
        self.mod._remember_session_workspace("s-turn", "/repo")

        # First turn triggers a review; the review thread is still running (guard held).
        self.assertTrue(self.mod._should_trigger_capture(ctx, "s-turn", {}))
        # Hermes fires on_session_end at the end of every turn, with a turn id.
        turn_end = {"session_id": "s-turn", "turn_id": "t1", "completed": True, "interrupted": False}
        self._fire(ctx, "on_session_end", **turn_end)
        self.assertIn("s-turn", self.mod._CAPTURE_IN_FLIGHT)
        self.assertFalse(self.mod._should_trigger_capture(ctx, "s-turn", {}))

        # The review finishes; the cooldown still holds across the next turn end.
        self.mod._CAPTURE_IN_FLIGHT.discard("s-turn")
        self._fire(ctx, "on_session_end", **{**turn_end, "turn_id": "t2"})
        self.assertFalse(self.mod._should_trigger_capture(ctx, "s-turn", {}))
        self.assertEqual(self.mod._get_session_workspace("s-turn"), "/repo")

        # A real session end clears it: finalize for one session, delete for every id removed.
        self._fire(ctx, "on_session_finalize", session_id="s-turn", platform="cli", reason="session_boundary")
        self.assertIsNone(self.mod._get_session_workspace("s-turn"))
        self.assertTrue(self.mod._should_trigger_capture(ctx, "s-turn", {}))
        self.assertTrue(self.mod._should_trigger_capture(ctx, "s-other", {}))
        self._fire(
            ctx, "on_session_delete",
            session_id="s-other", reason="delete", profile="default", deleted_ids=["s-other", "s-turn"],
        )
        self.assertEqual(self.mod._CAPTURE_IN_FLIGHT, set())
        self.assertEqual(dict(self.mod._CAPTURE_LAST_REVIEW), {})

        # State that lasts a session is bounded for the life of the process.
        for i in range(self.mod._MAX_TRACKED_SESSIONS + 5):
            self.mod._should_trigger_capture(ctx, f"s-{i}", {})
        self.assertEqual(len(self.mod._CAPTURE_LAST_REVIEW), self.mod._MAX_TRACKED_SESSIONS)

    def test_host_switch_sticks_for_the_session_and_explicit_workspace_still_wins(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp) / "first"
            second = Path(tmp) / "second repo"
            for repo in (first, second):
                (repo / ".git").mkdir(parents=True)
            ctx = _FakeContext(session_cwd=str(first))
            self.mod.register(ctx)
            explore = {"uriGlob": "file:///**", "keywords": "auth"}

            def call(tool, args, session_id="s1"):
                return self.mod._inject_workspace_middleware(tool_name=tool, args=dict(args), session_id=session_id)

            self.assertEqual(call("mcp__repoql__explore", explore)["args"]["workspace"], str(first.resolve()))

            # The switch itself is passed through untouched (rql refuses a path given twice).
            self.assertIsNone(call("mcp__repoql__command", {"command": f"host switch '{second}'"}))
            # The next call is not sent back to the session cwd.
            self.assertEqual(call("mcp__repoql__explore", explore)["args"]["workspace"], str(second))
            self.assertEqual(call("mcp__repoql__command", {"command": "host status"})["args"]["workspace"], str(second))

            # Explicit workspace and uplink still win, and do not disturb the switch.
            self.assertIsNone(call("mcp__repoql__read", {"uriGlob": "a.py", "workspace": str(first)}))
            self.assertIsNone(call("mcp__repoql__read", {"uriGlob": "a.py", "uplink": "team"}))
            self.assertEqual(call("mcp__repoql__explore", explore)["args"]["workspace"], str(second))

            # Another session is unaffected; the option form is understood; a later switch replaces the earlier one.
            self.assertEqual(call("mcp__repoql__explore", explore, "s2")["args"]["workspace"], str(first.resolve()))
            self.assertIsNone(call("mcp__repoql__command", {"command": f"host switch --path {first}"}))
            self.assertEqual(call("mcp__repoql__explore", explore)["args"]["workspace"], str(first))

            # A switch rql will refuse (not a directory) changes nothing.
            self.assertIsNone(call("mcp__repoql__command", {"command": f"host switch {tmp}/missing"}))
            self.assertEqual(call("mcp__repoql__explore", explore)["args"]["workspace"], str(first))

            # The switch is cleared with the rest of the session state.
            self.assertIsNone(call("mcp__repoql__command", {"command": f"host switch '{second}'"}))
            self._fire(ctx, "on_session_delete", session_id="s1", reason="delete", profile="default")
            self.assertEqual(call("mcp__repoql__explore", explore)["args"]["workspace"], str(first.resolve()))

    def test_transform_tool_result_surfaces_vocabulary_on_read_and_concepts_on_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "proj"
            (repo / ".git").mkdir(parents=True)
            resolved = str(repo.resolve())
            self.mod._remember_session_workspace("s2", resolved)

            calls = []

            def fake_run(cmd, **kwargs):
                calls.append((cmd, kwargs.get("input")))
                if cmd[1:3] == ["vocabulary", "hints"]:
                    return subprocess.CompletedProcess(cmd, 0, "harness — An AI agent integration\n", "")
                if cmd[1:3] == ["concept", "hints"]:
                    return subprocess.CompletedProcess(
                        cmd, 0, "concept:///rule/a.md\tKeep edits surgical.\n", ""
                    )
                return subprocess.CompletedProcess(cmd, 0, "", "")

            with (
                mock.patch.object(self.mod, "_find_rql", return_value="/usr/local/bin/rql"),
                mock.patch("subprocess.run", side_effect=fake_run),
            ):
                read_out = self.mod._transform_tool_result(
                    tool_name="read_file",
                    args={"path": "app/[slug]/page.tsx"},
                    result=json.dumps({"content": "uses harness"}),
                    session_id="s2",
                    status="ok",
                )
                self.assertIn("# RepoQL Vocabulary Hints", read_out)
                self.assertIn("harness — An AI agent integration", read_out)
                # Glob metacharacters escaped for native file paths
                self.assertIn("%5Bslug]", calls[0][0][3])

                write_out = self.mod._transform_tool_result(
                    tool_name="patch",
                    args={"path": "src/main.py"},
                    result="patched",
                    session_id="s2",
                    status="ok",
                )
                self.assertIn("# RepoQL Concept Reminders", write_out)
                self.assertIn("Keep edits surgical.", write_out)

                # Errors are skipped
                self.assertIsNone(
                    self.mod._transform_tool_result(
                        tool_name="read_file",
                        args={"path": "src/main.py"},
                        result='{"error": "missing"}',
                        session_id="s2",
                        status="error",
                    )
                )

    def test_the_startup_listing_is_the_query_the_other_harnesses_send(self):
        # The plugin carries its own copy of the session-start listing. Hold it to the shell hook's, so a
        # change to one is a change to both.
        hook = (ROOT / "plugins" / "repoql" / "scripts" / "session-start.sh").read_text(encoding="utf-8")
        plugin = _load_plugin_module()
        self.assertEqual(plugin._LISTING_SQL, re.search(r'listing_sql="(WITH repos AS.*?ORDER BY section, uri)"', hook).group(1))
        self.assertEqual(plugin._ROSTER_SQL, re.search(r'roster_sql="(.*?)"\n', hook).group(1))

    def test_a_host_that_refuses_the_listing_still_names_every_source_and_says_what_is_missing(self):
        plugin = _load_plugin_module()

        def answer(listing, roster):
            def run(rql, args, **_):
                reply = listing if args[1] == plugin._LISTING_SQL else roster
                return mock.Mock(returncode=reply[0], stdout=reply[1], stderr=reply[2])
            return run

        refused = (1, "", "Binder Error: column kind not found")
        rows = (0, "import\tgithub://acme/billing\nimport\tworkos://prod\n", "")
        with mock.patch.object(plugin, "_run_rql", answer(refused, rows)):
            self.assertEqual(plugin._query_mounts("rql", "/w"), ([], ["github://acme/billing", "workos://prod"], "roster"))
        with mock.patch.object(plugin, "_run_rql", answer(refused, refused)):
            self.assertEqual(plugin._query_mounts("rql", "/w")[2], "silent")
        absent = (1, "", "No host is running for this repository, and --no-launch suppressed starting one.")
        with mock.patch.object(plugin, "_run_rql", answer(absent, rows)):
            self.assertEqual(plugin._query_mounts("rql", "/w")[2], "absent")

    def test_repoql_command_runs_host_status_and_uplinks(self):
        def fake_run(cmd, **_kwargs):
            return subprocess.CompletedProcess(cmd, 0, f"ran {' '.join(cmd[1:])}\n", "")

        with (
            mock.patch.object(self.mod, "_find_rql", return_value="/usr/local/bin/rql"),
            mock.patch("subprocess.run", side_effect=fake_run),
        ):
            self.assertEqual(self.mod._handle_repoql_command(""), "ran host status")
            self.assertEqual(self.mod._handle_repoql_command("uplinks"), "ran uplinks")

    def test_session_env_and_session_cwd_never_fall_back_to_hermes_install_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            hermes_home = Path(tmp) / ".hermes"
            hermes_install = hermes_home / "hermes-agent"
            (hermes_install / ".git").mkdir(parents=True)

            user_repo = Path(tmp) / "user-repo"
            (user_repo / ".git").mkdir(parents=True)
            user_sub = user_repo / "pkg"
            user_sub.mkdir()

            # 1. Gateway cwd is ~/.hermes/hermes-agent and session_cwd is empty -> must NOT bind to Hermes install
            ctx = _FakeContext(session_cwd="")
            self.mod.register(ctx)
            with (
                mock.patch.dict("os.environ", {"HERMES_HOME": str(hermes_home)}),
                mock.patch("os.getcwd", return_value=str(hermes_install)),
            ):
                self.assertIsNone(self.mod._resolve_active_workspace("sess-gw"))
                self.assertEqual(self.mod._resolve_session_env("sess-gw"), {"REPOQL_CWD": None})
                self.assertIsNone(
                    self.mod._inject_workspace_middleware(
                        tool_name="mcp__repoql__explore",
                        args={"uriGlob": "file:///**"},
                        session_id="sess-gw",
                    )
                )

            # 2. Live ctx.session_cwd() points to user's repo even when gateway os.getcwd() is Hermes install
            ctx._session_cwd = str(user_sub)
            with (
                mock.patch.dict("os.environ", {"HERMES_HOME": str(hermes_home)}),
                mock.patch("os.getcwd", return_value=str(hermes_install)),
            ):
                expected = str(user_repo.resolve())
                self.assertEqual(self.mod._resolve_session_env("sess-gw"), {"REPOQL_CWD": expected})
                mw = self.mod._inject_workspace_middleware(
                    tool_name="mcp__repoql__read",
                    args={"uriGlob": "file:///README.md"},
                    session_id="sess-gw",
                )
                self.assertEqual(mw["args"]["workspace"], expected)

            # 3. Unload clears context cleanly
            for cb in ctx.unload_callbacks:
                cb()
            self.assertIsNone(self.mod._ACTIVE_CTX)

    def test_closed_loop_capture_parses_deduplicates_posts_card_and_saves(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "myrepo"
            (repo / ".git").mkdir(parents=True)
            (repo / ".repoql" / "concepts" / "rule").mkdir(parents=True)
            (repo / ".repoql" / "concepts" / "rule" / "AlreadyKnown.md").write_text("# existing\n", encoding="utf-8")

            reply = """```json
{
  "proposals": [
    {
      "kind": "concept",
      "name": "AlreadyKnown",
      "category": "rule",
      "invariant": "Should be skipped because file already exists."
    },
    {
      "kind": "concept",
      "name": "GatewayCwdRule",
      "category": "rule",
      "invariant": "Read ctx.session_cwd() instead of os.getcwd() in Hermes gateway plugins.",
      "why": "Gateway os.getcwd() points at ~/.hermes/hermes-agent.",
      "tags": ["hermes", "gateway"],
      "relevance": "plugins/repoql-hermes/**",
      "subcategory": "hermes"
    },
    {
      "kind": "vocabulary",
      "term": "Capsule",
      "meaning": "A version-controlled concept document under .repoql/concepts/.",
      "aliases": ["concept", "invariant doc"],
      "domain": "memory"
    }
  ]
}
```"""
            ctx = _FakeContext(
                session_cwd=str(repo),
                capabilities={"llm.side_question", "conversation.cards"},
                side_question_reply=reply,
            )
            self.mod.register(ctx)

            # Without due review_signals, trigger stays quiet
            self.assertFalse(self.mod._should_trigger_capture(ctx, "s-cap", {"skill_review_due": False}))
            # With skill_review_due, trigger fires once then cools down
            self.assertTrue(self.mod._should_trigger_capture(ctx, "s-cap", {"skill_review_due": True}))
            self.assertFalse(self.mod._should_trigger_capture(ctx, "s-cap", {"skill_review_due": True}))

            added = self.mod._run_capture_review(ctx, "tok-1", str(repo.resolve()), session_id="s-cap", post_card=True)
            # Only GatewayCwdRule added (AlreadyKnown skipped; reply capped to first 2 raw entries)
            self.assertEqual([a["id"] for a in added], ["c1"])
            self.assertEqual(len(ctx.posted_cards), 1)
            self.assertIn("GatewayCwdRule", ctx.posted_cards[0]["text"])
            self.assertIn("/repoql save c1", ctx.posted_cards[0]["text"])

            # /repoql pending shows it
            pending_out = self.mod._handle_repoql_command("pending")
            self.assertIn("[c1] concept: rule/hermes/GatewayCwdRule", pending_out)

            # /repoql save c1 invokes rql concept add with exact flags
            ran_cmds = []

            def fake_run(cmd, **kwargs):
                ran_cmds.append((cmd, kwargs.get("cwd")))
                return subprocess.CompletedProcess(cmd, 0, "concept:///rule/hermes/GatewayCwdRule.md\n", "")

            with (
                mock.patch.object(self.mod, "_find_rql", return_value="/usr/local/bin/rql"),
                mock.patch("subprocess.run", side_effect=fake_run),
            ):
                save_out = self.mod._handle_repoql_command("save c1")
            self.assertIn("Saved `c1`", save_out)
            self.assertEqual(
                ran_cmds[0][0][:5],
                ["/usr/local/bin/rql", "concept", "add", "GatewayCwdRule", "rule"],
            )
            self.assertIn("--tags", ran_cmds[0][0])
            self.assertIn("--relevance", ran_cmds[0][0])
            self.assertIn("--why", ran_cmds[0][0])
            self.assertIn("--subcategory", ran_cmds[0][0])
            # Cleared from pending after save
            self.assertEqual(self.mod._load_pending_captures(ctx), [])

    def test_capture_degrades_gracefully_when_capabilities_missing_or_post_card_unsupported(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            (repo / ".git").mkdir(parents=True)

            # Missing llm.side_question -> /repoql review explains how to enable
            ctx_no_cap = _FakeContext(session_cwd=str(repo), capabilities=set())
            self.mod.register(ctx_no_cap)
            msg = self.mod._handle_repoql_command("review", side_question_token="tok")
            self.assertIn("hermes plugins enable repoql", msg)

            # post_card raising RuntimeError (isolation: host) still saves pending proposal cleanly
            vocab_reply = json.dumps({
                "proposals": [{
                    "kind": "vocabulary",
                    "term": "Uplink",
                    "meaning": "A shared remotely hosted RepoQL index.",
                    "aliases": ["remote index", "team server"],
                    "domain": "cloud",
                }]
            })
            ctx_host = _FakeContext(
                session_cwd=str(repo),
                capabilities={"llm.side_question", "conversation.cards"},
                side_question_reply=vocab_reply,
                post_card_error=RuntimeError("PluginHostUnsupported"),
            )
            self.mod.register(ctx_host)
            added = self.mod._run_capture_review(ctx_host, "tok-2", str(repo.resolve()), post_card=True)
            self.assertEqual([a["id"] for a in added], ["v1"])

            # /repoql save v1 runs rql vocabulary add
            ran = []
            with (
                mock.patch.object(self.mod, "_find_rql", return_value="/usr/local/bin/rql"),
                mock.patch(
                    "subprocess.run",
                    side_effect=lambda cmd, **_kw: (ran.append(cmd), subprocess.CompletedProcess(cmd, 0, "ok\n", ""))[1],
                ),
            ):
                out = self.mod._handle_repoql_command("save v1")
            self.assertIn("Saved `v1`", out)
            self.assertEqual(
                ran[0],
                [
                    "/usr/local/bin/rql", "vocabulary", "add", "Uplink",
                    "A shared remotely hosted RepoQL index.",
                    "--aliases", "remote index;team server",
                    "--domain", "cloud",
                ],
            )


if __name__ == "__main__":
    unittest.main()
