# RepoQL plugin for Hermes Agent

The companion plugin for [Hermes Agent](https://github.com/NousResearch/hermes-agent) that turns a RepoQL MCP connection into a first-class workspace integration.

## What it provides

- **Frozen session orientation** (`register_system_prompt_section`) — injects RepoQL's workflow, URI grammar, active workspace, imported repositories, uplinks, and `.repoql/concepts/README.md` once per session without invalidating prompt caches (compensating for Hermes discarding MCP `InitializeResult.instructions`).
- **Automatic workspace binding** (`tool_request` middleware + `register_session_env`) — injects `workspace` on `mcp__repoql__*` calls and `REPOQL_CWD` into every `terminal` / `execute_code` subprocess using Hermes's task-local `session_cwd()`, preventing shared gateway sessions from targeting `~/.hermes/hermes-agent`.
- **Repository memory hooks** (`transform_tool_result`) — surfaces vocabulary hints after file reads and concept reminders after file edits, using the local `rql` host's own once-per-session matching.
- **Closed-loop background capture** (`post_llm_call` + `ctx.side_question` + `ctx.post_card`, opt-in) — follows Hermes's learning cadence (`review_signals`) to spot hard-won concepts or domain terms on the warm prompt cache and post a quiet card offering to save them into `concept:///` or `vocabulary:///`.
- **Bundled skills** (`register_skill`) — registers RepoQL's 16 skills read-only under the `repoql:` namespace without copying files into your skills directory.
- **In-session commands** — `/repoql` (status), `/repoql uplinks`, `/repoql review`, `/repoql pending`, `/repoql save <id>`, and `/repoql dismiss <id|all>`.

The plugin uses Python's standard library only (zero external dependencies). Core features work with zero extra permissions; closed-loop background capture is capability-gated (`llm.side_question` + `conversation.cards`) and stays off until granted interactively:

```bash
hermes plugins enable repoql
```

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
