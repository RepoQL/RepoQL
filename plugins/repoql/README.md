# RepoQL Plugin for Claude Code

Queryable code intelligence — explore a codebase's structure without reading every file.

RepoQL indexes your repository into a graph database so Claude can feel the shape of a thousand files without opening one: headlines say what each file does, structure shows every signature, semantic search ranks by meaning, and the graph answers what-calls-what. Fewer tokens spent, faster answers, nothing missed.

## Installation

```
/plugin marketplace add RepoQL/RepoQL
/plugin install repoql@repoql-plugins
```

The plugin never downloads or installs anything. It runs the `rql` binary, which you install once, yourself or by asking Claude to. By downloading and using RepoQL, you agree to the [Customer Terms and Software Licence](https://repoql.com/terms/2026-09-11/).

```bash
brew install repoql/tap/rql                                             # Homebrew (macOS / Linux)
curl -fsSL https://downloads.repoql.ai/latest/install-rql.sh | bash      # macOS / Linux
```
```powershell
irm https://downloads.repoql.ai/latest/install-rql.ps1 | iex             # Windows
```

That is one canonical binary that `rql update` and every other agent harness share; the plugin never keeps a private copy.

The plugin starts its MCP server through a small launcher (`scripts/rql-mcp`) that looks for `rql` in its canonical install directory — `~/.local/bin` on macOS/Linux, `%LOCALAPPDATA%\rql` on Windows — so the server does not depend on the PATH Claude Code was launched with.

If you install the plugin before `rql`:

- The session start hook tells you, in one line, that `rql` is missing and how to install it. It tells Claude the same, and that it must ask you before installing.
- **macOS/Linux** — the `repoql` server still connects, with no tools and instructions that say how to install `rql`. When `rql` appears, the server hands over to it, and in an interactive session its tools appear in that same session.
- **Windows** — the launcher exits with the install command. After installing, reconnect `repoql` from `/mcp`, or start a new session.

There is no separate index step — the host indexes a repository automatically the first time it runs there, and watches for changes after.

## Prerequisites

1. **Claude Code 2.0+**
2. Nothing else for the hooks: they run under bash on macOS and Linux, and on Windows under Git Bash when it is installed or Windows PowerShell when it is not.

## What you get

### Tools (MCP)

| Tool | What it does |
|------|--------------|
| `explore` | The landscape, ranked by meaning — give it `uriGlob`, `keywords`, and a `question`. Start here. |
| `read` | Exactly the slice you need — `=> structure` for signatures, `=> tree: headlines` for an overview, `#symbol=` / `#line=` for precision. |
| `query` | SQL over the graph, git, and parsed data. |
| `explain` | A synthesized, cited answer drawn from source. |
| `import` / `unimport` | Pull external repos into the graph (`github://owner/repo`). |
| `execute` | JavaScript in a sandboxed WASM environment. |
| `command` | Diagnostics, auth, config. |
| `capture_concept` | Write an invariant into the repository's permanent memory. |

### Skills

Auto-activating, for RepoQL itself: **effective-repoql**, **monitoring-repoql**, **troubleshooting-repoql**, **using-uplinks**, **writing-connectors**, **installing-connectors**, and **statusline-builder**.

For the work you use it on: **research**, **findings**, **effective-markdown**, **north-star**, **flow**, **system-design**, **plan**, **odad**, **mermaid-diagrams**, and **skill-builder**.

### Agents

- **dora-the-codebase-explorer** — a deep codebase-investigation agent that drives RepoQL in its own context.
- **researcher** — gathers evidence on one direction for the research skill and returns findings with a source beside each claim.

### Hooks

- **SessionStart** — when `rql` is missing, says how to install it (see Installation). Otherwise injects a deliberately small orientation: the mounted `github://` repos (directly usable), accessible uplink names, and a pointer to the `concept://` invariants. Repo structure and docs are large and re-derivable, so the agent pulls them on demand (`read` / `explore`) rather than paying for them every session.
- **PreToolUse (Write/Edit)** — surfaces the `concept://` invariants relevant to the file being edited, once per session, as extra context just before the write.
- **PostToolUse (Read/Grep/Bash)** — surfaces the `concept://` invariants governing the files a call touched, so they arrive while the agent is still reading and not when it starts to write. RepoQL finds the files a shell command names, whatever the command. Each concept is shown once per session, shared with the write hook. Needs an `rql` newer than 2.0.3; an older one leaves this hook silent.
- **PostToolUse (reads)** — defines known terms and aliases from returned text after native `Read`/`read_file` and RepoQL MCP `read` calls. Each definition appears once per session in the serving host; a host restart resets that memory. Scope comes from the read target.
- **PostToolUse (edits)** — records which git worktree the session edits, in the background, so an edit is never slowed or blocked.
- **PostToolUse (RepoQL calls)** — tells the agent when RepoQL answered from a different git worktree than the one it is editing, so it does not trust a stale tree.
- **PreToolUse and PostToolUse (Bash `git worktree add`)** — tells the agent that created a git worktree the RepoQL address the host mounted it under. A Bash command without `worktree add` in it starts no `rql` process.
- **SubagentStart** — tells a subagent that starts in a sibling git worktree the RepoQL address of that worktree, before its first prompt.
- The worktree creation and subagent notices need an `rql` with `rql worktree check --command` and `--subagent`; an older one prints nothing and the call continues.
- **RepoQL status** shows activity, sign-in, responding uplinks and a **Dashboard** button in a single row above the prompt. Desktop and VS Code keep the dashboard eye. During indexing and imports a progress ring shows how far along the work is.
  - Select the uplink count or use `/repoql-status` to refresh and see which uplinks answered. `Uplinks…` means a check is in progress. `⚠ 1/2 uplinks` means only one answered. `Uplinks ?` means the list could not be verified. The local engine works when you are signed out.
  - **Credits** appears for a personal login when the CLI and portal support account usage. Individual and Pro show the percentage of bucket capacity left, capped at 100%. Click to see the balance and any unspent starting credits. Enterprise shows your reported credits spent today across workspaces, in UTC. Click the figure for a breakdown by service. Daily totals update hourly. The mod checks on activity at most every 15 minutes and fetches pool details on demand.
  - **Dashboard** opens the running host in a browser. If no host is running, the first local RepoQL call will start it.
  - A finished group of only RepoQL lookups can show one compact result, such as a caller in another repository or incomplete coverage. **Show calls** unfolds the original rows. Mixed, active, failed and expanded groups stay as Claude draws them.
  - The display leaves model inputs and results alone. Turn it off with **Show RepoQL host state** in the plugin settings.

The three example states below use the desktop eye and progress ring. The account can be signed out while the local index stays ready.

![RepoQL status in three states](docs/glance.png)

The credit button opens a separate pane. These examples show a Pro pool and Enterprise spend.

![Credit balances and personal daily usage](docs/usage.png)

A folded group can surface a reference in a different repository. Here the worker is in an example repository.

![A worker references Refresh](docs/folded.png)

Vocabulary hints require a host and CLI with `rql vocabulary hints` support. Each read can add up to five complete definitions within 2,000 characters. The hook considers the first 65,536 Unicode characters of text, skips errors and image-only results, and does not parse shell reads such as `cat` or `sed`. An older CLI reports a diagnostic and the read continues.

## What it runs, and what leaves your machine

### What the plugin runs

- **The MCP launcher** (`scripts/rql-mcp`, or `scripts/rql-mcp.cmd` on Windows) runs `rql mcp` from `~/.local/bin` or `%LOCALAPPDATA%\rql`. It never downloads or installs anything.
- **The hooks** are shell scripts (PowerShell on Windows without Git Bash) that call the local `rql` binary and nothing else. The session-start hook runs `rql uplinks` to list the uplinks your account can reach; when you are signed in, `rql` answers that by contacting RepoQL's account service.
- **The host display** reads the local `rql monitor` stream and `rql host status --json`. If there is no host, `rql account whoami --json` checks your credentials with RepoQL. Uplink checks use `rql uplinks` and `rql query --uplink` to contact RepoQL’s account and uplink services. For a personal login, `rql account usage --json` reads your credit totals from the portal. No code or prompts are sent for this check. Only the button runs `rql dashboard`. Folded rows use results already in the conversation.

### What leaves your machine

RepoQL indexes, parses and queries your code on your machine. What can leave it depends on whether you sign in to a RepoQL account.

| When | Destination | What is sent | How to stop it |
|---|---|---|---|
| Installing `rql` (once, when you or Claude run the installer) | `downloads.repoql.ai` | Download requests for the installer and the binary | Don't run the installer |
| Always, signed in or not | `downloads.repoql.ai` | A request for the latest release pointer. A newer release is downloaded and applied after its signature and SHA-256 are verified. | Set `update.check` or `update.apply` to `false` in your user configuration (see `help:///commands/update.md`) |
| Signed in | `api.repoql.ai` | The text RepoQL embeds, reranks or explains: summaries and chunks of the files it indexes, and your queries | Stay signed out. Embeddings are then computed locally, and reranking and cloud explain are off. |
| Signed in | `api.repoql.ai` | One usage record per tool call: the tool, its outcome, timings, its parameter values as you typed them, the `rql` version, OS, architecture and a random installation ID. No file content. | `DO_NOT_TRACK=1`, or set `telemetry.enabled` to `false`. Set `telemetry.params` to `false` to keep the names and outcomes but drop the values. |
| Signed in with a personal login, while you work in Claude Code | `portal.repoql.ai` | An authenticated request for your credit balance and today's usage total, at most every 15 minutes. Opening the Credits pane also asks for today's usage by service. No code, prompts or queries. | Stay signed out |
| Signed in, when no RepoQL host is running | RepoQL's account service | A request that checks the sign-in stored on your machine, on activity about every 5 minutes and when you open the status pane. No code, prompts or queries. | Stay signed out |
| When you run `rql feedback` | `api.repoql.ai` | Your message and host diagnostics, including the workspace path | Don't run it |
| When you import or connect a source | The source you name, such as GitHub or an S3 bucket | Requests to read that source | Don't import it |
| When you use an uplink | `mcp.repoql.com` and `portal.repoql.ai` | The tool calls you route to that uplink | Don't name an uplink |

Your signed-in account is the consent boundary: a signed-out host sends no usage records and no code. The full field list is in RepoQL's embedded documentation at `help:///hosting/telemetry.md`. See also [Your data](https://repoql.com/docs/your-data/), the [privacy policy](https://repoql.com/privacy/) and the [subprocessors](https://repoql.com/subprocessors/).

## How to use it

### Explore before read

```
# Wrong: guess a path and read blindly
read("file:///src/**/*Auth*.cs", 5000)

# Right: explore finds, read fetches just the slice
explore(uriGlob="file:///src/**", keywords="authentication", question="where is the JWT signature verified?")
read("file:///src/Auth.cs#symbol=ValidateToken => content", 800)
```

### Query a shared uplink

Ask “Use our team uplink to find the service that owns authentication” or “Help set up an uplink on AWS.” The `using-uplinks` skill ships its full guidance in the plugin. That guidance covers discovering shared indexes, keeping remote reads on the chosen host, and setting up an uplink.

### SQL for computation

```sql
-- File-type distribution
SELECT mime, COUNT(*) AS files FROM Files GROUP BY mime ORDER BY files DESC;

-- Largest files by token count
SELECT name, token_count FROM Files ORDER BY token_count DESC LIMIT 10;
```

Views: `Files`, `Functions`, `Types`, `Filesystems`, `Annotations`. Underlying tables: `node`, `artifact`, `edge`, `embeddings`.

## Troubleshooting

- **Check status** — `rql diagnostics`
- **Embedded docs are queryable** — RepoQL ships its own documentation under `help://`:
  ```
  explore(uriGlob="help://**", keywords="your topic", question="how do I ...?")
  ```
- **Deeper help** — the `troubleshooting-repoql` skill walks through host and index problems.

## License

MIT — see [LICENSE](LICENSE). Copyright Clanker Gear Limited.
