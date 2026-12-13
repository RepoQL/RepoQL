---
description: "Compare implementations or repository properties by joining semantic hits to declarations and querying format-specific relations. Return addresses and aggregates instead of collecting files."
tags: [effective-repoql, comparison, SQL, composition]
---

# Compare implementations or properties across a corpus

## Find relevant declarations by meaning

Replace the behavior and scope below. The join is `search_pipeline.uri = Functions.file_uri`; `Functions.uri` is the precise symbol address for the next read.

```sql
WITH hits AS (
  SELECT uri, score FROM search_pipeline(
    'checkpoint recovery', scope := 'file:///src/**', k := 6)
)
SELECT h.uri AS file, round(h.score, 3) AS score,
       f.uri AS symbol, f.signature
FROM hits h
JOIN Functions f ON f.file_uri = h.uri
WHERE f.function_kind IN ('function', 'method')
ORDER BY h.score DESC, f.start_line
LIMIT 20;
```

This returns candidate declarations, capped at 20; it is not a coverage count. Read the relevant returned symbols together to compare behavior. `Functions` also contains non-callable kinds in some languages, so retain the `function_kind` filter when counting callables. `Types` provides the corresponding type declarations.

To compare repositories, use a multi-source scope such as `github://owner/repo-a/src/**;github://owner/repo-b/src/**`. The source URIs preserve provenance through the join.

## Compare configuration or reports

Use the format relation rather than reading every file. For example, this counts GitHub Actions uses and full-SHA-shaped refs by workflow; substitute the workflow scope:

```sql
SELECT workflow_uri, count(*) AS action_uses,
       count(*) FILTER (
         WHERE regexp_full_match(ref, '[0-9a-fA-F]{40}')
       ) AS full_sha_refs
FROM github_actions_uses('file:///.github/workflows/**')
GROUP BY workflow_uri ORDER BY workflow_uri;
```

For unfamiliar manifests, SARIF, coverage, or another comparison, ask `explain` over help for the relation, join key, and query you need. Keep the source URI in the result so a surprising aggregate leads directly to its evidence. Dataset readers and cross-format analysis are in [structured data](structured-data-analysis.md).

## A composition fails

| Failure | RepoQL-specific recovery |
|---|---|
| Unknown macro or column | Search `help:///schema/functions/**` for the macro, then run `DESCRIBE SELECT * FROM <actual call> LIMIT 0` for its result columns |
| Regex unexpectedly matches nothing | Ordinary SQL strings use one backslash: `'class\s+\w+'`. JSON/shell escaping is a separate layer |
| Inline CSV parses as one text column | Use actual newlines and enough data rows, e.g. `parse(E'a,b\n1,2\n3,4')`, or pass JSON |
| Results exceed the response budget | Aggregate/project in SQL, or produce an artifact; a summarized response is not a full export |

[Data-analysis patterns](help:///patterns/data-analysis.md) supplies additional compositions when the query needs them.
