---
description: "Index widgets from the RepoQL graph — engine status light, live operation rows, imports by readiness, dashboard link, index size, lint badge."
tags: [skill, statusline-builder, patterns, index, engine-status, operations, dashboard]
---

# Index Widgets — from the graph

The RepoQL host's own state: what the index knows and what it's doing right now. Fragments assume the chassis (`QOPTS`, palette, host probe already passed) and run from `$pdir` so they reach *this* repo's host. Single-value fragments are `(SELECT …) AS name` columns for the batched query; multi-row widgets are their own query. Rendered examples captured live.

## status — engine light

`● ready` · `● embedding 45%` · `● ready · 3 failed`

The honest index state. `engine_status.state` is the truth — `semantic_percent` leaves failed files out, so a percent-only widget shows 100% while files have failed. Show the state word, and surface the failed count instead of hiding it behind a percentage.

```sql
(SELECT CASE WHEN state = 'embedding' THEN 'embedding ' || semantic_percent || '%'
             WHEN state = 'indexing'  THEN 'indexing'
             WHEN failed > 0          THEN 'ready · ' || failed || ' failed'
             ELSE 'ready' END
 FROM engine_status) AS status
```

Render: green when it starts with `ready`, yellow otherwise; the chassis's host-down branch owns red.

```bash
[[ "$status" == ready* ]] && sc=$GREEN || sc=$YEL
seg+="  ${sc}● ${status}${RST}"
```

## ops — live operations (extra rows)

```
├ ⟳ import fastapi · running · 62% · 812/1310 · 74s
└ ⟳ sweep · pending
```

In-flight work — imports, sweeps, reindexes — one row each, gone when idle. Pairs with `refreshInterval` (see `patterns-garnish.md` → tick) so progress moves while you watch. One query drives both the main line's busy word and the detail rows, so the two can never disagree.

```bash
ops_raw=$(cd "$pdir" && "$RQL" query "\
  SELECT (CASE kind WHEN 'sweep' THEN 'indexing' WHEN 'import' THEN 'importing' \
                    WHEN 'reindex' THEN 'reindexing' ELSE kind END)     AS verb, \
         kind, coalesce(scope,'') AS scope, state, \
         coalesce(round(ready_percent)::BIGINT::VARCHAR,'')             AS pct, \
         indexed, total, coalesce(round(runtime_s)::BIGINT::VARCHAR,'') AS secs \
  FROM Operations WHERE NOT is_terminal \
  ORDER BY (state='running') DESC, total DESC NULLS LAST, runtime_s DESC NULLS LAST" \
  "${QOPTS[@]}" 2>/dev/null | tail -n +2 | tr $'\t' $'\037')
while IFS=$'\037' read -r verb kind scope state pct indexed total secs; do
  [[ -n "$verb" ]] || continue
  [[ -n "${ops_seen:-}" ]] || { status="${verb}${pct:+ ${pct}%}"; ops_seen=1; }   # busy word wins the light
  op="⟳ ${kind}${scope:+ ${scope}} · ${state}${pct:+ · ${pct}%}"
  [[ "${total:-0}" -gt 0 ]] && op+=" · ${indexed}/${total}"
  [[ -n "$secs" ]] && op+=" · ${secs}s"
  ROWS+=("$op")
done <<<"$ops_raw"
```

## imports — imported repos by readiness

`📦 fastapi aspire roslyn` — each name green when fully embedded, yellow while still embedding.

Which external repos the graph can reach, and whether semantic search over them is warm yet.

```bash
imports_raw=$(cd "$pdir" && "$RQL" query "\
  SELECT split_part(id, '/', -1) AS name, round(embed_pct)::BIGINT AS pct \
  FROM Filesystems \
  WHERE scheme NOT IN ('file', 'help', 'concept', 'vocabulary') AND file_count > 0 \
  ORDER BY name" \
  "${QOPTS[@]}" 2>/dev/null | tail -n +2 | tr $'\t' $'\037')
imports_seg=""
while IFS=$'\037' read -r name pct; do
  [[ -n "$name" ]] || continue
  [[ "${pct:-0}" -ge 100 ]] && nc=$GREEN || nc=$YEL
  imports_seg+="${imports_seg:+ }${nc}${name}${RST}"
done <<<"$imports_raw"
[[ -n "$imports_seg" ]] && seg+="  ${DIM}📦 ${RST}${imports_seg}"
```

The excluded schemes are RepoQL's own filesystems, not imports: `file` is the workspace, `help` the docs, and `concept` plus `vocabulary` the two repo-memory stores. `vocabulary` is easy to miss because it never renders — its id is `vocabulary://`, so `split_part(id, '/', -1)` returns an empty name and the `[[ -n "$name" ]]` guard drops it. It is excluded by accident there, not by design, and the count probe in SKILL.md has no such guard to save it.

This list grows without bound — always place it after fixed-width segments (layout rule in SKILL.md).

## dashboard — clickable dashboard link

`🔗 dashboard`

The live RepoQL dashboard, one click away (OSC 8 — see `patterns-garnish.md` → links). Batch it as a column:

```sql
coalesce(dashboard_url(), '') AS dash
```

```bash
[[ -n "$dash" ]] && seg+="${DIM}  🔗 ${RST}${O8}${dash}${ST}${LINK}dashboard${RST}${O8}${ST}"
```

## size — index size

`4k files · 15M tok`

What the index holds for this repo — a quiet reminder of what explore is searching on your behalf.

```sql
(SELECT (count(*) // 1000)::VARCHAR || 'k files · ' ||
        (sum(token_count) // 1000000)::VARCHAR || 'M tok'
 FROM Files WHERE uri LIKE 'file:///%') AS size
```

Under a thousand files the `//1000` floor reads `0k` — small repos should drop the rounding.

## lint — diagnostics badge

`⚠ 12` red errors · `⚠ 1.3k` yellow warnings — hidden at zero.

Error and warning counts from indexed lint/SARIF annotations. Only meaningful in repos that import analysis reports; elsewhere it stays silently at zero, which is exactly what it should do.

```sql
(SELECT count(*) FILTER (WHERE severity = 'error') FROM Annotations
   WHERE document_uri LIKE 'file:///%') AS lint_err,
(SELECT count(*) FILTER (WHERE severity = 'warning') FROM Annotations
   WHERE document_uri LIKE 'file:///%') AS lint_warn
```

The `file:///` scope is load-bearing: `Annotations` spans every indexed filesystem, and unscoped counts are dominated by imported repos' parser noise — measured here as 1177 unscoped vs 5 in the actual repo. A badge that counts other people's warnings is a lie about your own tree.

```bash
(( ${lint_err:-0}  > 0 )) && seg+="  ${RED}⚠ ${lint_err}${RST}"
(( ${lint_err:-0} == 0 && ${lint_warn:-0} > 0 )) && seg+="  ${YEL}⚠ ${lint_warn}${RST}"
```
