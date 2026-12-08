# RepoQL Uplink Plugin for Antigravity

Your organization's shared RepoQL indexes, from one remote connection. Nothing to install on this machine.

An uplink is a RepoQL index your organization hosts. This plugin connects Antigravity to the single Streamable HTTP MCP endpoint that reaches every uplink your account can access, so it can search, read, and compare your team's repositories without cloning them or installing the `rql` binary.

## Which plugin

| You want | Install |
|---|---|
| Code intelligence for the repository you are working in, plus uplinks by name | [RepoQL for Antigravity](../repoql-antigravity/README.md) |
| Only your organization's shared indexes, with no local binary — a locked-down machine, a cloud environment, or repositories you have not cloned | `repoql-uplink` (this plugin) |

Install one. The full [`repoql`](../repoql-antigravity/README.md) plugin already reaches the same uplinks through its local tools.

## Installation

You need a RepoQL account with access to at least one uplink. An organization admin hosts one with `rql uplink`.

### From the Antigravity CLI

```bash
agy plugin install https://github.com/RepoQL/RepoQL/tree/main/plugins/repoql-uplink-antigravity
```

Or from a local checkout of this repository:

```bash
agy plugin install ./plugins/repoql-uplink-antigravity
```

Or copy (don't symlink) `plugins/repoql-uplink-antigravity` into Antigravity's plugin discovery directory:

- **Global (all workspaces):** `~/.gemini/config/plugins/repoql-uplink`
- **Workspace only:** `.agents/plugins/repoql-uplink`

### Sign in

After enabling the plugin, open **Additional Options (...) → MCP Servers** (or the `repoql-uplink` page in **Plugins / Customizations**) and sign in through the browser with your RepoQL account. You choose an organization, and either a default uplink or to let the assistant choose per task.

Ask "Which RepoQL uplinks can I access?" to verify the connection.

### A different endpoint

The plugin connects to `https://mcp.repoql.com/uplink`. If your RepoQL service gave you another shared URL ending in `/uplink`, add it as a Streamable HTTP server in `~/.gemini/config/mcp_config.json` instead of installing this plugin:

```json
{
  "mcpServers": {
    "repoql-uplink": {
      "url": "https://your-service.example/uplink"
    }
  }
}
```

The URL must be a shared connector URL whose path ends in `/uplink`. A URL for one specific uplink is pinned to that uplink and is not what this plugin expects.

## What you get

### Tools (MCP)

| Tool | What it does |
|------|--------------|
| `uplinks` | The uplinks you can reach, which are online, and your sign-in default. |
| `explore` | The landscape, ranked by meaning — give it `uriGlob`, `keywords`, and a `question`. |
| `read` | Exactly the slice you need — `=> structure` for signatures, `#symbol=` / `#line=` for precision. |
| `query` | SQL over the graph, git, and parsed data. |
| `explain` | A synthesized, cited answer drawn from source. |
| `discover_vocabulary` | Your words, translated into the repository's real names. |

Each read tool takes an optional `uplink`. Omit it to use your sign-in default; pass a name to send that one call elsewhere.

The connection is read-only. Importing repositories, capturing concepts, and host administration need the [RepoQL for Antigravity](../repoql-antigravity/README.md) plugin or the uplink's admin connection.

### Always-on rule (`rules/AGENTS.md`)

Teaches Antigravity to start with `uplinks()`, pass `uplink="<name>"` deliberately on follow-up calls, scope by discovered source URIs, and remember that the connection is read-only and does not search local uncommitted files.

### 13 Skills (`skills/`)

Two are written for this connection: **using-uplinks** (choosing a destination and routing each call) and **troubleshooting-repoql** (finding which layer a failure is in — sign-in, access, destination, host, or index — and who owns the fix).

The other 11 are the portable RepoQL skills loaded from the uplink at the version its host runs: **effective-repoql**, **research**, **effective-markdown**, **findings**, **north-star**, **flow**, **system-design**, **plan**, **odad**, **mermaid-diagrams**, and **skill-builder**.

### 2 Subagents (`agents/`)

- **`dora-the-codebase-explorer`** — investigates your team's code through uplinks in its own context, using only this connection's read tools.
- **`researcher`** — evidence-first research subagent for parallel investigation.

### No hooks, no binary

The plugin starts no local process, installs no binaries, and runs no hooks. It only requires access to the remote MCP endpoint.

## What leaves your machine

The plugin is one remote Streamable HTTP MCP connection to `https://mcp.repoql.com/uplink`. Nothing runs locally.

- **Sign-in:** the connection signs in through your browser with OAuth using your RepoQL account. Antigravity stores the resulting token; the plugin holds no credentials of its own.
- **Each tool call:** its parameters — globs, keywords, questions, SQL — go to `mcp.repoql.com`. The service relays the call to the uplink you choose, a RepoQL host that your organization runs, and returns that host's answer to Antigravity.
- **What the answers contain:** code and documents from the repositories that uplink indexes, limited to the uplinks your account can access.

See the [documentation](https://repoql.com/docs/), [Your data](https://repoql.com/docs/your-data/), the [privacy policy](https://repoql.com/privacy/), the [terms of service](https://repoql.com/terms/), and the [subprocessors](https://repoql.com/subprocessors/). For support, open an issue at [RepoQL/RepoQL](https://github.com/RepoQL/RepoQL/issues).

## How to use it

Ask in terms of your team's code:

- "Show me the RepoQL uplinks I can access and help me choose one for this task."
- "Use the platform uplink to explain how authentication works."
- "Compare the retry policies in the platform and billing uplinks, and say which source supports each answer."

The index reflects pushed code. Your uncommitted edits are not in it.

## Troubleshooting

| What you see | What to do |
|---|---|
| The server needs authentication | Open **Additional Options (...) → MCP Servers** (or the `repoql-uplink` plugin page) and sign in through the browser. |
| The server fails to connect | Check the endpoint. If your service uses another shared URL, configure it in `~/.gemini/config/mcp_config.json`. |
| No uplinks, or one is missing | Check the signed-in account and organization, then ask your RepoQL admin about access. |
| An uplink is offline | Ask its operator to restore it. |
| No default was selected | Name the uplink in your request, or sign in again to choose one. |

The `troubleshooting-repoql` skill carries the full diagnostic table for Antigravity.

## License

MIT — see [LICENSE](LICENSE). Copyright Clanker Gear Limited.
