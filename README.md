# RepoQL

Queryable code intelligence for AI coding agents.

[Official website](https://repoql.com) · [Antigravity plugin](plugins/repoql-antigravity/README.md) · [Codex plugin](plugins/repoql-codex/README.md) · [Cursor plugin](plugins/repoql-cursor/README.md) · [Uplink plugin](plugins/repoql-uplink/README.md) · [OpenCode plugin](plugins/repoql-opencode/README.md)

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

**macOS / Linux**

By downloading and using RepoQL, you agree to the [Customer Terms and Software Licence](https://repoql.com/terms/2026-09-11/).

```sh
curl -fsSL https://downloads.repoql.ai/latest/install-rql.sh | bash
```

**Windows (PowerShell)**

By downloading and using RepoQL, you agree to the [Customer Terms and Software Licence](https://repoql.com/terms/2026-09-11/).

```powershell
irm https://downloads.repoql.ai/latest/install-rql.ps1 | iex
```

Then `rql --version` to verify, and `rql install` to wire it into your AI agent.

**GitHub Actions** — the [setup-rql action](setup-rql/README.md) installs `rql` and puts it on the PATH of the steps that follow:

By downloading and using RepoQL, you agree to the [Customer Terms and Software Licence](https://repoql.com/terms/2026-09-11/).

```yaml
- uses: RepoQL/RepoQL/setup-rql@v1
```
