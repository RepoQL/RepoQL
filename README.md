# RepoQL

**Local-first codebase index, DuckDB SQL engine, and hybrid semantic search for AI coding agents — over both CLI (`rql`) and MCP.**

RepoQL runs a single native host beside your code for **Claude Code, Codex, Cursor, GitHub Copilot, Antigravity, OpenCode, and Amp**. It indexes 15 programming languages plus Markdown, PDF, Word, Excel (`.xlsx`), SQL, OpenAPI, Protocol Buffers, Terraform, dependencies, git history, and external repositories into one read-only graph you can search by meaning, read by symbol address within a token budget, or query with DuckDB SQL.

[Website](https://repoql.com) · [Docs](https://repoql.com/docs/) · [Pricing](https://repoql.com/pricing/) · [Security](https://repoql.com/docs/security/) · [Changelog](https://repoql.com/changelog/) · [About](https://repoql.com/about/) · [llms.txt](https://repoql.com/llms.txt)

[Claude Code plugin](plugins/repoql/README.md) · [Antigravity plugin](plugins/repoql-antigravity/README.md) · [Codex plugin](plugins/repoql-codex/README.md) · [Cursor plugin](plugins/repoql-cursor/README.md) · [Uplink plugin](plugins/repoql-uplink/README.md) · [OpenCode plugin](plugins/repoql-opencode/README.md)

> **Licensing note:** This repository contains RepoQL's **MIT-licensed** agent plugins, skills, and GitHub Action (`setup-rql`). The `rql` indexing engine itself is a precompiled native binary (and multi-arch container image at `ghcr.io/repoql/rql`) operated by Clanker Gear Limited under the [Customer Terms and Software Licence](https://repoql.com/terms/2026-09-11/). The local engine is free forever with no account or card required, and Section 3.3 grants a perpetual, royalty-free licence to free local features.

## What RepoQL does

- **Hybrid semantic + lexical search (`explore` / `discover_vocabulary`):** find code and documents by behaviour before you know the symbol names, ranked by how well they answer your question.
- **Budgeted symbol & structure reads (`read`):** fetch one declaration (`#symbol=Auth.Refresh`), signatures without bodies (`=> structure`), directory layouts (`=> tree: headlines`), callers/references, or `=> blame` / `=> history` inside a hard token cap.
- **DuckDB SQL over code, git, and spreadsheets (`query`):** run SQL over `Files`, `Functions`, `Types`, `Annotations`, `git_hotspots()`, `search_pipeline()`, `pdf_bookmarks`, and live Excel cells (`xlsx(uri, sheet := '...')`) — from MCP or the CLI (`--json` / `--jsonl`).
- **One index across code, docs, and external sources (`import`):** bring in other Git repositories (`github://`), local folders (`local:///`), S3 buckets, lint/SARIF reports, coverage reports, OpenTelemetry traces (`watch`), or custom connectors.
- **Self-hosted cross-repository Uplinks:** run `ghcr.io/repoql/rql` on your own AWS, GCP, Azure, or private infrastructure so teammates' agents, CI reviewers, and chat apps query a shared multi-repo index over an outbound-only gateway (no inbound ports, separate read-only member door).
- **Persistent git-committed memory (`capture_concept`):** save architectural rules and lessons as Markdown files under `.repoql/concepts/`, checked against the code and surfaced to future agent sessions.
- **CLI + skills and MCP parity:** call every tool from the `rql` CLI (for Bash-first agents, scripts, and CI without MCP schema bloat) or over MCP against the same persistent local host.

## Supported languages and file formats

| Category | Parsed natively |
| :--- | :--- |
| **Code (15 languages)** | TypeScript, JavaScript, Vue, Svelte, Python, Go, Rust, C, C++, C#, Java, Swift, Ruby, PHP, Bend |
| **Data & schemas** | SQL, dbt, JSON, YAML, CSV, GraphQL, OpenAPI, Protocol Buffers |
| **Documents** | Markdown, HTML, CSS, Jinja, Mermaid, Jupyter, PDF (text + bookmark outline; no OCR on image-only scans), Word (`.docx`), Excel (`.xlsx` cells + DuckDB SQL) |
| **Dependencies** | npm, Yarn, pnpm, Bun, Maven, Gradle, Go modules, Cargo, Composer, Bundler, Python, NuGet, GitHub Actions |
| **Build & infrastructure** | Terraform, OpenTofu, Packer, Dockerfile, Makefile, .NET projects, Swift packages, Xcode |
| **Files & media** | Images (EXIF), SVG, Zip archives, compressed files, diffs/patches, RQL connector objects (any other text file up to 256 KB is indexed in full) |

Full matrix and `.repoqlignore` / `.repoqlinclude` controls: [Supported languages and files](https://repoql.com/docs/supported-files/).

## Pricing

All prices in USD, billed monthly. See [repoql.com/pricing](https://repoql.com/pricing/) for published credit rates.

| Plan | Price | Includes |
| :--- | :--- | :--- |
| **Free** | **$0 forever** | Full local engine (indexing, local semantic search, symbol reads, DuckDB SQL, git history, CLI & MCP), up to 2 repository imports, no account or card required |
| **Individual** | **$10 / month** | 14-day free trial (no card); cloud embeddings, reranking, cited `explain`, unlimited imports, 5,000 credits/month pool |
| **Pro** | **$15 / seat / month** | Team billing, 10,000 credits/seat/month pool, 1 self-hosted Uplink host on your infrastructure |
| **Enterprise** | **$200 / month + usage** | Unlimited members, SSO & directory sync (WorkOS), 20 Uplink hosts on your infrastructure, metered cloud usage at published credit rates ($0.01/credit) |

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

**Container (multi-arch Linux)**

```sh
docker run --rm ghcr.io/repoql/rql --version
```

Then `rql --version` to verify, and `rql install` to wire it into your AI agent.

**GitHub Actions** — the [setup-rql action](setup-rql/README.md) installs `rql` and puts it on the PATH of the steps that follow:

```yaml
- uses: RepoQL/RepoQL/setup-rql@v1
```

## Guides

- [Query codebases and git history with DuckDB SQL](https://repoql.com/docs/guides/sql-over-codebases/)
- [Self-hosted cross-repository context for AI coding agents](https://repoql.com/docs/guides/cross-repo-self-hosted/)
- [Local-first search across Markdown, PDFs, Excel, and code](https://repoql.com/docs/guides/code-docs-and-spreadsheets/)
- [Using RepoQL via CLI + skills or MCP](https://repoql.com/docs/guides/cli-and-mcp/)
- [Code review in CI](https://repoql.com/docs/recipes/code-review/) · [Security audit across repositories](https://repoql.com/docs/recipes/security-audit/)

## Security, privacy, and verification

- **Read-only over your repository:** indexing, `explore`, `read`, `query`, and `explain` never modify source files or execute repository build scripts. Uplink separates its read-only member door from its admin door.
- **Zero cloud egress when signed out:** local embeddings, parsing, SQL, and search run entirely on your machine with no repository content or usage telemetry sent.
- **Telemetry & update controls:** set `DO_NOT_TRACK=1` or `telemetry.enabled = false` to disable signed-in tool telemetry (`telemetry.params = false` strips argument values). Set `update.check = false` and `update.apply = false` (or use Homebrew) for managed environments.
- **Release integrity:** `install-rql.sh` and `install-rql.ps1` verify SHA-256 digests against `<version>/checksums.txt`, and `rql` verifies `minisign`-signed release pointers before updating.

See [SECURITY.md](SECURITY.md), [Security and verification](https://repoql.com/docs/security/), [Your data](https://repoql.com/docs/your-data/), [Subprocessors](https://repoql.com/subprocessors/), and the [Privacy policy](https://repoql.com/privacy/).
