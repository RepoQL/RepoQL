"""RepoQL companion plugin for Hermes Agent.

Complements the ``mcp_servers.repoql`` MCP server in Hermes's ``config.yaml``:
- Freezes concise RepoQL orientation (tools, active workspace, imports, uplinks,
  concept index) into each session's system prompt, compensating for Hermes
  discarding MCP ``InitializeResult.instructions``.
- Automatically injects ``workspace`` into ``mcp__repoql__*`` tool calls via
  ``tool_request`` middleware so a shared gateway/profile MCP server targets
  each session's live repository without manual flags.
- Surfaces repository vocabulary hints after file reads and concept reminders
  after file edits via ``transform_tool_result`` (matching Claude Code,
  Antigravity, and OpenClaw hooks).
- Registers RepoQL's 16 skills read-only under the ``repoql:`` namespace and
  provides an in-session ``/repoql`` status slash command.

Pure Python standard library only — zero external dependencies, compatible with
both ``in_process`` and ``plugins.isolation: host`` modes.
"""

from __future__ import annotations

from collections import OrderedDict
import json
import logging
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import threading
from typing import Any, Mapping, Optional

logger = logging.getLogger("hermes_plugins.repoql")

_PLUGIN_DIR = Path(__file__).resolve().parent
_SKILLS_DIR = _PLUGIN_DIR / "skills"

_MAX_TRACKED_SESSIONS = 512
_PROMPT_SECTION_MAX_CHARS = 4000
_ORIENTATION_TIMEOUT_S = 3.0
_HINT_TIMEOUT_S = 3.0
_MAX_VOCAB_STDIN_BYTES = 65536
_MAX_CONCEPT_FILES = 8
_MAX_CONCEPT_HINTS = 5

_MCP_REPOQL_PREFIX = "mcp__repoql__"
_READ_TOOL_NAMES = frozenset({"read_file", "mcp__repoql__read"})
_WRITE_TOOL_NAMES = frozenset({"write_file", "patch"})

_CONCEPT_INDEX_CANDIDATES = (".repoql/concepts/readme.md", ".repoql/concepts/README.md")

_LISTING_SQL = (
    "WITH repos AS ("
    "SELECT CASE WHEN kind = 'workspace' THEN 'workspace' ELSE 'import' END AS section, "
    "CASE WHEN kind NOT IN ('workspace', 'import') THEN kind END AS label, "
    "COLUMNS(c -> c IN ('uri', 'source_uri')) AS uri, "
    "concat_ws('/', scheme, nullif(authority, ''), nullif(trim(path_prefix, '/'), '')) AS memory "
    "FROM Filesystems "
    "WHERE scheme NOT IN ('file', 'help', 'concept', 'vocabulary', 'worktree') "
    "AND coalesce(kind, '') NOT IN ('primary', 'worktree')), "
    "memory AS (SELECT uri FROM Files WHERE (uri LIKE 'concept:///%' AND extension = '.md' "
    "AND lower(name) <> 'readme.md') OR uri LIKE 'vocabulary:///%'), "
    "counts AS (SELECT r.section, r.label, r.uri, "
    "count(m.uri) FILTER (WHERE starts_with(m.uri, 'concept:///' || r.memory || '/')) AS concepts, "
    "count(m.uri) FILTER (WHERE starts_with(m.uri, 'vocabulary:///' || r.memory || '/')) AS words "
    "FROM repos r LEFT JOIN memory m "
    "ON starts_with(m.uri, 'concept:///' || r.memory || '/') "
    "OR starts_with(m.uri, 'vocabulary:///' || r.memory || '/') "
    "GROUP BY r.section, r.label, r.uri) "
    "SELECT section AS kind, uri || coalesce(' (' || nullif(concat_ws(', ', label, "
    "CASE WHEN concepts > 0 THEN concepts || ' concept' || CASE WHEN concepts = 1 THEN '' ELSE 's' END END, "
    "CASE WHEN words > 0 THEN words || ' vocab word' || CASE WHEN words = 1 THEN '' ELSE 's' END END), '') || ')', '') AS line "
    "FROM counts ORDER BY section, uri"
)

_LEGACY_LISTING_SQL = (
    "SELECT 'import' AS kind, uri AS line "
    "FROM (SELECT COLUMNS(c -> c IN ('uri', 'source_uri')) AS uri FROM Filesystems) "
    "WHERE uri LIKE 'github://%' ORDER BY uri"
)

_PREAMBLE = """\
# RepoQL

The `repoql` MCP server (`mcp__repoql__*`, discoverable via `tool_search`) is a pre-built structural index of this workspace — every file, symbol, and relationship parsed and summarized. Survey a thousand files for ~1,500 tokens instead of grepping and opening dozens.

- Start with `mcp__repoql__explore` (`uriGlob`, `keywords`, `question`) before grepping blind.
- Use `mcp__repoql__read` for precise slices (`#symbol=Name`, `#line=40,80`, `=> structure`, `=> tree: headlines`, `=> history`, `=> blame`).
- Use `mcp__repoql__query` for DuckDB SQL over files, symbols, git, and parsed data; `mcp__repoql__explain` for cited answers (including `help:///**` docs); `mcp__repoql__discover_vocabulary` when local names differ from yours.
- `concept:///**` holds repository invariants (`capture_concept` records new ones); `github://owner/repo/**` and `<scheme>://**` reach imports and connectors."""

_SESSION_LOCK = threading.Lock()
_SESSION_WORKSPACES: OrderedDict[str, str] = OrderedDict()
_ACTIVE_CTX: Any = None


def _plugin_session_cwd() -> Optional[str]:
    """Read Hermes's task-local session cwd (never the gateway's own install-dir cwd)."""
    ctx = _ACTIVE_CTX
    if ctx is None:
        return None
    getter = getattr(ctx, "session_cwd", None)
    if not callable(getter):
        return None
    try:
        cwd = getter()
    except Exception:
        return None
    return cwd.strip() if isinstance(cwd, str) and cwd.strip() else None


def _is_hermes_internal_path(path: str) -> bool:
    """True when *path* sits inside Hermes's own home/install tree (e.g. ``~/.hermes/hermes-agent``).

    The gateway process's ``os.getcwd()`` is Hermes's own git checkout; never treat that ambient
    process directory as the user's repository unless the session explicitly targets it.
    """
    try:
        candidate = Path(path).expanduser().resolve()
    except OSError:
        return False

    roots: list[Path] = []
    env_home = os.environ.get("HERMES_HOME")
    if env_home:
        try:
            roots.append(Path(env_home).expanduser().resolve())
        except OSError:
            pass
    try:
        home = Path.home().resolve()
        roots.append(home / ".hermes")
        if sys.platform == "win32":
            local_app_data = os.environ.get("LOCALAPPDATA")
            roots.append(
                Path(local_app_data).resolve() / "hermes"
                if local_app_data
                else home / "AppData" / "Local" / "hermes"
            )
    except OSError:
        pass
    try:
        if _PLUGIN_DIR.parent.name == "plugins":
            roots.append(_PLUGIN_DIR.parent.parent.resolve())
    except OSError:
        pass

    for root in roots:
        if candidate == root or root in candidate.parents:
            return True
    return False


def _remember_session_workspace(session_id: str, workspace: str) -> None:
    if not session_id or not workspace:
        return
    with _SESSION_LOCK:
        _SESSION_WORKSPACES[session_id] = workspace
        _SESSION_WORKSPACES.move_to_end(session_id)
        while len(_SESSION_WORKSPACES) > _MAX_TRACKED_SESSIONS:
            _SESSION_WORKSPACES.popitem(last=False)


def _get_session_workspace(session_id: Optional[str]) -> Optional[str]:
    if not session_id:
        return None
    with _SESSION_LOCK:
        return _SESSION_WORKSPACES.get(session_id)


def _forget_session_workspace(session_id: Optional[str]) -> None:
    if not session_id:
        return
    with _SESSION_LOCK:
        _SESSION_WORKSPACES.pop(session_id, None)


def _find_rql() -> Optional[str]:
    """Locate the ``rql`` executable on PATH or well-known user bin directories."""
    found = shutil.which("rql")
    if found:
        return found

    home = Path.home()
    candidates: list[Path] = []
    if sys.platform == "win32":
        local_app_data = os.environ.get("LOCALAPPDATA")
        if local_app_data:
            candidates.append(Path(local_app_data) / "rql" / "rql.exe")
        candidates.append(home / ".local" / "bin" / "rql.exe")
    else:
        candidates.extend([
            home / ".local" / "bin" / "rql",
            Path("/opt/homebrew/bin/rql"),
            Path("/usr/local/bin/rql"),
        ])

    for candidate in candidates:
        try:
            if candidate.is_file() and os.access(candidate, os.X_OK):
                return str(candidate)
        except OSError:
            continue
    return None


def _resolve_workspace_root(cwd: Optional[str]) -> Optional[str]:
    """Return an enclosing git repository or ``.repoql`` workspace root for *cwd*, else None."""
    if not cwd:
        return None
    try:
        current = Path(cwd).expanduser().resolve()
    except OSError:
        return None
    if not current.is_dir():
        return None

    home: Optional[Path]
    try:
        home = Path.home().resolve()
    except OSError:
        home = None

    # Direct .repoql marker always wins (including designated parent workspaces).
    probe = current
    while True:
        if (probe / ".repoql").exists() and (probe != home or (probe / ".repoql" / "config.json").is_file() or (probe / ".repoql" / "concepts").is_dir()):
            if (probe / ".git").exists() or (probe / ".repoql" / "concepts").is_dir() or (probe / ".repoql" / "config.json").is_file():
                return str(probe)
        if (probe / ".git").exists():
            return str(probe)
        if probe.parent == probe:
            return None
        probe = probe.parent


def _literal_target(path: str) -> str:
    """Escape RepoQL URI glob metacharacters in a literal filesystem path."""
    return (
        path.replace("*", "%2A")
        .replace("?", "%3F")
        .replace("[", "%5B")
        .replace("{", "%7B")
        .replace(";", "%3B")
    )


def _run_rql(
    rql: str,
    args: list[str],
    *,
    cwd: Optional[str] = None,
    stdin_text: Optional[str] = None,
    timeout: float = _HINT_TIMEOUT_S,
) -> Optional[subprocess.CompletedProcess[str]]:
    env = dict(os.environ)
    if cwd:
        env["REPOQL_CWD"] = cwd
    try:
        return subprocess.run(
            [rql, *args],
            input=stdin_text,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=cwd if cwd and os.path.isdir(cwd) else None,
            env=env,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None


def _query_mounts(rql: str, workspace: str) -> tuple[list[str], list[str], bool]:
    """Query already-running host for mounted workspace repos and imports (never launches a host)."""
    for sql in (_LISTING_SQL, _LEGACY_LISTING_SQL):
        proc = _run_rql(
            rql,
            ["query", sql, "--timeout-ms", "2000", "--no-launch"],
            cwd=workspace,
            timeout=_ORIENTATION_TIMEOUT_S,
        )
        if proc is not None and proc.returncode == 0:
            workspace_repos: list[str] = []
            imports: list[str] = []
            for raw_line in proc.stdout.splitlines():
                parts = raw_line.split("\t", 1)
                if len(parts) != 2 or "://" not in parts[1]:
                    continue
                kind, line = parts[0].strip(), parts[1].strip()
                if kind == "workspace":
                    workspace_repos.append(line)
                elif kind == "import":
                    imports.append(line)
            return workspace_repos, imports, True
    return [], [], False


def _query_uplinks(rql: str, workspace: Optional[str]) -> str:
    proc = _run_rql(rql, ["uplinks"], cwd=workspace, timeout=_ORIENTATION_TIMEOUT_S)
    if proc is None or proc.returncode != 0:
        return ""
    return proc.stdout.strip()


def _read_concept_index(workspace: str) -> Optional[tuple[str, str]]:
    root = Path(workspace)
    for rel in _CONCEPT_INDEX_CANDIDATES:
        candidate = root / rel
        try:
            if candidate.is_file():
                text = candidate.read_text(encoding="utf-8", errors="replace").strip()
                if text:
                    return rel, text
        except OSError:
            continue
    return None


def _truncate_section(text: str, limit: int = _PROMPT_SECTION_MAX_CHARS) -> str:
    if len(text) <= limit:
        return text
    suffix = "\n…(truncated; browse concept:///** or run mcp__repoql__command)"
    keep = max(0, limit - len(suffix))
    return text[:keep].rstrip() + suffix


def _render_orientation(session_info: Mapping[str, Any]) -> str:
    """Build the frozen per-session RepoQL system prompt section."""
    session_id = str(session_info.get("session_id") or "")
    raw_cwd = str(session_info.get("cwd") or "") or (_plugin_session_cwd() or "")
    workspace = _resolve_workspace_root(raw_cwd)
    if session_id and workspace:
        _remember_session_workspace(session_id, workspace)

    sections: list[str] = [_PREAMBLE]
    if workspace:
        sections.append(
            f"## Workspace\nActive workspace: `{workspace}` (bound automatically on `mcp__repoql__*` calls; "
            "pass `workspace=\"<path>\"` or `uplink=\"<name>\"` explicitly to target another repository)."
        )
    else:
        sections.append(
            "## Workspace\nNo repository detected in the current working directory. Pass "
            "`workspace=\"<absolute-project-path>\"` on `mcp__repoql__*` calls (or `uplink=\"<name>\"`)."
        )

    rql = _find_rql()
    if rql is None:
        sections.append(
            "## Setup\n`rql` was not found on PATH. Install RepoQL from https://repoql.com/start "
            "and run `rql install --agent hermes`."
        )
    else:
        if workspace:
            workspace_repos, imports, queried = _query_mounts(rql, workspace)
            if workspace_repos:
                lines = "\n".join(workspace_repos[:20])
                if len(workspace_repos) > 20:
                    lines += f"\n…and {len(workspace_repos) - 20} more (SELECT uri FROM Filesystems)"
                sections.append(
                    "## Workspace Repositories\n"
                    "Each repository answers at its own URI below:\n" + lines
                )
            if imports:
                lines = "\n".join(imports[:25])
                if len(imports) > 25:
                    lines += f"\n…and {len(imports) - 25} more (SELECT uri FROM Filesystems)"
                sections.append("## Imported Repositories\n" + lines)
            elif not queried:
                sections.append(
                    "## Imported Repositories\n"
                    "(not checked — host not running yet; starts automatically on the first RepoQL call)"
                )

        uplinks = _query_uplinks(rql, workspace)
        if uplinks:
            sections.append("## Accessible Uplinks\n" + uplinks)

    if workspace:
        concept_index = _read_concept_index(workspace)
        if concept_index is not None:
            rel_path, concept_text = concept_index
            sections.append(f"## Repository Concepts ({rel_path})\n\n{concept_text}")

    return _truncate_section("\n\n".join(sections))


def _is_host_switch_command(tool_name: str, args: Mapping[str, Any]) -> bool:
    if tool_name != "mcp__repoql__command":
        return False
    cmd = str(args.get("command") or "").strip().lower()
    return cmd == "host switch" or cmd.startswith("host switch ")


def _resolve_active_workspace(session_id: Optional[str], cwd: Optional[str] = None) -> Optional[str]:
    if cwd:
        resolved = _resolve_workspace_root(cwd)
        if resolved:
            if session_id:
                _remember_session_workspace(session_id, resolved)
            return resolved
    live_cwd = _plugin_session_cwd()
    if live_cwd:
        resolved = _resolve_workspace_root(live_cwd)
        if resolved:
            if session_id:
                _remember_session_workspace(session_id, resolved)
            return resolved
    remembered = _get_session_workspace(session_id)
    if remembered:
        return remembered
    try:
        ambient = os.getcwd()
    except OSError:
        return None
    if _is_hermes_internal_path(ambient):
        return None
    return _resolve_workspace_root(ambient)


def _resolve_session_env(session_id: str) -> dict[str, Optional[str]]:
    """Inject ``REPOQL_CWD`` into every terminal/execute_code subprocess for *session_id*."""
    workspace = _resolve_active_workspace(session_id)
    return {"REPOQL_CWD": workspace}


def _inject_workspace_middleware(
    *,
    tool_name: str = "",
    args: Optional[dict[str, Any]] = None,
    session_id: Optional[str] = None,
    cwd: Optional[str] = None,
    **_kwargs: Any,
) -> Optional[dict[str, Any]]:
    """Bind ``mcp__repoql__*`` calls to the session's live workspace when not explicitly overridden."""
    if not tool_name.startswith(_MCP_REPOQL_PREFIX) or not isinstance(args, dict):
        return None
    if isinstance(args.get("workspace"), str) and args["workspace"].strip():
        return None
    if isinstance(args.get("uplink"), str) and args["uplink"].strip():
        return None
    if _is_host_switch_command(tool_name, args):
        return None

    workspace = _resolve_active_workspace(session_id, cwd)
    if not workspace:
        return None

    updated = dict(args)
    updated["workspace"] = workspace
    return {"args": updated, "source": "repoql"}


def _extract_result_text(result: Any) -> str:
    if isinstance(result, str):
        raw = result
        try:
            parsed = json.loads(raw)
        except (TypeError, ValueError):
            parsed = None
        if isinstance(parsed, dict):
            if parsed.get("error") or parsed.get("isError") or parsed.get("is_error"):
                return ""
            for key in ("content", "result", "text", "output"):
                value = parsed.get(key)
                if isinstance(value, str) and value:
                    return value
                if isinstance(value, list):
                    texts = [
                        item.get("text", "")
                        for item in value
                        if isinstance(item, dict) and isinstance(item.get("text"), str)
                    ]
                    joined = "\n".join(t for t in texts if t)
                    if joined:
                        return joined
        return raw
    return ""


def _extract_write_targets(args: Mapping[str, Any]) -> list[str]:
    targets: list[str] = []
    for key in ("path", "file_path"):
        value = args.get(key)
        if isinstance(value, str) and value.strip():
            targets.append(value.strip())
    for list_key in ("edits", "files"):
        items = args.get(list_key)
        if isinstance(items, list):
            for item in items:
                if isinstance(item, str) and item.strip():
                    targets.append(item.strip())
                elif isinstance(item, dict):
                    for key in ("path", "file_path"):
                        value = item.get(key)
                        if isinstance(value, str) and value.strip():
                            targets.append(value.strip())
    # Preserve order, deduplicate.
    seen: set[str] = set()
    unique: list[str] = []
    for item in targets:
        if item not in seen:
            seen.add(item)
            unique.append(item)
    return unique


def _normalize_target_for_rql(target: str, workspace: str, *, is_native_file_tool: bool) -> str:
    cleaned = target.split(" =>", 1)[0].split("#", 1)[0].strip()
    if not cleaned:
        return ""
    if is_native_file_tool:
        if "://" not in cleaned and not os.path.isabs(cleaned):
            cleaned = os.path.join(workspace, cleaned)
        return _literal_target(cleaned)
    return cleaned


def _query_vocabulary_hints(
    rql: str, workspace: str, session_id: str, target: str, text: str
) -> str:
    clipped = text.encode("utf-8", errors="ignore")[:_MAX_VOCAB_STDIN_BYTES].decode("utf-8", errors="ignore")
    if not clipped:
        return ""
    proc = _run_rql(
        rql,
        ["vocabulary", "hints", target, "--session", session_id, "--limit", "5", "--max-chars", "2000"],
        cwd=workspace,
        stdin_text=clipped,
        timeout=_HINT_TIMEOUT_S,
    )
    if proc is None or proc.returncode != 0:
        return ""
    return proc.stdout.strip()


def _query_concept_hints(rql: str, workspace: str, session_id: str, files: list[str]) -> str:
    chunks: list[str] = []
    remaining = _MAX_CONCEPT_HINTS
    for raw_file in files[:_MAX_CONCEPT_FILES]:
        if remaining <= 0:
            break
        target = _normalize_target_for_rql(raw_file, workspace, is_native_file_tool=True)
        if not target:
            continue
        proc = _run_rql(
            rql,
            ["concept", "hints", target, "--session", session_id, "--limit", str(remaining)],
            cwd=workspace,
            timeout=_HINT_TIMEOUT_S,
        )
        if proc is None or proc.returncode != 0:
            continue
        out = proc.stdout.strip()
        if not out:
            continue
        matched = sum(
            1
            for line in out.splitlines()
            if "://" in line and "\t" in line
        )
        if matched <= 0:
            continue
        chunks.append(out)
        remaining -= matched
    return "\n\n".join(chunks)


def _transform_tool_result(
    *,
    tool_name: str = "",
    args: Optional[Mapping[str, Any]] = None,
    result: Any = None,
    session_id: Optional[str] = None,
    status: Optional[str] = None,
    cwd: Optional[str] = None,
    **_kwargs: Any,
) -> Optional[str]:
    """Append RepoQL vocabulary hints after reads and concept reminders after edits."""
    if status == "error" or not isinstance(result, str) or not isinstance(args, Mapping):
        return None
    if tool_name not in _READ_TOOL_NAMES and tool_name not in _WRITE_TOOL_NAMES:
        return None
    if not session_id:
        return None

    workspace = (
        _resolve_workspace_root(str(args.get("workspace") or ""))
        or _resolve_active_workspace(session_id, cwd)
    )
    if not workspace:
        return None

    rql = _find_rql()
    if rql is None:
        return None

    if tool_name in _READ_TOOL_NAMES:
        raw_target = (
            args.get("path")
            or args.get("file_path")
            or args.get("uriGlob")
            or args.get("uri")
        )
        if not isinstance(raw_target, str) or not raw_target.strip():
            return None
        text = _extract_result_text(result)
        if not text:
            return None
        target = _normalize_target_for_rql(
            raw_target, workspace, is_native_file_tool=(tool_name == "read_file")
        )
        if not target:
            return None
        hints = _query_vocabulary_hints(rql, workspace, session_id, target, text)
        if not hints:
            return None
        return f"{result}\n\n# RepoQL Vocabulary Hints\n\n{hints}"

    # Write / patch tools -> surface governing concepts
    targets = _extract_write_targets(args)
    if not targets:
        return None
    hints = _query_concept_hints(rql, workspace, session_id, targets)
    if not hints:
        return None
    return f"{result}\n\n# RepoQL Concept Reminders\n\n{hints}"


def _on_session_cleanup(*, session_id: Optional[str] = None, **_kwargs: Any) -> None:
    _forget_session_workspace(session_id)


def _handle_repoql_command(raw_args: str = "", **kwargs: Any) -> str:
    """In-session ``/repoql`` command showing host status for the current workspace."""
    rql = _find_rql()
    if rql is None:
        return "rql was not found on PATH. Install RepoQL from https://repoql.com/start."

    session_id = str(kwargs.get("session_id") or "")
    cwd = str(kwargs.get("cwd") or "")
    workspace = _resolve_active_workspace(session_id, cwd)
    sub = raw_args.strip()
    if sub == "uplinks":
        cmd = ["uplinks"]
    else:
        cmd = ["host", "status"]

    proc = _run_rql(rql, cmd, cwd=workspace, timeout=15.0)
    if proc is None:
        return "Could not run rql (timed out or failed to start)."
    output = (proc.stdout or proc.stderr or "").strip()
    return output or f"rql exited with status {proc.returncode}."


def _parse_skill_frontmatter(skill_md: Path) -> tuple[str, str, dict[str, Any]]:
    """Minimal stdlib frontmatter parser for ``SKILL.md`` files."""
    fallback_name = skill_md.parent.name
    try:
        text = skill_md.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return fallback_name, "", {}

    match = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", text, re.DOTALL)
    if not match:
        return fallback_name, "", {}

    frontmatter: dict[str, Any] = {}
    for line in match.group(1).splitlines():
        kv = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", line)
        if not kv:
            continue
        key, raw_val = kv.group(1), kv.group(2).strip()
        if not raw_val:
            continue
        if (raw_val.startswith('"') and raw_val.endswith('"')) or (
            raw_val.startswith("'") and raw_val.endswith("'")
        ):
            raw_val = raw_val[1:-1]
        frontmatter[key] = raw_val

    name = str(frontmatter.get("name") or fallback_name).strip() or fallback_name
    description = str(frontmatter.get("description") or "").strip()
    return name, description, frontmatter


def _register_bundled_skills(ctx: Any) -> None:
    if not _SKILLS_DIR.is_dir():
        return
    for skill_dir in sorted(p for p in _SKILLS_DIR.iterdir() if p.is_dir()):
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.is_file():
            continue
        name, description, frontmatter = _parse_skill_frontmatter(skill_md)
        try:
            ctx.register_skill(name, skill_md, description=description, frontmatter=frontmatter)
        except Exception as exc:
            logger.warning("RepoQL plugin skipped skill %s: %s", skill_dir.name, exc)


def register(ctx: Any) -> None:
    """Hermes Agent plugin entrypoint."""
    global _ACTIVE_CTX
    _ACTIVE_CTX = ctx
    if hasattr(ctx, "on_unload"):
        def _clear_ctx() -> None:
            global _ACTIVE_CTX
            if _ACTIVE_CTX is ctx:
                _ACTIVE_CTX = None

        ctx.on_unload(_clear_ctx)

    ctx.register_system_prompt_section(
        "repoql",
        _render_orientation,
        position="after_memory",
        max_chars=_PROMPT_SECTION_MAX_CHARS,
    )
    ctx.register_middleware("tool_request", _inject_workspace_middleware)
    if hasattr(ctx, "register_session_env"):
        ctx.register_session_env(["REPOQL_CWD"], _resolve_session_env)
    ctx.register_hook("transform_tool_result", _transform_tool_result)
    ctx.register_hook("on_session_end", _on_session_cleanup)
    ctx.register_hook("on_session_delete", _on_session_cleanup)
    ctx.register_command(
        "repoql",
        _handle_repoql_command,
        description="Show RepoQL host status (or `/repoql uplinks`)",
        args_hint="[status|uplinks]",
        busy_policy="dispatch",
    )
    _register_bundled_skills(ctx)
