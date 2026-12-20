---
name: writing-connectors
description: "Write, extend, fix or review a RepoQL connector: the two files that copy an outside source into files RepoQL indexes, so its records can be searched and cited beside the code. Use when asked to add a source to RepoQL or make one searchable, for example 'add our Zendesk to RepoQL', 'index our Jira tickets', 'connect the wiki', 'can RepoQL read our Slack', when a source has no connector yet, or when an existing connector's import is stale, incomplete, hard to search, or holds data it should not. Not needed to install or import a connector that already exists, or to import a git repository, a local folder or an S3 bucket, which RepoQL reads without one."
---

# Write a connector

A RepoQL connector is **bespoke software for this user and their org — not an off-the-shelf vendor MCP**. Its superpower is compiling an outside source into the exact entities, folders, graph edges, SQL views/macros, and terminology that make *their* recurring questions fast and verifiable beside their code.

## 1. What a connector is (the machinery)

- **The files in a connector folder:**
  - `connector.ts` — a TypeScript class extending `Connector` from `'repoql:connector'`, compiled into a QuickJS-NG WebAssembly module (hard source cap **1 MiB (1,048,576 bytes)**; type-check OOMs ~600 KB — never bundle static catalogs).
  - `manifest.yaml` — declares the URI `scheme`, enabled handler `calls`, static literal `network.hosts` and `auth`, `secrets`, `source.roots`, `settings`, `events`, `functions`, `inference`, sweep intervals, and NuGet `package` identity (`id`, `version`, `authors`).
  - Optional beside them: `sql/*.sql` (packaged SQL views and macros), `README.md` (shown at approval), `help/**.md` (served at `help:///connectors/installed/<scheme>/`, with `help/<scheme>.concept.md` as the startup cue), and `suite.json` (offline fixture suite — never packed).
- **Install vs import, and how a sweep runs:**
  - One **install** serves a scheme machine-wide under the operator's approved grant; each **import** (`tracker://acme`, validated by required `static parse(uri)`) owns its own private DuckDB database (`this.db`), published files, and refresh schedule.
  - Each **sweep** (scheduled or `rql import <uri>`) runs one fresh sandbox call at a time — nothing survives between calls except `this.db`. The three handlers are listed by what each reads, **not in run order**: `render` runs whenever committed records have changed, so it runs between `fetch` pages and again after `analyze`:
    1. **`fetch(cursor?)`** — reads the source (allowed network hosts or granted `source.roots`, optional `this.llm`) into `fetch`-owned `this.db` collections, paginating with cursors and returning `removeUnseen: true` on a complete full pass.
    2. **`analyze(changes, cursor?)`** — reads the whole `this.db` with no network (optional `this.llm`) to derive summaries, classifications, or links into `analyze`-owned collections.
    3. **`render(changes)`** (`void`) — reads `this.db` read-only (plus `settings` and optional `this.llm`) and deterministically writes indexed files (`.rqlobject`, `.md`, `.parquet`, `.csv`, `.json`) plus `this.concepts`/`this.vocabulary`; unchanged files are left alone, and large renders auto-slice up to 64 slices atomically. It must tolerate a half-finished `fetch` and `analyze` rows that do not exist yet: never assume a derived collection is populated, and link an `analyze`-fed file only once its row exists. (After a `recordsVersion` bump, renders are held until the full `fetch` and `analyze` have rewritten the old rows; a new module alone owes a full `analyze` and `render`, with no fetch.)
  - Optional push & live handlers: **`openEvents`** (`this.http` only, returns stream URL) + **`mapEvent`** (<5s, event only, returns targeted `keys` or `pass: true` for webhooks, streams, or watched folders) and live SQL **`functions`** (`invoke`, <30s, network + read-only DB, no `this.llm`). Host injects declared credentials; echoed secrets fail the call.
- **Packaging & NuGet v3 distribution:**
  - `rql connector pack` compiles `connector.ts` to WASM and packs it with `manifest.yaml`, `README.md`, `sql/*.sql`, and `help/**.md` into a standard **NuGet `.nupkg` package** (8 MiB max).
  - Install from a local `.nupkg`, or publish via `rql connector publish <nupkg> --feed <dir> [--url <https>]` and serve from **any NuGet v3-shaped feed** (local directory, static HTTPS `PackageBaseAddress/3.0.0` flat container / `index.json`, or `s3://bucket/prefix`), installed or updated by package ID with `--source` ([feeds.md](help:///connectors/feeds.md)).

## 2. Collaborate first, then design

1. **Gather context before asking:** Inspect the workspace, the source's API/docs/fixtures, and working connectors first (`help:///connectors/samples/tracker/`, `help:///connectors/samples/slack/`, or live `RepoQL/Connectors.*` repos via `gh repo list RepoQL` / `rql import github://RepoQL/Connectors.Recall` — see [examples.md](help:///connectors/authoring/examples.md)).
2. **Ask the user about their goal and how they work:** Clarify which recurring questions matter (including cases where a later update overturns an early claim), how the team slices the domain, what org-specific terminology or judgments belong in the connector, what coverage/freshness is needed, and what time/cost envelope is acceptable.
3. **Shape for the org, not the vendor schema:**
   - **`.rqlobject`** for core entities (with `#symbol=` child nodes and `rqlobject_edges` linking across sources, code, and dependencies); meaningful folder hierarchies so URI globs match how the team filters; **`.parquet`** for large typed tables; **`.md`** for prose/overviews.
   - **SQL views and table/scalar macros (`sql/*.sql`)** for joins, counts, aggregations, and graph traversals — never duplicate what `explore` already does better. Views and macros may call `decide`, `decide_questions`, or `ask` at query time.
   - **Live SQL functions** (`functions:` in `manifest.yaml`) when detail is too large or ephemeral to snapshot.
   - **Curated memory (`this.concepts`, `this.vocabulary`):** Agree terms and concepts with the user — never auto-generate noisy vocabulary from raw records.
   - **`overview.md`:** Name *every* way in (folders to `explore`, `#symbol=`, views/macros + their help pages) so readers don't get funnelled into SQL-only. Never write wall-clock "last ran" timestamps that churn quiet passes.

## 3. Nail `headline`, `structure`, and inference cost before coding

- **`headline` and `structure` make or break search:** When `withStructure(...)` is set (required on `.rqlobject`), the record's one whole-record embedding is made from **`structure` (plus tags) — never `headline`**. Under the default `embedding: full` the readable content is also chunked and embedded as passages; under `embedding: structure` the `structure` vector is all semantic search has. So put the record's meaning in `structure`. `headline` is scanned in `tree: headlines` and lists (single-line — collapse newlines). Draft 2–3 real `headline` + `structure` examples and review them with the user before coding `render`: lead with meaning, current truth, and late reversals/corrections — never bare IDs or status codes.
- **Design for the time and money cost of `decide` and `llm`:** Estimate `records × calls × (~0.5s / tokens)` *before* writing `analyze` (a 10-record suite hides a multi-hour, expensive live pass). Escalate strictly up the ladder:
  1. **Deterministic code first** (free, instant, exact — parse structured fields instead of asking a model).
  2. **`this.llm.decide` where code won't do** (structured classification/tagging; batch or include thread context; keep input payloads minimal so exact-request cache hits survive unrelated edits).
  3. **`this.llm.complete` (summarization) where `decide` won't do — only if worth the cost** (e.g., summarize once after a record settles, not on every live tick).
  4. **Query-time `decide` / `ask` inside `sql/*.sql` views & macros** when only a small filtered slice needs judgment (paid on read, not across 100k ingested rows).

## 4. Silent traps (pass offline suites, fail live)

- **QuickJS-NG, not Node/browser:** No `Buffer`/`fs`/`fetch`/`URL`/`setTimeout`; `Math.random()` throws; `localeCompare` has no ICU and is slow on large sorts (compare by code unit or `compareInstants`).
- **No unbounded child lists on a parent:** 4,096 nodes / 2 MiB cap per object; put growing children in their own objects/collections and summarize counts in `analyze`.
- **Always filter `WHERE collection = ...` on `kv`:** Up to 64 collections have isolated physical tables; there are no secondary JSON indexes.
- **Stage immutable Parquet once:** Write in `fetch`/`analyze` with `this.blobs.writeParquet` and `this.files.promote` in `render` so upgrades/re-renders don't re-encode.
- **Deletions & upgrades:** `get`/`getMany` mark keys seen, **`list`/`changes`/`query` do not** (call `touch` or `removeUnseen` deletes rows); derived `analyze` facts never license deletion; bump `recordsVersion` when `fetch` changes stored shape.
- **Real-world data hygiene:** HTTP text/JSON responses cap at **4 MiB** (use `responseType: 'bytes'` or `stage: true` for up to **16 MiB**); replace lone UTF-16 surrogates (`\uFFFD`); validate URIs before `.withReferences`; check combined `utf8Size` <=16 KiB; never report unread or truncated data as `false`/`0` (use `NULL` + `checked = false`).

## 5. Build and judge with the user in the loop

1. **Types & starting point:** Run `rql connector types <dir>` to generate `repoql-connector.d.ts` (the exact TypeScript API). Start from `samples/tracker`, `samples/slack`, or a live `RepoQL/Connectors.*` repo; align design and sample `headline`/`structure` with the user.
2. **Test offline:** `rql connector test <dir>/connector.ts --fixtures <dir>/suite.json` (type-checks, runs pipeline, renders twice for byte determinism — split into slices only when a single render's change window holds two or more keys, so write two distinct keys in one `fetch` call of some generation — and offline `expect.views` incl. `parquet_data`/`csv_data`). **Note:** offline test skips install-time gates such as reserved schemes.
3. **Pack & install/update live:** From a RepoQL workspace, `rql connector pack <dir>/connector.ts --out <dir>` (`--out` must exist) and re-test the `.nupkg`. Install/update via `../installing-connectors/SKILL.md` (`rql connector update <scheme> <nupkg>` for unchanged permissions; `rql connector install <nupkg>` for new installs or added permissions; or install by ID from a feed with `--source`).
4. **Verify live & judge together:** Run `rql import <uri>`, wait for `rql import list` and `rql host status "<uri>**"`, then:
   - Check `watch.connector_open`, `watch.connector_span`, and `watch.connector_operation` (`help:///connectors/telemetry.md`) **within 6 hours** across first full, unchanged refresh, and one-edit passes (requests/tokens are **not** credit charges).
   - Run an **uncoached fresh-agent trial** with only the import root and open questions — inspect its *failed calls*, not just its final answer.
   - **Review with the user:** Inspect real rendered `headline`/`structure` outputs, `explore`/`read`/`query` results (including an overturned-claim check and coverage boundaries), and pass costs together.

## 6. Required reference gates (do not guess syntax)

`manifest.yaml`, `suite.json`, `sql/*.sql`, and DuckDB queries have strict contracts not enforced by `.d.ts`. Open the matching reference page **before writing each artifact**:

| Before writing | Open | Why skipping it breaks |
|---|---|---|
| `manifest.yaml` | [manifest.md](help:///connectors/authoring/manifest.md) | No `.d.ts`; unknown keys fail; `network.hosts` must be static literals; exact auth/event/function/`package` syntax |
| `this.db.query` or `this.source.query` | [database-sql.md](help:///connectors/authoring/database-sql.md) | DuckDB JSON arrow precedence `(value->>'a') = $1`, `$1::JSON::VARCHAR[]` escape bug, `unnest` vs `list_contains`, tx OOM, WAL-only SQLite |
| `.rqlobject`, Parquet, Markdown, links | [representation.md](help:///connectors/authoring/representation.md) | Publish refusals & warnings, `markdown.*` escaping, frontmatter numeric coercion trap, `canonicalAddress` |
| `sql/*.sql` views/macros or `help/<scheme>.concept.md` | [views-and-memory.md](help:///connectors/authoring/views-and-memory.md) | `TRY_CAST` crash trap, UTC `now()`, banned column names (`at`, `by`, `of`, `similar`), enum/granularity `--` docs, query-time `decide`/`ask` |
| `suite.json` | [suite-reference.md](help:///connectors/authoring/suite-reference.md) | No `.d.ts`; unmatched HTTP/LLM fail even if caught; `expect.views` runs at wall `now()`; offline `parquet_data`/`csv_data`; OAuth2/event shapes & failure generations |

All focused authoring reference pages under `help:///connectors/authoring/` (plus CLI walkthrough at `help:///connectors/authoring.md` and NuGet v3 feed publishing at `help:///connectors/feeds.md`):

`read("help:///connectors/authoring/** => tree: headlines")`
