---
description: "Import another repository, choose analysis depth, check whether a scope supports the intended query, or wait for indexing without polling."
tags: [effective-repoql, import, readiness, monitoring]
---

# Import a source or decide whether it is usable

| Need | Entry point |
|---|---|
| Add a repository | `import(importUri="github://owner/repo")`; retain the canonical root returned |
| Enable full cross-file name analysis | CLI: `rql import github://owner/repo --analysis full` |
| Find existing source identities/configuration | `SELECT uri, kind, analysis, history, file_count, embed_pct FROM Filesystems` |
| Wait for all mounted indexing work to settle | From the workspace: `rql monitor --until idle --timeout 35m` |

New MCP imports default to `links`; the CLI exposes analysis selection. Re-importing without an explicit tier preserves the existing tier. Import registration returns before background work finishes. Managed import clones can be reset by refresh: use a separate checkout for edits. [Import](help:///tools/import.md) owns source formats, refresh, and tier semantics.

## Check the scope needed by your query

Substitute your URI glob; `help:///**` is a runnable scope on any host with bundled help:

```sql
SELECT count(*) AS files,
       count(*) FILTER (WHERE indexed) AS parsed,
       count(*) FILTER (WHERE structure_embedded) AS structure_embedded,
       count(*) FILTER (WHERE full_text_embedded) AS full_text_embedded,
       count(*) FILTER (WHERE complete) AS complete,
       count(*) FILTER (WHERE failed) AS failed,
       count(*) FILTER (WHERE active OR dirty OR index_commit_pending) AS in_flight
FROM indexing_registry
WHERE matches_glob(uri, 'help:///**');
```

| Intended use | What establishes it |
|---|---|
| Structural queries | Parsing/indexing has reached the relevant files |
| Meaning-based discovery | Structure embeddings support an earlier useful stage than full-text completion |
| Fully processed files | Completion plus no failed or in-flight files in scope; zero discovered files is not success |
| Dependency reasoning | Actual edge resolution, separately from file achievements or configured `analysis='full'` |
| History | Availability of the requested history query, separately from `history=true` |

`Filesystems.embed_pct` measures persisted structure embeddings. Stats-only sources can remain after their backing is unavailable; a graph row does not establish readable content. Global failures can concern other imports, so use the scoped result for a scoped question.

## Waiting or missing progress

Run long monitors as streaming/background tool sessions. `--until idle` covers the entire host and may be stronger than the question needs; [monitor](help:///commands/monitor.md) documents earlier milestones. Use monitoring-repoql when choosing a wait condition.

If a receipt ID yields no operation, inspect `Operations` by scope and the scoped registry; an empty lookup does not prove completion. For a suspect file, `indexing_registry` and `indexing_file_audit` distinguish pending work from failure. Use troubleshooting-repoql before repeating imports or changing host state.
