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


class _FakeContext:
    def __init__(self, session_cwd: str = "") -> None:
        self.prompt_sections: dict[str, dict] = {}
        self.middleware: list[tuple[str, object]] = []
        self.hooks: list[tuple[str, object]] = []
        self.commands: dict[str, dict] = {}
        self.skills: dict[str, dict] = {}
        self.session_envs: list[tuple[list[str], object]] = []
        self.unload_callbacks: list[object] = []
        self._session_cwd = session_cwd

    def session_cwd(self) -> str:
        return self._session_cwd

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
            ["transform_tool_result", "on_session_end", "on_session_delete"],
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


if __name__ == "__main__":
    unittest.main()
