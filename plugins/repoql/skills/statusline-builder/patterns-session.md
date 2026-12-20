---
description: "Session widgets from the transcript — cost, cache hits, cost sparkline, per-tool and per-model and per-SKU spend, recent sessions — SQL over claude_session and claude_session_cost."
tags: [skill, statusline-builder, patterns, session, claude-session, cost]
---

# Session Widgets — from the transcript

Everything here queries the session transcript through `claude_session('$esc_tp')` (one row per content block) or `claude_session_cost('$esc_tp')` (one row per **billed call**, already deduped). Fragments assume the chassis from `skeleton.md`: `$esc_tp` is the quote-escaped transcript path, `QOPTS` carries `--no-launch --cache-seconds`, palette vars are defined. Rendered examples were captured from live runs.

Single-value fragments are written as `(SELECT …) AS name` columns — paste them straight into the chassis's one batched query and add the matching variable to its `read` list, in column order.

**Cost basis, once.** A streaming turn writes the same usage record several times, so summing `cost_usd` over raw `claude_session` over-counts; `claude_session_cost` is the deduped set — always aggregate cost and cache tokens from it. It includes the calls the session's subagents made, which live in separate transcripts under `<session-id>/subagents/` and carry most of the spend of a session that delegates; raw `claude_session` shows the main conversation alone unless you pass `subagents := true`. Its `cost_usd` is the *metered* figure (1-hour cache writes at 2× input, 5-minute writes at 1.25×, matching the API invoice). Claude Code's stdin `.cost.total_cost_usd` uses the same cache-write multiples, but it is Claude Code's own running count of every call, while `claude_session_cost` is derived from what the transcripts recorded. On a short session at standard pricing the two agree. Claude Code also applies adjustments the derived figure does not: 1.1× for US-only inference and a charge per web-search request raise its total, and managed pricing can raise or lower it. On a long or delegating session the transcripts miss tokens and the derived figure reads lower — 81% of Claude Code's total in one measured session. Show one and know which you're showing. Depth: `help:///schema/functions/table/claude-session-cost.md`.

## Gate on transcript size first

Every widget here parses the transcript from disk on **every render**, and that cost tracks the file's size. Long sessions get big: measured on this machine, a 1.7 MB transcript parsed in ~140 ms, 6.8 MB in ~195 ms, 28 MB in ~570 ms, 38 MB in ~1.3 s, and a 60 MB one in ~2.3 s warm — nearly 7 s on the first call after a host restart. A status line that stalls for seconds reads as a hung terminal, and it stalls exactly in the long sessions where the numbers were getting interesting.

So check the size before you parse, and let the session block go quiet above a ceiling. Add this inside the chassis's `if [[ -z "$host_down" && -n "$tp" && -f "$tp" ]]` block, before the batched query:

```bash
TP_MAX=$(( 25 * 1024 * 1024 ))                                    # tune to your patience
tp_bytes=$( { stat -f%z "$tp" 2>/dev/null || stat -c%s "$tp" 2>/dev/null; } )   # BSD || GNU
sub_kb=$(du -sk "${tp%.jsonl}/subagents" 2>/dev/null | cut -f1)                   # cost reads these too
tp_bytes=$(( ${tp_bytes:-0} + ${sub_kb:-0} * 1024 ))
if [[ -n "$tp_bytes" && "$tp_bytes" -le "$TP_MAX" ]]; then
  esc_tp=${tp//\'/\'\'}
  # ... session widgets ...
fi
```

The subagents directory counts toward the size because `claude_session_cost` reads it: a 34 MB session file measured here sat beside 205 MB of subagent transcripts. Pick the ceiling from what your own transcripts cost, not from the number above — measure with `rql query "SELECT count(*) FROM claude_session('<path>')"` and watch the reported time. Above the ceiling the session segments simply don't render, which the chassis's self-guarding rule already makes safe. Nothing in `patterns-stdin.md` is affected: context fill, rate-limit dials, PR state, lines changed, the session clock and identity all arrive pre-computed on stdin and cost nothing to read, so a size-gated line still says plenty.

## cost — session spend

`$6.06`

What this session has cost so far, metered.

```sql
(SELECT round(sum(cost_usd), 2) FROM claude_session_cost('$esc_tp')) AS cost
```

Render: `seg+="  \$${cost}"`. Colour it past a personal threshold if that helps you notice.

## cache — prompt-cache hit ratio

`⛁ 94%`

The share of context tokens served from prompt cache instead of re-written. A falling ratio means cache expiries (session idle past the TTL) or heavy context churn — either way, money.

```sql
(SELECT round(100.0 * sum(cache_read_input_tokens)
        / nullif(sum(cache_read_input_tokens) + sum(cache_creation_input_tokens), 0))
 FROM claude_session_cost('$esc_tp')) AS cache_pct
```

## tools — tool-call count

`⚒ 34`

How many tool calls the session has made — a rough activity-per-turn gauge.

```sql
(SELECT count(DISTINCT tool_use_id) FROM claude_session('$esc_tp')
 WHERE block_type = 'tool_use') AS tool_calls
```

## spark — cost sparkline

`▃▃▃▃▃▄▃▇▄▄▄▃▃▃▅█`

The last 16 billed calls, each scaled against the dearest of them. Spikes are big turns; a rising right edge is a session getting more expensive per call.

```sql
(WITH c AS (SELECT cost_usd, timestamp FROM claude_session_cost('$esc_tp')
            ORDER BY timestamp DESC LIMIT 16),
      mx AS (SELECT max(cost_usd) AS m FROM c)
 SELECT string_agg(chr(9601 + least(7, (cost_usd / nullif(m, 0) * 7.99)::INT)), ''
                   ORDER BY timestamp)
 FROM c, mx) AS spark
```

A CTE inside a scalar subquery is valid DuckDB — this pastes into the batched query like any other column (verified live). Scale is per-window relative, not absolute: an all-quiet window still shows a full-height bar somewhere. An all-zero window renders empty and the segment disappears.

## spend-by-tool — context footprint per tool (extra row)

`Token spend - read 13k · Bash 4k · query 1k · Write 1k`

What each tool poured into the context: ≈ chars/4 of its call arguments plus returned results. This is the *honest* per-tool figure — per-turn input tokens are dominated by cache reads (the whole conversation re-sent every turn) and would attribute megatokens to every tool.

```sql
WITH s AS (SELECT * FROM claude_session('$esc_tp')),
     tt AS (SELECT split_part(u.tool_name, '__', -1) AS name,
                   (sum(length(coalesce(u.tool_input, ''))) + sum(length(coalesce(r.tool_result, '')))) // 4 AS tok
            FROM (SELECT DISTINCT tool_use_id, tool_name, tool_input FROM s WHERE block_type = 'tool_use') u
            LEFT JOIN (SELECT DISTINCT tool_use_id, tool_result FROM s WHERE block_type = 'tool_result') r USING (tool_use_id)
            GROUP BY 1)
SELECT string_agg(name || ' ' || CASE WHEN tok >= 1000000 THEN round(tok/1000000.0,1) || 'M'
                                      WHEN tok >= 1000    THEN (tok // 1000)::VARCHAR || 'k'
                                      ELSE tok::VARCHAR END,
                  ' · ' ORDER BY tok DESC)
FROM tt
```

Returns one value but earns its own dim row (`printf '\n%s…'`), not a main-line segment — it's long and variable. It also batches as a column if you prefer it inline-truncated.

## spend-by-model — dollars per model family

`fable $30.91  sonnet $0.85`

Which model billed the session. One entry for a single-model session; the split appears when a session spans models (a `/model` switch mid-conversation). Model ids collapse to their family name.

```sql
(SELECT string_agg(m || ' $' || printf('%.2f', usd), '  ' ORDER BY usd DESC)
 FROM (SELECT coalesce(nullif(regexp_extract(model, '(fable|mythos|opus|sonnet|haiku)', 1), ''), model) AS m,
              sum(cost_usd) AS usd
       FROM claude_session_cost('$esc_tp')
       GROUP BY 1)) AS by_model
```

## spend-by-sku — dollars per billing SKU

`⛁read $17.60  ⛁write $1.90  out $3.40  in $0.12`

Where the dollars actually went. Cache reads dominate *token* counts but bill at 0.1× the input rate or less; output is the priciest per token — this split is where "why is this session expensive" gets answered. The four `cost_*_usd` columns partition `cost_usd` exactly.

```sql
(SELECT printf('%.2f', coalesce(sum(cost_cache_read_usd),  0)) FROM claude_session_cost('$esc_tp')) AS sku_read,
(SELECT printf('%.2f', coalesce(sum(cost_cache_write_usd), 0)) FROM claude_session_cost('$esc_tp')) AS sku_write,
(SELECT printf('%.2f', coalesce(sum(cost_output_usd),      0)) FROM claude_session_cost('$esc_tp')) AS sku_out,
(SELECT printf('%.2f', coalesce(sum(cost_input_usd),       0)) FROM claude_session_cost('$esc_tp')) AS sku_in
```

Caveat: the per-SKU columns shipped mid-2026 — against an older host the query errors and the widget stays absent. Give this widget **its own query** rather than a seat in the main batch, or an old host takes the whole money segment down with it (the reference script shows the shape). Depth on the derivation: `help:///schema/functions/table/claude-session-cost.md`.

## prompts — messages you typed

`✉ 8`

A count of user text blocks. Approximate by nature: skill launches, hook payloads, and command output also write user-role text — the `NOT LIKE '<%'` filter drops the tagged ones but not all. Treat it as a trend, not a ledger.

```sql
(SELECT count(*) FROM claude_session('$esc_tp')
 WHERE type = 'user' AND role = 'user' AND block_type = 'text' AND text NOT LIKE '<%') AS prompts
```

## recent — recent sessions in this project (extra rows)

```
├ Review public landing page
├ Design RepoQL SaaS with MCP authentication
└ Research DBT and Jinja for RepoQL support
```

The last three conversations in this project — a glanceable "where was I". Separate query (multi-row); render with tree connectors (see `patterns-garnish.md` → rows).

```bash
slug=$(basename "$(dirname "$tp")"); sid=$(jqr '.session_id // empty')
recent=$(cd "$pdir" && "$RQL" query "SELECT left(coalesce(title,'(untitled)'),44) AS t \
  FROM list_claude_sessions() \
  WHERE path LIKE '%${slug}%' AND path NOT LIKE '%${sid}%' \
  ORDER BY modified_at DESC LIMIT 3" "${QOPTS[@]}" 2>/dev/null | tail -n +2)
while IFS= read -r t; do [[ -n "$t" ]] && ROWS+=("$t"); done <<<"$recent"
```

## What the transcript cannot give you

- **A $/h burn rate.** Tried and removed: the only available denominator is wall-clock span, which includes every minute the user was away — the figure tracks user presence, not model spend, so it is never representative. The spark widget covers "is this session getting expensive" honestly (per-call cost, no time denominator).
- **Thinking content.** Thinking blocks exist in the transcript but their text is stripped (only signatures remain) — a thinking-volume widget reads 0 forever. Verified live; don't build it. The stdin `.thinking.enabled` boolean is all there is.
- **Context-window fill.** Derivable only approximately; the stdin `.context_window.used_percentage` is pre-computed and authoritative — use `patterns-stdin.md` → context.
- **Cache/cost sums over raw `claude_session`.** Always aggregate from `claude_session_cost` (see cost basis above).
- **Every token that was billed.** Transcripts record a call when its response starts, so output tokens read low for calls with no completed record, and some calls leave no record at all. On a session that delegated heavily the derived cost was 81% of Claude Code's own total. Treat it as a floor there; depth in `help:///schema/functions/table/claude-session-cost.md`.
