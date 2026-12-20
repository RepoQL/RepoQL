---
description: "Find references between scopes, inspect incoming dependencies, explain an empty dependency result, or traverse indexed containment with the correct edge direction and resolution boundary."
tags: [effective-repoql, dependencies, references, graph, resolution]
---

# Find dependencies or explain a missing edge

For references **from** one source scope **to** a destination, start here:

```text
repoql_read(uriGlob="<source-glob> => references: <destination-glob>", tokenBudget=1800)
```

For “what depends on this?” or “who calls this?”, start from the target:

```text
repoql_read(uriGlob="<target> => callers", tokenBudget=1800)
```

Its last line says whether the listed sites are every reference the index holds, how many unresolved references are written with the target's name and may also point at it, or that the format does not record every call and which text search to run. To look in only part of the index, give a source glob: `<target> => callers: <source-glob>`. To see everything a source references, omit the destination filter. Substitute canonical scopes; filtering a canonical file URI will not match an unresolved language-level address such as `python://import/.applications`.

## The reference result is empty or its coverage matters

First remove the destination filter. If name-level references appear, the negative result was about destination matching. To inspect binding outcomes, substitute your source glob:

```sql
SELECT kind, resolution, resolution_method, count(*) AS edges,
       count(target_id) AS bound_destinations
FROM Edges('file:///src/**')
GROUP BY ALL ORDER BY kind, resolution, resolution_method;
```

A destination address, a bound node ID, and a correct semantic binding are separate facts. File completion and `analysis='full'` do not establish edge completeness. NULL resolution metadata can mean the analyzer has not supplied it. For an important binding, select the source URI, destination URI, and properties, then check the source reference and target declaration. A name match needs the right scope and symbol kind.

Rendered categories may differ between filtered and unfiltered reads; raw properties clarify the population. Verify rendered line anchors before using them as exact citations. If the source itself is pending, use [readiness](corpus-and-readiness.md).

## Inspect containment before writing a traversal

For members of one document, substitute its URI:

```sql
SELECT kind, uri, start_line, end_line
FROM Nodes('help:///tools/query.md')
WHERE parent_id IS NULL
ORDER BY ordinal;
```

A nested node points to its parent through `parent_id`. Read its `file_uri` at the returned line span. Other edge types describe language-specific relationships. Establish one hop and its direction before recursion. `graph_dependencies`, `graph_dependents` and `graph_shortest_path` walk resolved edges with cycles handled and the evidence for each hop; bound them with `kinds`, `scope_glob` and `max_depth`, because a final `LIMIT` does not bound the walk. [Graph traversal](help:///patterns/graph-traversal.md) owns the recipes; [core schema](help:///schema/core.md) and the relevant language guide own edge semantics. If a language guide lacks a guarantee, report the observed population rather than borrowing another analyzer's contract.
