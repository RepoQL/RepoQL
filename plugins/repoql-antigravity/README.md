# RepoQL Plugin for Antigravity

Queryable code intelligence — explore a codebase's structure, symbols, git history, and shared uplinks without reading every file.

RepoQL indexes your repository into a graph database so Antigravity can feel the shape of a thousand files without opening one: headlines say what each file does, structure shows every signature, semantic search ranks by meaning, and the graph answers what-calls-what.

## Installation

By downloading and using RepoQL, you agree to the [Customer Terms and Software Licence](https://repoql.com/terms/2026-09-11/).

From a local checkout of this repository, install with the Antigravity CLI:

```bash
agy plugin install ./plugins/repoql-antigravity
```

Or copy (don't symlink) `plugins/repoql-antigravity` into Antigravity's plugin discovery directory:

- **Global (all workspaces):** `~/.gemini/config/plugins/repoql`
- **Workspace only:** `.agents/plugins/repoql`

If the `rql` host binary is not on your machine yet, the MCP launcher (`scripts/rql-mcp`) and the `SessionStart` hook install it automatically on first run using the standard hosted installer — one canonical binary in `~/.local/bin` on macOS/Linux (or `%LOCALAPPDATA%\rql` on Windows), shared across all agent harnesses and updated via `rql update`. The install log is `~/.local/state/repoql/bootstrap.log`.

Set `REPOQL_NO_BOOTSTRAP=1` to disable automatic installation and install `rql` manually:

```bash
curl -fsSL https://downloads.repoql.ai/latest/install-rql.sh | bash      # macOS / Linux
```
```powershell
irm https://downloads.repoql.ai/latest/install-rql.ps1 | iex             # Windows
```

There is no separate index step — the host indexes a repository the first time it runs there and watches for changes after.

## Prerequisites

- **Antigravity** (App, CLI, IDE, or IDE extension) with plugin support.
- **macOS or Linux** (`bash`, standard POSIX utilities — no `jq` required). On Windows, the plugin scripts require Git Bash on `PATH`.

## What is included

- **MCP Server (`mcp_config.json`)**: Registers `repoql` (namespaced as `repoql_repoql`), launching `scripts/rql-mcp` to locate or bootstrap `rql` and run `rql mcp`.
- **Always-on Rule (`rules/AGENTS.md`)**: Teaches the explore-before-read workflow, URI grammar (`file:///`, `github://`, `help:///`, `concept:///`), SQL/explain/concept tools, and workspace binding for Antigravity's shared global MCP server.
- **16 Skills (`skills/`)**:
  - RepoQL operations: `effective-repoql`, `monitoring-repoql`, `troubleshooting-repoql`, `using-uplinks`, `writing-connectors`, `installing-connectors`
  - Research & design: `research`, `findings`, `north-star`, `flow`, `system-design`, `plan`, `odad`
  - Authoring: `effective-markdown`, `mermaid-diagrams`, `skill-builder`
- **2 Subagents (`agents/`)**:
  - `dora-the-codebase-explorer` — deep codebase investigation with RepoQL
  - `researcher` — evidence-first research subagent
- **Lifecycle Hooks (`hooks.json`)**:
  - `SessionStart`: Bootstraps `rql` if missing, injects mounted workspace and imported repositories, accessible uplinks (via `rql uplinks`), and `.repoql/concepts/README.md` (when not already imported in `AGENTS.md` or `GEMINI.md`).
  - `PostToolUse` (edits) + `PreInvocation`: Records edited git worktrees in the background (`rql worktree track`) and stages relevant `concept://` invariants (`rql concept hints`) to inject on the next model turn without interfering with permission prompts.
  - `PostToolUse` (native `read_file`/`view_file`) + `PreInvocation`: Scans the read file slice (up to 64 KiB) for `rql vocabulary hints` and injects definitions on the next model turn.
  - `PostToolUse` (`run_command` containing `worktree add`) + `PreInvocation`: Injects the RepoQL mount URI for newly created git worktrees.

All hooks fail open: RepoQL being unavailable never blocks a session, read, edit, or command.

## What it runs, and what leaves your machine

- **The MCP launcher** (`scripts/rql-mcp`) runs `rql mcp` from `~/.local/bin` (or `PATH`). When `rql` is missing it runs `scripts/bootstrap-rql.sh`, unless `REPOQL_NO_BOOTSTRAP=1` is set.
- **The bootstrap** downloads `https://downloads.repoql.ai/latest/install-rql.sh` (or `install-rql.ps1` on Windows) and installs the verified `rql` binary into the canonical location.
- **The hooks** are bash scripts that call the local `rql` binary and nothing else. The `SessionStart` hook runs `rql uplinks` to list the uplinks your account can reach; when you are signed in, `rql` answers that by contacting RepoQL's account service.

See the [Claude Code plugin README](../repoql/README.md#what-leaves-your-machine), [Your data](https://repoql.com/docs/your-data/), and the [privacy policy](https://repoql.com/privacy/) for full network and telemetry details.

## Known differences from the Claude Code plugin

- No live UI chrome module (`hooks/display/register.tsx`) or `statusline-builder` skill.
- No `SubagentStart` hook event.
- `SessionStart` runs on new session startup only (not on resume/compact).
- Concept hints and worktree notices are delivered after tool completion on the next model invocation (`PostToolUse` → `PreInvocation` queue) to stay permission-neutral and fail-open.
- Vocabulary hints cover native file reads (`read_file`/`view_file`); RepoQL MCP `read` responses are not exposed on `PostToolUse` stdin.

## License

The plugin integration files are MIT-licensed — see [LICENSE](LICENSE). Copyright Clanker Gear Limited. The separately downloaded `rql` software is provided under the [Customer Terms and Software Licence](https://repoql.com/terms/2026-09-11/).
