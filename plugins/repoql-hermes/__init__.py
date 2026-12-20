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
import contextvars
import json
import logging
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import threading
import time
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
_CAPTURE_MAX_PENDING = 10
_CAPTURE_TIMEOUT_S = 20.0
_CAPTURE_DEFAULT_COOLDOWN_S = 120.0
_CAPTURE_STATE_KEY = "pending_captures"
_VALID_CONCEPT_CATEGORIES = frozenset({"rule", "knowledge", "wisdom", "shape", "principle"})

_CAPTURE_REVIEW_PROMPT = """\
Review the session above for durable repository memory worth checking into RepoQL.
Apply a HIGH bar — most turns produce NOTHING worth saving. Propose an item ONLY if this session uncovered:
1. A non-obvious, hard-won invariant, gotcha, or architectural rule (`kind: "concept"`) that future agents would trip over without being told, OR
2. A repository-specific domain term whose local name differs from standard outside words (`kind: "vocabulary"`).

Do NOT propose trivial facts, one-off task status, or anything obvious from reading one file.
Respond with strict JSON only (no prose):
{
  "proposals": [
    {
      "kind": "concept",
      "name": "ShortPascalCaseName",
      "category": "rule | wisdom | shape | knowledge | principle",
      "invariant": "One timeless sentence without 'and'/'or'.",
      "why": "Concrete mechanism, stakes, and evidence from this session.",
      "tags": ["tag1", "tag2"],
      "relevance": "src/path/** (omit for principle)",
      "subcategory": "optional-lowercase-folder"
    },
    {
      "kind": "vocabulary",
      "term": "ExactRepoTerm",
      "meaning": "One judgeable sentence explaining the term.",
      "aliases": ["outside word 1", "outside word 2"],
      "uri_glob": "optional file:///src/**",
      "domain": "optional-lowercase-domain"
    }
  ]
}
Return {"proposals": []} if nothing meets this bar. At most 2 proposals."""

_MCP_REPOQL_PREFIX = "mcp__repoql__"
_READ_TOOL_NAMES = frozenset({"read_file", "mcp__repoql__read"})
_WRITE_TOOL_NAMES = frozenset({"write_file", "patch"})

_CONCEPT_INDEX_CANDIDATES = (".repoql/concepts/readme.md", ".repoql/concepts/README.md")

_LISTING_SQL = (
    "WITH repos AS (SELECT CASE WHEN kind = 'workspace' THEN 'workspace' ELSE 'import' END AS section, CASE "
    "WHEN kind NOT IN ('workspace', 'import') THEN kind END AS label, scheme, universal_concept, COLUMNS(c "
    "-> c IN ('uri', 'source_uri')) AS uri, concat_ws('/', scheme, nullif(authority, ''), "
    "nullif(trim(path_prefix, '/'), '')) AS memory FROM (SELECT * FROM Filesystems UNION ALL BY NAME SELECT "
    "CAST(NULL AS VARCHAR) AS universal_concept WHERE FALSE) mounts WHERE scheme NOT IN ('file', 'help', "
    "'concept', 'vocabulary', 'worktree') AND coalesce(kind, '') NOT IN ('primary', 'worktree')), memory AS "
    "(SELECT uri FROM Files WHERE (uri LIKE 'concept:///%' AND extension = '.md' AND lower(name) <> "
    "'readme.md') OR uri LIKE 'vocabulary:///%'), counts AS (SELECT r.section, r.label, r.uri, r.scheme, "
    "r.universal_concept, count(m.uri) FILTER (WHERE starts_with(m.uri, 'concept:///' || r.memory || '/')) "
    "AS concepts, count(m.uri) FILTER (WHERE starts_with(m.uri, 'vocabulary:///' || r.memory || '/')) AS "
    "words FROM repos r LEFT JOIN memory m ON starts_with(m.uri, 'concept:///' || r.memory || '/') OR "
    "starts_with(m.uri, 'vocabulary:///' || r.memory || '/') GROUP BY r.section, r.label, r.uri, r.scheme, "
    "r.universal_concept) SELECT section AS kind, uri || coalesce(' (' || nullif(concat_ws(', ', label, CASE "
    "WHEN concepts > 0 THEN concepts || ' concept' || CASE WHEN concepts = 1 THEN '' ELSE 's' END END, CASE "
    "WHEN words > 0 THEN words || ' vocab word' || CASE WHEN words = 1 THEN '' ELSE 's' END END), '') || "
    "')', '') || CASE WHEN label = 'connector' AND universal_concept IS NOT NULL AND row_number() OVER "
    "(PARTITION BY scheme, label ORDER BY uri) = 1 THEN ' - ' || universal_concept ELSE '' END AS line FROM "
    "counts ORDER BY section, uri"
)

# Every mounted source, without kinds or counts. It names neither kind nor universal_concept, so a host
# that rejects the listing, or is too busy to answer it in time, still answers this.
_ROSTER_SQL = (
    "SELECT 'import' AS kind, uri AS line FROM (SELECT scheme, COLUMNS(c -> c IN ('uri', 'source_uri')) AS uri FROM Filesystems)"
    " WHERE scheme NOT IN ('file', 'help', 'concept', 'vocabulary', 'worktree') ORDER BY uri"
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
_SESSION_HOST_SWITCHES: OrderedDict[str, str] = OrderedDict()
_CAPTURE_LAST_REVIEW: OrderedDict[str, float] = OrderedDict()
_CAPTURE_IN_FLIGHT: set[str] = set()
_CAPTURE_FALLBACK_PENDING: list[dict[str, Any]] = []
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


def _track_session(table: OrderedDict[str, Any], session_id: str, value: Any) -> None:
    """Record per-session state, dropping the oldest sessions past the cap. Caller holds ``_SESSION_LOCK``.

    Session state lasts until Hermes says the session is gone, which a crashed process never says.
    """
    table[session_id] = value
    table.move_to_end(session_id)
    while len(table) > _MAX_TRACKED_SESSIONS:
        table.popitem(last=False)


def _remember_session_workspace(session_id: str, workspace: str) -> None:
    if not session_id or not workspace:
        return
    with _SESSION_LOCK:
        _track_session(_SESSION_WORKSPACES, session_id, workspace)


def _get_session_workspace(session_id: Optional[str]) -> Optional[str]:
    if not session_id:
        return None
    with _SESSION_LOCK:
        return _SESSION_WORKSPACES.get(session_id)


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


def _query_mounts(rql: str, workspace: str) -> tuple[list[str], list[str], str]:
    """Query the already-running host for workspace repos and imports (never launches a host).

    The last value says how far the answer goes: ``counted`` for the full listing, ``roster`` when only
    the bare list of sources answered, ``absent`` when rql found no host, ``silent`` when neither answered.
    """
    for sql, answer in ((_LISTING_SQL, "counted"), (_ROSTER_SQL, "roster")):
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
            return workspace_repos, imports, answer
        # rql says this only when its probe finds no host listening, so a busy host is never called absent.
        if proc is not None and "No host is running" in (proc.stderr or ""):
            return [], [], "absent"
    return [], [], "silent"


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
            workspace_repos, imports, answer = _query_mounts(rql, workspace)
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
                if answer == "roster":
                    lines += (
                        "\n(Kinds and concept and vocab word counts are missing: "
                        "the RepoQL host did not answer the full listing.)"
                    )
                sections.append("## Imported Repositories\n" + lines)
            elif answer == "absent":
                sections.append(
                    "## Imported Repositories\n"
                    "(not checked — host not running yet; starts automatically on the first RepoQL call)"
                )
            elif answer == "silent":
                sections.append(
                    "## Imported Repositories\n"
                    "(not listed — the RepoQL host did not answer the listing. This orientation names no "
                    "imports, though there may be some: query Filesystems for them.)"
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


def _host_switch_directory(args: Mapping[str, Any]) -> Optional[str]:
    """The directory a ``host switch`` command selects, when it names one existing absolute directory."""
    try:
        argv = shlex.split(str(args.get("command") or ""))[2:]
    except ValueError:
        return None
    if len(argv) == 2 and argv[0] == "--path":
        argv = argv[1:]
    if len(argv) != 1 or not os.path.isabs(argv[0]) or not os.path.isdir(argv[0]):
        return None
    return argv[0]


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
    """Bind ``mcp__repoql__*`` calls to the session's live workspace when not explicitly overridden.

    rql keeps one selected workspace per MCP process, and Hermes sessions can share that process. So a
    ``host switch`` is remembered for its session and passed on that session's later calls, in place of
    the session cwd.
    """
    if not tool_name.startswith(_MCP_REPOQL_PREFIX) or not isinstance(args, dict):
        return None
    if isinstance(args.get("workspace"), str) and args["workspace"].strip():
        return None
    if isinstance(args.get("uplink"), str) and args["uplink"].strip():
        return None
    if _is_host_switch_command(tool_name, args):
        # Passed through untouched: rql refuses a directory given both ways.
        switched = _host_switch_directory(args)
        if session_id and switched:
            with _SESSION_LOCK:
                _track_session(_SESSION_HOST_SWITCHES, session_id, switched)
        return None

    with _SESSION_LOCK:
        workspace = _SESSION_HOST_SWITCHES.get(session_id) if session_id else None
    workspace = workspace or _resolve_active_workspace(session_id, cwd)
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


def _on_session_cleanup(
    *, session_id: Optional[str] = None, deleted_ids: Optional[list[str]] = None, **_kwargs: Any
) -> None:
    """Drop a session's state once Hermes says the session is gone.

    Registered for ``on_session_finalize`` and ``on_session_delete`` only. ``on_session_end`` is no
    session end: Hermes fires it when each turn finishes.
    """
    gone = {sid for sid in (session_id, *(deleted_ids or ())) if isinstance(sid, str) and sid}
    with _SESSION_LOCK:
        for sid in gone:
            _SESSION_WORKSPACES.pop(sid, None)
            _SESSION_HOST_SWITCHES.pop(sid, None)
            _CAPTURE_LAST_REVIEW.pop(sid, None)
            _CAPTURE_IN_FLIGHT.discard(sid)


# ── Closed-loop background concept & vocabulary capture ──────────────────────


def _ctx_has_capability(ctx: Any, capability: str) -> bool:
    probe = getattr(ctx, "has_capability", None)
    if not callable(probe):
        return False
    try:
        return bool(probe(capability))
    except Exception:
        return False


def _ctx_get_config(ctx: Any, key: str, default: Any = None) -> Any:
    getter = getattr(ctx, "get_config", None)
    if not callable(getter):
        return default
    try:
        value = getter(key, default)
        return default if value is None else value
    except Exception:
        return default


def _load_pending_captures(ctx: Any) -> list[dict[str, Any]]:
    state = getattr(ctx, "state", None)
    if state is not None and callable(getattr(state, "get", None)):
        try:
            raw = state.get(_CAPTURE_STATE_KEY, [])
            if isinstance(raw, list):
                return [dict(item) for item in raw if isinstance(item, dict)]
        except Exception:
            pass
    with _SESSION_LOCK:
        return [dict(item) for item in _CAPTURE_FALLBACK_PENDING]


def _save_pending_captures(ctx: Any, items: list[dict[str, Any]]) -> None:
    bounded = items[-_CAPTURE_MAX_PENDING:]
    state = getattr(ctx, "state", None)
    if state is not None and callable(getattr(state, "set", None)):
        try:
            state.set(_CAPTURE_STATE_KEY, bounded)
            return
        except Exception:
            pass
    with _SESSION_LOCK:
        _CAPTURE_FALLBACK_PENDING[:] = bounded


def _existing_concept_names(workspace: str) -> set[str]:
    concepts_dir = Path(workspace) / ".repoql" / "concepts"
    if not concepts_dir.is_dir():
        return set()
    names: set[str] = set()
    try:
        for md in concepts_dir.rglob("*.md"):
            stem = md.stem.strip().lower()
            if stem and stem != "readme":
                names.add(stem)
    except OSError:
        pass
    return names


def _parse_capture_proposals(raw_text: str) -> list[dict[str, Any]]:
    """Extract and validate structured concept/vocabulary proposals from an LLM reply."""
    text = (raw_text or "").strip()
    if not text:
        return []
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fence:
        text = fence.group(1)
    else:
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            text = text[start : end + 1]
    try:
        payload = json.loads(text)
    except (TypeError, ValueError):
        return []
    if not isinstance(payload, dict) or not isinstance(payload.get("proposals"), list):
        return []

    proposals: list[dict[str, Any]] = []
    for raw in payload["proposals"][:2]:
        if not isinstance(raw, dict):
            continue
        kind = str(raw.get("kind") or "").strip().lower()
        if kind == "concept":
            name = re.sub(r"[^A-Za-z0-9]", "", str(raw.get("name") or "").strip())
            category = str(raw.get("category") or "rule").strip().lower()
            if category not in _VALID_CONCEPT_CATEGORIES:
                category = "rule"
            invariant = " ".join(str(raw.get("invariant") or "").split())
            why = " ".join(str(raw.get("why") or "").split())
            if not name or not invariant:
                continue
            raw_tags = raw.get("tags")
            if isinstance(raw_tags, list):
                tags = [str(t).strip().lower() for t in raw_tags if str(t).strip()]
            elif isinstance(raw_tags, str):
                tags = [t.strip().lower() for t in raw_tags.split(",") if t.strip()]
            else:
                tags = []
            if not tags:
                tags = [category, name.lower()]
            relevance = str(raw.get("relevance") or "").strip()
            if category == "principle":
                relevance = ""
            elif not relevance:
                relevance = "file:///**"
            subcategory = re.sub(r"[^a-z0-9_-]", "", str(raw.get("subcategory") or "").strip().lower())
            verification = str(raw.get("verification") or "").strip()
            if category in ("principle", "wisdom"):
                verification = ""
            elif category == "knowledge" and not verification:
                category = "rule"
            proposals.append({
                "kind": "concept",
                "name": name,
                "category": category,
                "invariant": invariant,
                "why": why,
                "tags": tags[:6],
                "relevance": relevance,
                "subcategory": subcategory,
                "verification": verification,
            })
        elif kind == "vocabulary":
            term = str(raw.get("term") or "").strip()
            meaning = " ".join(str(raw.get("meaning") or "").split())
            if not term or not meaning or not any(ch.isalnum() for ch in term):
                continue
            raw_aliases = raw.get("aliases")
            if isinstance(raw_aliases, list):
                aliases = [str(a).strip() for a in raw_aliases if str(a).strip()]
            elif isinstance(raw_aliases, str):
                aliases = [a.strip() for a in raw_aliases.split(";") if a.strip()]
            else:
                aliases = []
            uri_glob = str(raw.get("uri_glob") or "").strip()
            domain = re.sub(r"[^a-z0-9_-]", "", str(raw.get("domain") or "").strip().lower())
            proposals.append({
                "kind": "vocabulary",
                "term": term,
                "meaning": meaning,
                "aliases": aliases[:6],
                "uri_glob": uri_glob,
                "domain": domain,
            })
    return proposals


def _proposal_dedupe_key(item: Mapping[str, Any]) -> str:
    kind = str(item.get("kind") or "")
    if kind == "concept":
        return f"concept:{str(item.get('name') or '').strip().lower()}"
    return f"vocabulary:{str(item.get('term') or '').strip().lower()}"


def _next_proposal_id(existing: list[dict[str, Any]], kind: str) -> str:
    prefix = "c" if kind == "concept" else "v"
    used = {str(item.get("id") or "") for item in existing}
    n = 1
    while f"{prefix}{n}" in used:
        n += 1
    return f"{prefix}{n}"


def _format_capture_card(items: list[dict[str, Any]]) -> str:
    header = (
        "RepoQL noticed a potential repository memory item from this session:"
        if len(items) == 1
        else f"RepoQL noticed {len(items)} potential repository memory items from this session:"
    )
    lines = [header]
    for item in items:
        pid = item["id"]
        if item["kind"] == "concept":
            cat = item["category"]
            sub = f"{item['subcategory']}/" if item.get("subcategory") else ""
            lines.append(f"[{pid}] {cat}/{sub}{item['name']} — {item['invariant']}")
            if item.get("why"):
                why = item["why"]
                if len(why) > 220:
                    why = why[:217].rstrip() + "..."
                lines.append(f"  Why: {why}")
        else:
            lines.append(f"[{pid}] vocabulary:{item['term']} — {item['meaning']}")
            if item.get("aliases"):
                lines.append(f"  Aliases: {', '.join(item['aliases'])}")
    ids_hint = items[0]["id"] if len(items) == 1 else "<id>"
    lines.append(f"Save: /repoql save {ids_hint} · Inspect: /repoql pending · Dismiss: /repoql dismiss {ids_hint}")
    return "\n".join(lines)[:1950]


def _run_capture_review(ctx: Any, token: str, workspace: str, *, session_id: str = "", post_card: bool = True) -> list[dict[str, Any]]:
    """Ask the warm session for durable concepts/vocabulary, store new proposals, and optionally post a card."""
    try:
        answer = ctx.side_question(token, _CAPTURE_REVIEW_PROMPT, timeout=_CAPTURE_TIMEOUT_S)
    except Exception as exc:
        logger.debug("RepoQL side_question capture failed: %s", exc)
        return []
    finally:
        if session_id:
            with _SESSION_LOCK:
                _CAPTURE_IN_FLIGHT.discard(session_id)

    if not isinstance(answer, str) or not answer.strip():
        return []

    parsed = _parse_capture_proposals(answer)
    if not parsed:
        return []

    existing = _load_pending_captures(ctx)
    existing_keys = {_proposal_dedupe_key(item) for item in existing}
    existing_concepts = _existing_concept_names(workspace)

    added: list[dict[str, Any]] = []
    for item in parsed:
        if item["kind"] == "concept" and item["name"].lower() in existing_concepts:
            continue
        key = _proposal_dedupe_key(item)
        if key in existing_keys:
            continue
        entry = dict(item)
        entry["id"] = _next_proposal_id(existing + added, item["kind"])
        entry["workspace"] = workspace
        added.append(entry)
        existing_keys.add(key)

    if not added:
        return []

    _save_pending_captures(ctx, existing + added)

    if post_card and _ctx_has_capability(ctx, "conversation.cards"):
        card_id = f"repoql-capture-{added[0]['id']}"
        try:
            ctx.post_card({"id": card_id, "text": _format_capture_card(added)})
        except Exception as exc:
            # Degrade cleanly under plugins.isolation: host (PluginHostUnsupported) or non-gateway CLI.
            logger.debug("RepoQL post_card skipped: %s", exc)

    return added


def _should_trigger_capture(ctx: Any, session_id: str, review_signals: Optional[Mapping[str, Any]]) -> bool:
    if not _ctx_get_config(ctx, "auto_capture", True):
        return False
    cadence = str(_ctx_get_config(ctx, "capture_cadence", "review_signals") or "review_signals").strip().lower()
    if cadence == "off":
        return False
    if cadence != "every_turn":
        signals = review_signals if isinstance(review_signals, Mapping) else {}
        if not (signals.get("skill_review_due") or signals.get("memory_review_due")):
            return False

    try:
        cooldown = float(_ctx_get_config(ctx, "min_seconds_between_reviews", _CAPTURE_DEFAULT_COOLDOWN_S))
    except (TypeError, ValueError):
        cooldown = _CAPTURE_DEFAULT_COOLDOWN_S

    now = time.monotonic()
    with _SESSION_LOCK:
        if session_id in _CAPTURE_IN_FLIGHT:
            return False
        last = _CAPTURE_LAST_REVIEW.get(session_id)
        if last is not None and cooldown > 0 and (now - last) < cooldown:
            return False
        _track_session(_CAPTURE_LAST_REVIEW, session_id, now)
        _CAPTURE_IN_FLIGHT.add(session_id)
    return True


def _on_post_llm_call(
    *,
    session_id: Optional[str] = None,
    side_question_token: Optional[str] = None,
    review_signals: Optional[Mapping[str, Any]] = None,
    **_kwargs: Any,
) -> None:
    """After a substantial turn ends, spawn a warm-cache background check for concepts/vocabulary."""
    ctx = _ACTIVE_CTX
    if ctx is None or not side_question_token or not session_id:
        return
    if not _ctx_has_capability(ctx, "llm.side_question"):
        return

    workspace = _resolve_active_workspace(session_id)
    if not workspace:
        return
    if not _should_trigger_capture(ctx, session_id, review_signals):
        return

    # Copy the turn's contextvars so ctx.post_card() in the worker resolves the bound session_key.
    copied_ctx = contextvars.copy_context()
    threading.Thread(
        target=copied_ctx.run,
        args=(_run_capture_review, ctx, side_question_token, workspace),
        kwargs={"session_id": session_id, "post_card": True},
        daemon=True,
    ).start()


def _commit_proposal(rql: str, item: Mapping[str, Any]) -> tuple[bool, str]:
    """Persist one pending concept or vocabulary proposal via ``rql``."""
    workspace = str(item.get("workspace") or "") or None
    if item.get("kind") == "concept":
        cmd = [
            "concept",
            "add",
            str(item["name"]),
            str(item["category"]),
            str(item["invariant"]),
            "--tags",
            ",".join(item.get("tags") or [str(item["category"])]),
        ]
        if item.get("relevance") and item.get("category") != "principle":
            cmd.extend(["--relevance", str(item["relevance"])])
        if item.get("why"):
            cmd.extend(["--why", str(item["why"])])
        if item.get("subcategory"):
            cmd.extend(["--subcategory", str(item["subcategory"])])
        if item.get("verification") and item.get("category") not in ("principle", "wisdom"):
            cmd.extend(["--verification", str(item["verification"]), "--ttl-days", "90"])
    else:
        cmd = ["vocabulary", "add", str(item["term"]), str(item["meaning"])]
        aliases = item.get("aliases") or []
        if aliases:
            cmd.extend(["--aliases", ";".join(str(a) for a in aliases)])
        if item.get("uri_glob"):
            cmd.extend(["--uri-glob", str(item["uri_glob"])])
        if item.get("domain"):
            cmd.extend(["--domain", str(item["domain"])])

    proc = _run_rql(rql, cmd, cwd=workspace, timeout=15.0)
    if proc is None:
        return False, "Could not run rql (timed out or failed to start)."
    output = (proc.stdout or proc.stderr or "").strip()
    if proc.returncode != 0:
        return False, output or f"rql exited with status {proc.returncode}."
    return True, output or f"Saved {item['id']}."


def _format_pending_list(items: list[dict[str, Any]]) -> str:
    if not items:
        return "No pending RepoQL captures. Run `/repoql review` to scan this session."
    blocks: list[str] = []
    for item in items:
        pid = item.get("id", "?")
        if item.get("kind") == "concept":
            cat = item.get("category", "rule")
            sub = f"{item['subcategory']}/" if item.get("subcategory") else ""
            lines = [f"[{pid}] concept: {cat}/{sub}{item.get('name', '')}"]
            lines.append(f"  Invariant: {item.get('invariant', '')}")
            if item.get("why"):
                lines.append(f"  Why: {item['why']}")
            if item.get("relevance"):
                lines.append(f"  Relevance: {item['relevance']}")
            if item.get("tags"):
                lines.append(f"  Tags: {', '.join(item['tags'])}")
        else:
            lines = [f"[{pid}] vocabulary: {item.get('term', '')}"]
            lines.append(f"  Meaning: {item.get('meaning', '')}")
            if item.get("aliases"):
                lines.append(f"  Aliases: {', '.join(item['aliases'])}")
            if item.get("uri_glob"):
                lines.append(f"  Scope: {item['uri_glob']}")
        blocks.append("\n".join(lines))
    blocks.append("Use `/repoql save <id>` to save or `/repoql dismiss <id|all>` to clear.")
    return "\n\n".join(blocks)


def _handle_repoql_command(
    raw_args: str = "",
    *,
    side_question_token: Optional[str] = None,
    **kwargs: Any,
) -> str:
    """In-session ``/repoql`` command for status, uplinks, and closed-loop memory capture."""
    ctx = _ACTIVE_CTX
    rql = _find_rql()
    session_id = str(kwargs.get("session_id") or "")
    cwd = str(kwargs.get("cwd") or "")
    workspace = _resolve_active_workspace(session_id, cwd)

    parts = raw_args.strip().split()
    sub = parts[0].lower() if parts else "status"
    arg = parts[1] if len(parts) > 1 else ""

    if sub == "pending":
        return _format_pending_list(_load_pending_captures(ctx))

    if sub == "dismiss":
        items = _load_pending_captures(ctx)
        if not items:
            return "No pending RepoQL captures."
        if arg.lower() == "all":
            _save_pending_captures(ctx, [])
            return f"Dismissed {len(items)} pending capture(s)."
        target_id = arg or (items[0]["id"] if len(items) == 1 else "")
        if not target_id:
            return "Specify an id to dismiss (`/repoql dismiss c1` or `/repoql dismiss all`)."
        kept = [item for item in items if str(item.get("id") or "").lower() != target_id.lower()]
        if len(kept) == len(items):
            return f"No pending capture with id `{target_id}`."
        _save_pending_captures(ctx, kept)
        return f"Dismissed `{target_id}`."

    if sub == "save":
        if rql is None:
            return "rql was not found on PATH. Install RepoQL from https://repoql.com/start."
        items = _load_pending_captures(ctx)
        if not items:
            return "No pending RepoQL captures to save. Run `/repoql review` first."
        target_id = arg
        if not target_id:
            if len(items) == 1:
                target_id = str(items[0]["id"])
            elif ctx is not None and callable(getattr(ctx, "ask_choice", None)):
                choices = [
                    f"{it['id']}: {it.get('name') or it.get('term')} — {it.get('invariant') or it.get('meaning')}"
                    for it in items
                ]
                picked = ctx.ask_choice("Select a RepoQL capture to save:", choices)
                if not picked:
                    return "Cancelled."
                target_id = picked.split(":", 1)[0].strip()
            else:
                return "Specify an id to save (`/repoql save c1`). Run `/repoql pending` to list them."
        match = next((it for it in items if str(it.get("id") or "").lower() == target_id.lower()), None)
        if match is None:
            return f"No pending capture with id `{target_id}`."
        ok, detail = _commit_proposal(rql, match)
        if ok:
            kept = [it for it in items if it is not match]
            _save_pending_captures(ctx, kept)
            return f"Saved `{match['id']}` into RepoQL:\n{detail}"
        return f"Could not save `{match['id']}`:\n{detail}"

    if sub == "review":
        if ctx is None or not _ctx_has_capability(ctx, "llm.side_question"):
            return (
                "Background concept capture requires the `llm.side_question` capability. "
                "Grant it interactively with: `hermes plugins enable repoql`"
            )
        if not side_question_token:
            return "No active session turn to review yet. Send a message first, then run `/repoql review`."
        if not workspace:
            return "No active RepoQL workspace detected for this session."
        added = _run_capture_review(ctx, side_question_token, workspace, session_id=session_id, post_card=False)
        if not added:
            return "Reviewed this session — no new concepts or vocabulary terms met the bar."
        return _format_capture_card(added)

    if rql is None:
        return "rql was not found on PATH. Install RepoQL from https://repoql.com/start."

    if sub == "uplinks":
        cmd = ["uplinks"]
    else:
        cmd = ["host", "status"]

    proc = _run_rql(rql, cmd, cwd=workspace, timeout=15.0)
    if proc is None:
        return "Could not run rql (timed out or failed to start)."
    output = (proc.stdout or proc.stderr or "").strip() or f"rql exited with status {proc.returncode}."

    if sub != "uplinks":
        footer: list[str] = []
        pending = _load_pending_captures(ctx)
        if pending:
            footer.append(f"Pending captures: {len(pending)} (`/repoql pending`, `/repoql save <id>`)")
        if ctx is not None and not _ctx_has_capability(ctx, "llm.side_question"):
            footer.append("Auto-capture off: run `hermes plugins enable repoql` to grant `llm.side_question` + `conversation.cards`.")
        if footer:
            output = output + "\n\n" + "\n".join(footer)
    return output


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
    ctx.register_hook("post_llm_call", _on_post_llm_call)
    ctx.register_hook("on_session_finalize", _on_session_cleanup)
    ctx.register_hook("on_session_delete", _on_session_cleanup)
    ctx.register_command(
        "repoql",
        _handle_repoql_command,
        description="RepoQL status, uplinks, and background concept/vocabulary capture",
        args_hint="[status|uplinks|review|pending|save <id>|dismiss <id|all>]",
        busy_policy="dispatch",
    )
    _register_bundled_skills(ctx)
