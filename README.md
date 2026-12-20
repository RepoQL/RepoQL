# RepoQL

RepoQL is a local MCP server for codebase indexing and semantic code search. It runs on your machine and works with Claude Code, Codex, Cursor and other coding agents.

Ask **“What happens to a user’s CLI tokens when they sign out?”** In [this example](https://repoql.com/docs/this-code/find-a-behaviour/), the agent learns the project’s names for those tokens and finds the six lines that revoke them.

- [Search across repositories](https://repoql.com/docs/tools/import/) to find code outside the current checkout.
- [Query the code graph with SQL](https://repoql.com/docs/tools/query/) to count symbols and inspect relationships.
- [Keep project rules in Git](https://repoql.com/docs/concepts/) so the next agent sees them when it works on the same code.

The [local engine is free](https://repoql.com/pricing/#free-plan) and works without an account. [Cloud features](https://repoql.com/docs/your-data/) send selected content for processing.

[Compare code search tools on three eShop questions](docs/compare-code-search.md)

[Guide for agents](https://repoql.com/llms.txt) · [Setup instructions for agents](https://repoql.com/start/llms.txt)

[Website](https://repoql.com) · [Docs](https://repoql.com/docs/) · [Pricing](https://repoql.com/pricing/) · [Security](https://repoql.com/docs/security/) · [Changelog](https://repoql.com/changelog/)

[Claude Code plugin](plugins/repoql/README.md) · [Antigravity plugin](plugins/repoql-antigravity/README.md) · [Codex plugin](plugins/repoql-codex/README.md) · [Cursor plugin](plugins/repoql-cursor/README.md) · [Hermes plugin](plugins/repoql-hermes/README.md) · [Uplink plugin](plugins/repoql-uplink/README.md) · [Uplink for ChatGPT](plugins/repoql-uplink-chatgpt/README.md) · [OpenCode plugin](plugins/repoql-opencode/README.md)

## Install

By downloading and using RepoQL, you agree to the [Customer Terms and Software Licence](https://repoql.com/terms/2026-09-11/).

**Antigravity** — install [RepoQL for a local checkout](plugins/repoql-antigravity/README.md) or [RepoQL Uplink for shared remote indexes](plugins/repoql-uplink-antigravity/README.md).

**Codex** — install [RepoQL for a local checkout](plugins/repoql-codex/README.md) or [RepoQL Uplink for shared remote indexes](plugins/repoql-uplink/README.md#codex).

**Cursor** — [install the RepoQL Cursor plugin](plugins/repoql-cursor/README.md).

**Hermes Agent** — `rql install --agent hermes --mcp --extension`, or see the [Hermes plugin](plugins/repoql-hermes/README.md).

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

**Container (multi-arch Linux)**

```sh
docker run --rm ghcr.io/repoql/rql --version
```

Then `rql --version` to verify, and `rql install` to wire it into your AI agent.

**GitHub Actions** — the [setup-rql action](setup-rql/README.md) installs `rql` and puts it on the PATH of the steps that follow:

```yaml
- uses: RepoQL/RepoQL/setup-rql@v1
```

## What RepoQL does

- **Find code by behaviour (`explore` / `discover_vocabulary`):** hybrid semantic and lexical search ranked by how well results answer your question.
- **Read only what you need (`read`):** fetch one declaration (`#symbol=Auth.Refresh`), signatures (`=> structure`), directory trees (`=> tree: headlines`), callers/references, or `=> blame` / `=> history` inside a hard token cap.
- **Query your codebase with SQL (`query`):** count, filter, and join `Files`, `Functions`, `Types`, `Annotations`, `git_hotspots()`, `search_pipeline()`, `pdf_bookmarks`, and Excel cells (`xlsx(uri, sheet := '...')`) from MCP or the CLI (`--json` / `--jsonl`).
- **Index more than one repo (`import` & Uplinks):** bring in other Git repositories (`github://`), local folders, S3 buckets, lint/coverage reports, OpenTelemetry traces (`watch`), or custom connectors — or share one host across your team from your own infrastructure via `ghcr.io/repoql/rql`.
- **Keep lessons beside the code (`capture_concept`):** save rules and invariants as Markdown in `.repoql/concepts/`, checked against the code and surfaced to future sessions.

## Guides

- [Query codebases and git history with SQL](https://repoql.com/docs/guides/sql-over-codebases/)
- [Self-hosted cross-repository context for AI coding agents](https://repoql.com/docs/guides/cross-repo-self-hosted/)
- [Local-first search across Markdown, PDFs, Excel, and code](https://repoql.com/docs/guides/code-docs-and-spreadsheets/)
- [Using RepoQL via CLI + skills or MCP](https://repoql.com/docs/guides/cli-and-mcp/)
- [Code review in CI](https://repoql.com/docs/recipes/code-review/) · [Security audit across repositories](https://repoql.com/docs/recipes/security-audit/)

## Supported languages and file formats

| Category | Parsed natively |
| :--- | :--- |
| **Code (15 languages)** | TypeScript, JavaScript, Vue, Svelte, Python, Go, Rust, C, C++, C#, Java, Swift, Ruby, PHP, Bend |
| **Data & schemas** | SQL, dbt, JSON, YAML, CSV, GraphQL, OpenAPI, Protocol Buffers |
| **Documents** | Markdown, HTML, CSS, Jinja, Mermaid, Jupyter, PDF (text + bookmark outline; no OCR on image-only scans), Word (`.docx`), Excel (`.xlsx` cells + SQL) |
| **Dependencies** | npm, Yarn, pnpm, Bun, Maven, Gradle, Go modules, Cargo, Composer, Bundler, Python, NuGet, GitHub Actions |
| **Build & infrastructure** | Terraform, OpenTofu, Packer, Dockerfile, Makefile, .NET projects, Swift packages, Xcode |
| **Files & media** | Images (EXIF), SVG, Zip archives, compressed files, diffs/patches, RQL connector objects (any other text file up to 256 KB is indexed in full) |

Full details and `.repoqlignore` / `.repoqlinclude` controls: [Supported languages and files](https://repoql.com/docs/supported-files/).

## Pricing

All prices in USD, billed monthly. See [repoql.com/pricing](https://repoql.com/pricing/) for published credit rates.

| Plan | Price | Includes |
| :--- | :--- | :--- |
| **Free** | **$0 forever** | Local engine (indexing, local semantic search, symbol reads, SQL queries, git history, CLI & MCP), up to 2 repository imports, no account or card required |
| **Individual** | **$10 / month** | 14-day free trial (no card); cloud embeddings, reranking, cited `explain`, unlimited imports, 5,000 credits/month pool |
| **Pro** | **$15 / seat / month** | Team billing, 10,000 credits/seat/month pool, 1 self-hosted Uplink host on your infrastructure |
| **Enterprise** (coming soon) | **$200 / month + usage** | Unlimited members, SSO & directory sync, 20 Uplink hosts on your infrastructure, metered cloud usage at published credit rates ($0.01/credit) |

## Security, privacy, and licensing

- **Read-only over your repository:** indexing, `explore`, `read`, `query`, and `explain` never modify source files or execute repository build scripts. Uplink separates its read-only member door from its admin door.
- **Zero cloud egress when signed out:** local embeddings, parsing, SQL, and search run entirely on your machine with no repository content or usage telemetry sent.
- **Telemetry & update controls:** set `DO_NOT_TRACK=1` or `telemetry.enabled = false` to disable signed-in tool telemetry (`telemetry.params = false` strips argument values). Set `update.check = false` and `update.apply = false` (or use Homebrew) for managed environments.
- **Release integrity:** `install-rql.sh` and `install-rql.ps1` verify SHA-256 digests against `<version>/checksums.txt`, and `rql` verifies `minisign`-signed release pointers before updating.
- **Licensing:** this repository contains RepoQL's **MIT-licensed** agent plugins, skills, and GitHub Action (`setup-rql`). The `rql` indexing engine is a precompiled native binary operated by Clanker Gear Limited under the [Customer Terms and Software Licence](https://repoql.com/terms/2026-09-11/), with a perpetual royalty-free local licence (Section 3.3).

See [SECURITY.md](SECURITY.md), [Security and verification](https://repoql.com/docs/security/), [Your data](https://repoql.com/docs/your-data/), [Subprocessors](https://repoql.com/subprocessors/), [About RepoQL](https://repoql.com/about/), and the [Privacy policy](https://repoql.com/privacy/).
