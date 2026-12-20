---
description: "Analyse arbitrary XLSX, Parquet, CSV, JSON, or other structured files directly; select the reader and addressing convention, join formats, and produce a reusable result."
tags: [effective-repoql, data-science, structured-data, parquet, xlsx]
---

# I have data files to analyse

Query the files directly. Native DuckDB readers can analyse accessible datasets without importing or indexing them. RepoQL's indexed inventories help discover datasets; they are not prerequisites for reading current rows.

| Input | Reader | Addressing / prerequisite |
|---|---|---|
| CSV | `csv('file:///data/sales.csv')` | Workspace URI |
| CSV files outside the workspace, or a glob | `read_csv_auto('/absolute/path/*.csv')` | OS path/glob |
| JSON / JSONL | `json_data('file:///data/products.json')` or `read_json_auto('/absolute/path/*.jsonl')` | One indexed URI for the wrapper, an import's included; OS path/glob for the native reader |
| Any text file, including one in an imported repository | `read_text('github://owner/repo/config.json')`, then `json_extract`, `parse(content)`, or string functions | Any repository URI or glob; see `help:///schema/functions/table/read-text.md` |
| XLSX sheet | `xlsx('file:///data/sales.xlsx', sheet := 'Sales')` | Workspace URI; `sheet` defaults to the first worksheet |
| Several XLSX workbooks | `xlsx_data(...)` per file, combined with `UNION ALL BY NAME` | One constant URI per call; list candidates with `xlsx_files('**/monthly/*')` |
| Indexed Parquet | `parquet_data('file:///data/*.parquet')` | Workspace or connector URI or glob, with each row's `_source_file` |
| Parquet files on disk | `read_parquet('/absolute/path/*.parquet', union_by_name := true)` | OS path/glob; align differing schemas by column name |
| Small inline lookup in CSV/JSON/YAML | `parse(text)` | Text payload; CSV needs actual newlines |

Substitute actual paths and sheets. Native reader paths are not RepoQL URIs; use absolute paths when CWD is uncertain. Host access constraints apply. Use `DESCRIBE SELECT` on a reader call to check the result columns available on this host.

## Get the analysis, not a format tutorial

If you need the query assembled, ask `explain` over help: “I have these Parquet files and this XLSX sheet. How do I join by customer ID and compute monthly revenue? Give me the exact reader calls, SQL, and relevant constraints.” Use its answer directly.

Once the readers are relations, ordinary DuckDB statistics, joins, pivots, and window functions compose across formats and with repository tables. For example, this template joins Parquet rows to a workbook lookup:

```sql
SELECT p.category, sum(s.quantity * s.unit_price) AS revenue
FROM read_parquet('/absolute/path/sales.parquet') s
JOIN xlsx('file:///data/products.xlsx', sheet := 'Products') p USING (sku)
GROUP BY p.category;
```

## Resolve an input or output problem

| Need | Entry point / distinction |
|---|---|
| Actual columns and inferred types | `DESCRIBE SELECT * FROM <reader> LIMIT 0` |
| Column statistics | `SUMMARIZE SELECT * FROM <reader>` |
| Discover indexed datasets or sheet names | `csv_files`, `csv_schema`, `xlsx_files`, `xlsx_sheets`, `xlsx_schema`; these describe indexed metadata, unlike live readers |
| A wrapper fails on an imported URI | Check its path contract; a `file:///` restriction on a wrapper does not imply that native readers require indexed workspace files |
| Persist an analysis result | [Execute/artifacts](execute-and-artifacts.md) provides a runnable query-to-CSV recipe |
| SQL export such as `COPY ... TO` is refused | Establish the supported export form for that query surface; DuckDB syntax alone does not establish RepoQL permission |

[Query](help:///tools/query.md), [CSV](help:///formats/csv.md), and [XLSX](help:///formats/xlsx.md) own reader details. [Data-analysis patterns](help:///patterns/data-analysis.md) supplies additional SQL compositions. Keep full datasets in the query/runtime and return the summary or artifact needed by the task.
