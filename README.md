# RepoQL

RepoQL is a local MCP server for codebase indexing and semantic code search. It runs on your machine and works with Claude Code, Codex, Cursor and other coding agents.

Ask **“What happens to a user’s CLI tokens when they sign out?”** In [this example](https://repoql.com/docs/this-code/find-a-behaviour/), the agent learns the project’s names for those tokens and finds the six lines that revoke them.

- [Search across repositories](https://repoql.com/docs/tools/import/) to find code outside the current checkout.
- [Query the code graph with SQL](https://repoql.com/docs/tools/query/) to count symbols and inspect relationships.
- [Keep project rules in Git](https://repoql.com/docs/concepts/) so the next agent sees them when it works on the same code.

The [local engine is free](https://repoql.com/pricing/#free-plan) and works without an account. [Cloud features](https://repoql.com/docs/your-data/) send selected content for processing.

[Compare code search tools on three eShop questions](docs/compare-code-search.md)

[Guide for agents](https://repoql.com/llms.txt) · [Setup instructions for agents](https://repoql.com/start/llms.txt)

[Official website](https://repoql.com) · [Claude Code plugin](plugins/repoql/README.md) · [Antigravity plugin](plugins/repoql-antigravity/README.md) · [Codex plugin](plugins/repoql-codex/README.md) · [Cursor plugin](plugins/repoql-cursor/README.md) · [Uplink plugin](plugins/repoql-uplink/README.md) · [Uplink for ChatGPT](plugins/repoql-uplink-chatgpt/README.md) · [OpenCode plugin](plugins/repoql-opencode/README.md)

## Install

By downloading and using RepoQL, you agree to the [Customer Terms and Software Licence](https://repoql.com/terms/2026-09-11/).

**Antigravity** — install [RepoQL for a local checkout](plugins/repoql-antigravity/README.md) or [RepoQL Uplink for shared remote indexes](plugins/repoql-uplink-antigravity/README.md).

**Codex** — install [RepoQL for a local checkout](plugins/repoql-codex/README.md) or [RepoQL Uplink for shared remote indexes](plugins/repoql-uplink/README.md#codex).

**Cursor** — [install the RepoQL Cursor plugin](plugins/repoql-cursor/README.md).

**OpenCode 2** — `opencode plugin add github:RepoQL/RepoQL`, or see the [OpenCode plugin](plugins/repoql-opencode/README.md).

**Claude Code** — install `rql` (below), then the plugin. The plugin never downloads anything itself; without `rql` it tells Claude how to install it.

```
/plugin marketplace add RepoQL/RepoQL
/plugin install repoql@repoql-plugins
```

Only need your organization's shared indexes, with nothing installed locally? Install the [uplink plugin](plugins/repoql-uplink/README.md) instead:

```
/plugin marketplace add RepoQL/RepoQL
/plugin install repoql-uplink@repoql-plugins
```

**Any other agent, or standalone:**

**Homebrew (macOS / Linux)**

```sh
brew install repoql/tap/rql
```

**macOS / Linux**

```sh
curl -fsSL https://downloads.repoql.ai/latest/install-rql.sh | bash
```

**Windows (PowerShell)**

```powershell
irm https://downloads.repoql.ai/latest/install-rql.ps1 | iex
```

Then `rql --version` to verify, and `rql install` to wire it into your AI agent.

**GitHub Actions** — the [setup-rql action](setup-rql/README.md) installs `rql` and puts it on the PATH of the steps that follow:

```yaml
- uses: RepoQL/RepoQL/setup-rql@v1
```

## Security and data

See [SECURITY.md](SECURITY.md) for vulnerability disclosure and managed-environment controls, [Your data](https://repoql.com/docs/your-data/), and the [Privacy policy](https://repoql.com/privacy/).
