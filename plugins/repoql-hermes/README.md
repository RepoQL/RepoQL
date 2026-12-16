# RepoQL plugin for Hermes Agent

The companion plugin for [Hermes Agent](https://github.com/NousResearch/hermes-agent) that turns a RepoQL MCP connection into a first-class workspace integration.

## What it provides

- **Frozen session orientation** (`register_system_prompt_section`) — injects RepoQL's workflow, URI grammar, active workspace, imported repositories, uplinks, and `.repoql/concepts/README.md` once per session without invalidating prompt caches (compensating for Hermes discarding MCP `InitializeResult.instructions`).
- **Automatic workspace binding** (`tool_request` middleware) — injects `workspace` on `mcp__repoql__*` calls so a shared gateway, desktop, or ACP MCP server automatically targets each session's live repository while still honoring explicit `workspace`, `uplink`, and `host switch` calls.
- **Repository memory hooks** (`transform_tool_result`) — surfaces vocabulary hints after file reads and concept reminders after file edits, using the local `rql` host's own once-per-session matching.
- **Bundled skills** (`register_skill`) — registers RepoQL's 16 skills read-only under the `repoql:` namespace without copying files into your skills directory.
- **In-session status command** — `/repoql` (and `/repoql uplinks`) checks host status directly from chat.

The plugin uses Python's standard library only (zero external dependencies) and runs in both `in_process` and `plugins.isolation: host` modes.

## Install

Install `rql` from [repoql.com/start](https://repoql.com/start), then wire both the MCP server and this plugin in one command:

```bash
rql install --agent hermes --mcp --extension
```

Or install the plugin directly through Hermes:

```bash
hermes plugins install https://github.com/RepoQL/RepoQL/tree/main/plugins/repoql-hermes --enable
```

Register the MCP server in your Hermes `config.yaml` (or via `hermes config set`):

```bash
hermes config set mcp_servers.repoql '{"command":"rql","args":["mcp"],"supports_parallel_tool_calls":true,"tools":{"resources":false}}'
```

## Uninstall

```bash
rql uninstall --agent hermes --mcp --extension
```

Or directly via Hermes:

```bash
hermes plugins remove repoql
hermes config unset mcp_servers.repoql
```
