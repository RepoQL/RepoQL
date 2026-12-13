---
description: "The complete, working kitchen-sink status line — every rule applied, most widgets composed. Copy it whole, or read it to see how an assembled line hangs together."
tags: [skill, statusline-builder, reference, kitchen-sink, bash, example]
---

# Reference: the kitchen-sink status line

A full, working assembly — cost, cache ratio, tool count, dirty files, engine light, dashboard link, imports by readiness, per-tool spend row, live-operation rows. This is the **kitchen sink** preset from SKILL.md, and the ancestor every pattern in this skill was distilled from. Copy the block to `scripts/your-statusline.sh` and prune, or build up from `skeleton.md` instead — for a personalized line, building up usually ends cleaner than pruning down. It is a snapshot; the living copy is `scripts/claude-statusline.sh` in the RepoQL.Core repo.

Every rule in SKILL.md is applied here: the host-down probe with a recovery hint, `--no-launch --cache-seconds` as a *suffix* array, header slicing, the `\037` TSV parse, the honest context-footprint metric, `engine_status.state` as the status word, fixed-before-variable layout, and the OSC 8 dashboard link.

```bash
#!/usr/bin/env bash
# RepoQL-powered Claude Code status line.
#
# Claude Code hands this script the live session JSON on stdin (including the
# absolute transcript_path). A few RepoQL queries then blend the session
# transcript with the indexed graph — surfacing things Claude Code does NOT expose:
#   - derived USD cost (per-model rates)        [claude_session()]
#   - prompt-cache hit ratio                    [claude_session()]
#   - tool-call count (a rough activity/turn gauge) [claude_session()]
#   - per-tool context footprint (second line)  [claude_session()]
#   - uncommitted working-copy files (±N)       [git_status()]
#   - live status: running op % / embedding %   [Operations + engine_status]
#   - imported repos, coloured by readiness     [Filesystems.embed_pct]
#   - a clickable link to the live dashboard    [dashboard_url()]
# Any in-progress operations are listed one-per-line below the status line
# (Claude Code renders each stdout line as a separate row)        [Operations]
#
# jq is used ONLY to read Claude Code's stdin JSON — claude_session() needs the
# transcript_path as a literal, so it must be extracted before the query. Each
# query returns tab-separated rows (summary goes to stderr), parsed with `read`
# after translating tabs to \037 (a non-whitespace separator that survives
# empty fields); no jq on the rql output.
#
# Configure in settings.json:
#   "statusLine": { "type": "command", "command": "/abs/path/to/claude-statusline.sh" }
set -uo pipefail

RQL=${RQL:-rql}   # override with RQL=/path/to/rql if not on PATH
input=$(cat)

# Colours / link sequences (defined early — the query loops below use them).
DIM=$'\033[2m'; CYAN=$'\033[1;36m'; GREEN=$'\033[32m'; YEL=$'\033[33m'; RED=$'\033[31m'
LINK=$'\033[4;36m'; RST=$'\033[0m'
O8=$'\033]8;;'; ST=$'\033\\'      # OSC 8 hyperlink introducer + string terminator

jqr() { jq -r "$1" <<<"$input" 2>/dev/null; }

model=$(jqr '.model.display_name // "?"')
pdir=$(jqr '.workspace.project_dir // .cwd // .'); pdir=${pdir:-.}
proj=$(basename "$pdir")
branch=$(jqr '.workspace.git_worktree // .worktree.branch // empty')
tp=$(jqr '.transcript_path // empty')

rql_seg=""; status=""; dashboard=""; imports_seg=""; tools_breakdown=""; dirty=0; ops_status=""; OPLINES=(); host_diag=""

# Probe the host up front so a down host shows a recovery hint, not a blank line.
# --no-launch never spawns one; when none is running rql writes "No host is running…"
# to stderr and exits non-zero. A warming-but-reachable host is NOT down — the probe
# connects and the real queries below wait for it.
host_err=$(cd "$pdir" 2>/dev/null && "$RQL" query "SELECT 1" --no-launch 2>&1 >/dev/null)
if [[ "$host_err" == *"No host is running"* ]]; then
  host_diag="host down · starts on next rql tool use, or run: rql serve"
elif [[ -n "$tp" && -f "$tp" ]]; then
  esc_tp=${tp//\'/\'\'}
  # Run from the project dir so rql connects to THIS repo's host (git_status,
  # indexing_registry, mounts and dashboard_url are host-scoped); claude_session
  # reads the absolute transcript path regardless of cwd.

  # Every query below carries these options (note: rql wants the SQL positional
  # FIRST, then options): --no-launch so the status line can NEVER spawn a host
  # (a second host on the same DuckDB file corrupts it), and --cache-seconds so
  # rapid re-renders of an unchanged prompt are served from the host's cache.
  # When no host is running each query returns empty and the segments stay blank.
  QOPTS=(--no-launch --cache-seconds 3)

  # --- Session metrics + idle status + dashboard URL (one row) ---
  # cost/cache come from claude_session_cost, the deduped per-call set: a single billed call is
  # written as several byte-identical streamed records, so summing over claude_session
  # over-counts — and claude_session is the main conversation alone, while the macro also
  # counts the calls subagents made. cost is the metered figure (1-hour cache writes at 2x
  # input). tools dedup by tool_use_id.
  data=$(cd "$pdir" 2>/dev/null && "$RQL" query "\
    WITH s AS (SELECT * FROM claude_session('$esc_tp')), \
         calls AS (SELECT cost_usd AS cost, cache_read_input_tokens AS cr, \
                          cache_creation_input_tokens AS cw \
                   FROM claude_session_cost('$esc_tp')), \
         tt AS (SELECT split_part(u.tool_name,'__',-1) AS name, \
                       (sum(length(coalesce(u.tool_input,''))) + sum(length(coalesce(r.tool_result,'')))) // 4 AS in_tok \
                FROM (SELECT DISTINCT tool_use_id, tool_name, tool_input FROM s WHERE block_type='tool_use') u \
                LEFT JOIN (SELECT DISTINCT tool_use_id, tool_result FROM s WHERE block_type='tool_result') r USING (tool_use_id) \
                GROUP BY split_part(u.tool_name,'__',-1)) \
    SELECT round((SELECT coalesce(sum(cost),0) FROM calls),2)            AS cost, \
           (SELECT count(DISTINCT tool_use_id) FROM s WHERE block_type='tool_use') AS tools, \
           (SELECT coalesce(sum(cr),0) FROM calls)                       AS cr, \
           (SELECT coalesce(sum(cw),0) FROM calls)                       AS cw, \
           (SELECT count(*) FROM git_status())                           AS dirty, \
           coalesce((SELECT CASE WHEN state = 'embedding' THEN 'embedding ' || semantic_percent || '%' \
                                 WHEN state = 'indexing'  THEN 'indexing' \
                                 WHEN failed > 0          THEN 'ready · ' || failed || ' failed' \
                                 ELSE 'ready' END \
                     FROM engine_status), 'ready')                      AS status, \
           coalesce((SELECT dashboard_url()), '')                        AS dashboard, \
           coalesce((SELECT string_agg(name || ' ' || \
                       CASE WHEN in_tok >= 1000000 THEN round(in_tok/1000000.0,1) || 'M' \
                            WHEN in_tok >= 1000    THEN round(in_tok/1000.0)::BIGINT || 'k' \
                            ELSE in_tok::VARCHAR END, '  ·  ' ORDER BY in_tok DESC) \
                     FROM tt), '')                                       AS tools_breakdown" \
    "${QOPTS[@]}" 2>/dev/null | tail -n1 | tr $'\t' $'\037')
  if [[ "$data" == *$'\037'* ]]; then
    IFS=$'\037' read -r cost tools cr cw dirty status dashboard tools_breakdown <<<"$data"
    cost=$(awk -v c="${cost:-0}" 'BEGIN{printf "%.2f",c}')
    hit=$(awk -v r="${cr:-0}" -v w="${cw:-0}" 'BEGIN{t=r+w; printf "%d",(t>0?100*r/t:0)}')
    rql_seg="  \$$cost  ⛁ ${hit}%  ⚒ ${tools}"
  fi

  # --- In-progress operations: ONE query drives BOTH the busy status (its first /
  #     primary row) and the per-op detail lines, so the two can never disagree. ---
  ops_raw=$(cd "$pdir" 2>/dev/null && "$RQL" query "\
    SELECT (CASE kind WHEN 'sweep' THEN 'indexing' WHEN 'import' THEN 'importing' \
                      WHEN 'reindex' THEN 'reindexing' ELSE kind END)      AS verb, \
           kind, coalesce(scope,'') AS scope, state, \
           coalesce(round(ready_percent)::BIGINT::VARCHAR,'')              AS pct, \
           indexed, total, coalesce(round(runtime_s)::BIGINT::VARCHAR,'')  AS secs \
    FROM Operations WHERE NOT is_terminal \
    ORDER BY (state='running') DESC, total DESC NULLS LAST, runtime_s DESC NULLS LAST" \
    "${QOPTS[@]}" 2>/dev/null | tail -n +2 | tr $'\t' $'\037')
  while IFS=$'\037' read -r verb kind scope state pct indexed total secs; do
    [[ -n "$verb" ]] || continue
    [[ -n "$ops_status" ]] || { status="${verb}${pct:+ ${pct}%}"; ops_status=1; }
    op="⟳ ${kind}${scope:+ ${scope}} · ${state}${pct:+ · ${pct}%}"
    [[ "${total:-0}" -gt 0 ]] && op+=" · ${indexed}/${total}"
    [[ -n "$secs" ]] && op+=" · ${secs}s"
    OPLINES+=("$op")
  done <<<"$ops_raw"

  # --- Imported repos, coloured by embedding readiness (green = fully embedded) ---
  imports_raw=$(cd "$pdir" 2>/dev/null && "$RQL" query "\
    SELECT split_part(id, '/', -1) AS name, round(embed_pct)::BIGINT AS pct \
    FROM Filesystems \
    WHERE scheme NOT IN ('file', 'help', 'concept') AND file_count > 0 \
    ORDER BY name" \
    "${QOPTS[@]}" 2>/dev/null | tail -n +2 | tr $'\t' $'\037')
  while IFS=$'\037' read -r name pct; do
    [[ -n "$name" ]] || continue
    [[ "${pct:-0}" -ge 100 ]] && nc=$GREEN || nc=$YEL
    imports_seg+="${imports_seg:+${DIM}, ${RST}}${nc}${name}${RST}"
  done <<<"$imports_raw"
fi

# --- Assemble ---
line="${CYAN}${model}${RST}${DIM} · ${RST}${proj}"
if [[ -n "$branch" ]]; then
  line+="${DIM} ⎇ ${RST}${branch}"
  (( ${dirty:-0} > 0 )) && line+="${YEL} ±${dirty}${RST}"
fi
line+="${GREEN}${rql_seg}${RST}"
if [[ -n "$host_diag" ]]; then
  line+="${DIM}  ${RST}${RED}● ${host_diag}${RST}"
elif [[ -n "$status" ]]; then
  [[ "$status" == ready* ]] && sc=$GREEN || sc=$YEL
  line+="${DIM}  ${RST}${sc}● ${status}${RST}"
fi
# Dashboard before imports: the repo list is variable-length and can push the rest
# off-screen, so the clickable link stays close to the fixed-width left side.
# OSC 8 hyperlink — renders the word "dashboard" as a clickable link to the live URL.
[[ -n "$dashboard" ]] && line+="${DIM}  🔗 ${RST}${O8}${dashboard}${ST}${LINK}dashboard${RST}${O8}${ST}"
[[ -n "$imports_seg" ]] && line+="${DIM}  📦 ${RST}${imports_seg}"
printf '%s' "$line"

# Second line: every tool used this session and its context footprint — the
# approximate tokens (≈chars/4) each tool's call arguments plus returned results
# poured into the context. This is the honest per-tool spend: a big Read or Bash
# costs you its output, a big Write/Edit costs you its input. (Deliberately NOT the
# per-turn input tokens — those are dominated by cache reads, i.e. the whole context
# re-sent every turn, which would attribute tens of millions to every tool.)
[[ -n "$tools_breakdown" ]] && printf '\n%s  Token spend - %s%s' "$DIM" "$tools_breakdown" "$RST"

# Detail lines for any in-progress operations, one per row, tree-connected.
n=${#OPLINES[@]}
for (( i = 0; i < n; i++ )); do
  (( i == n - 1 )) && conn="└" || conn="├"
  printf '\n%s %s %s%s' "$DIM" "$conn" "${OPLINES[$i]}" "$RST"
done
```
