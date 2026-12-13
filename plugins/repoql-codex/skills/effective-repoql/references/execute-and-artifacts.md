---
description: "Produce an artifact or compose queries, URI reads, and transformations in RepoQL's JavaScript runtime. Includes the execution model and CSV output."
tags: [effective-repoql, execute, artifacts, CSV]
---

# Produce an artifact or compose several operations

Use `execute` when one SQL statement does not express the work. This runnable example queries help metadata and writes CSV; replace the query, columns, and output URI for your task:

```js
const rows = repoql.query(`
  SELECT split_part(replace(uri, 'help:///', ''), '/', 1) AS area,
         count(*) AS docs
  FROM Files WHERE uri LIKE 'help:///%'
  GROUP BY 1 ORDER BY 1
`);
const columns = ['area', 'docs'];
const cell = v => v == null ? '' : '"' + String(v).replace(/"/g, '""') + '"';
const csv = [columns.map(cell).join(','),
  ...rows.map(r => columns.map(c => cell(r[c])).join(','))].join('\n') + '\n';
const uri = 'file:///.repoql/tmp/help-areas.csv';
repoql.write(uri, csv);
({uri, rows: rows.length});
```

This materializes the result in the sandbox; aggregate first for large datasets. It writes a scoped artifact without moving the rows into the conversation.

## Runtime facts needed to adapt the script

| Operation | Contract |
|---|---|
| Query | `repoql.query(sql)` returns rows synchronously |
| Precise read | `repoql.read(uriGlob, {budget:1200})` returns `{content, representation, tokensUsed}` |
| Write | `repoql.write(uri, text)`; paths are rooted at the workspace and scope-enforced |
| Return result | End on the desired expression; no top-level `return` or `await` |
| Load a module | End on `import('name').then(m => ...)`; the returned promise is resolved. Inspect exports if the expected member is missing |
| Render a graph | `repoql.graphviz(dot)` returns SVG using the supported default `dot` engine |

This is QuickJS inside RepoQL, not Node or the agent's surrounding JavaScript runtime. If a modifier-bearing bridge read unexpectedly returns empty, use the top-level `read` tool for that modifier. Setting a sandbox scope replaces its default rather than extending it.

For a different artifact, ask help for a tailored script and required capabilities. [Execute](help:///tools/execute.md) owns runtime, module, rendering, and optional dependency details.
