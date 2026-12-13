---
description: "Live-session widgets from Claude Code's stdin JSON — context gauge, rate-limit dials, PR badge, lines changed, session clock, identity — no RepoQL query required."
tags: [skill, statusline-builder, patterns, stdin, context-window, rate-limits, pr]
---

# Live-Session Widgets — from stdin JSON

Claude Code pipes these on every render; no host, no query — just `jqr` (the chassis's jq helper) into variables. Conditional fields (`rate_limits`, `pr`, `effort`, `session_name`, `workspace.repo`) are simply absent when they don't apply — every fragment guards with `// empty` and skips silently, so the widget disappears rather than lying. Field list verified against the statusline docs (July 2026); when a field seems missing, check `https://code.claude.com/docs/en/statusline.md` — the contract grows over time.

Rendered examples here are illustrative (stdin can't be captured outside a live render); the jq extraction of every field below was tested against a synthetic payload.

## context — context-window gauge

`▰▰▰▱▱ 58%`

How full the context is. `used_percentage` is pre-computed by Claude Code from input-side tokens (input + cache creation + cache read; output excluded) — use it rather than deriving your own, and note it is `null` before the first API call and right after `/compact`.

```bash
ctx=$(jqr '.context_window.used_percentage // empty')
if [[ -n "$ctx" && "$ctx" != "null" ]]; then
  c=${ctx%.*}
  (( c < 60 )) && cc=$GREEN || { (( c < 85 )) && cc=$YEL || cc=$RED; }
  seg+="  ${cc}$(bar "$c")${RST}"
fi
```

`bar` comes from `patterns-garnish.md`. For a numeric-only version drop the bar: `seg+="  ${cc}⌸ ${c}%${RST}"`.

## limits — rate-limit dials

`5h 42% · 7d 61%`

Subscription burn for Claude Pro/Max users — the two windows that actually gate a heavy day. Absent entirely for API-key billing, and absent until the first API response.

```bash
l5=$(jqr '.rate_limits.five_hour.used_percentage // empty')
l7=$(jqr '.rate_limits.seven_day.used_percentage // empty')
if [[ -n "$l5" ]]; then
  seg+="  ${DIM}5h ${RST}${l5%.*}%"
  [[ -n "$l7" ]] && seg+="${DIM} · 7d ${RST}${l7%.*}%"
fi
```

Variant — countdown to the 5-hour reset (`resets_at` is Unix epoch seconds):

```bash
rst=$(jqr '.rate_limits.five_hour.resets_at // empty')
[[ -n "$rst" ]] && seg+="${DIM} ↺ $(( (rst - $(date +%s)) / 60 ))m${RST}"
```

Colour-code like the context gauge if you tend to hit the ceiling.

## pr — pull-request badge

`⇄ #123 approved`

The open PR for the current branch, coloured by review state, clickable (OSC 8) straight to GitHub. Present only while a PR is open; `review_state` can be absent independently.

```bash
prn=$(jqr '.pr.number // empty'); pru=$(jqr '.pr.url // empty'); prs=$(jqr '.pr.review_state // empty')
if [[ -n "$prn" ]]; then
  case "$prs" in approved) pc=$GREEN ;; changes_requested) pc=$RED ;; *) pc=$YEL ;; esac
  seg+="  ${O8}${pru}${ST}${pc}⇄ #${prn}${prs:+ ${prs}}${RST}${O8}${ST}"
fi
```

## delta — lines changed

`+120/-45`

Lines added and removed this session — the session's footprint on the tree.

```bash
la=$(jqr '.cost.total_lines_added // 0'); lr=$(jqr '.cost.total_lines_removed // 0')
(( la + lr > 0 )) && seg+="  ${GREEN}+${la}${RST}${DIM}/${RST}${RED}-${lr}${RST}"
```

## clock — session duration and API share

`⏱ 2h15m · api 28%`

Wall-clock time since the session started, and what fraction of it was spent waiting on the API — a high share means the session is model-bound, a low one means it's waiting on you.

```bash
ms=$(jqr '.cost.total_duration_ms // 0'); api=$(jqr '.cost.total_api_duration_ms // 0')
if (( ms > 60000 )); then
  s=$(( ms / 1000 ))
  (( s >= 3600 )) && dur="$(( s / 3600 ))h$(( s % 3600 / 60 ))m" || dur="$(( s / 60 ))m"
  seg+="  ${DIM}⏱ ${RST}${dur}${DIM} · api $(( api * 100 / ms ))%${RST}"
fi
```

## identity — who, where, how

`Fable ⚡high · RepoQL.Core ⎇ main`

The anchor segment most lines open with: model, effort level, project, branch. Compose from what you care about.

```bash
model=$(jqr '.model.display_name // "?"')
effort=$(jqr '.effort.level // empty')          # absent when the model has no effort dial
style=$(jqr '.output_style.name // empty')      # non-default output style is worth surfacing
sname=$(jqr '.session_name // empty')           # set via /rename or --name
branch=$(git -C "$pdir" branch --show-current 2>/dev/null)
seg="${CYAN}${model}${RST}${effort:+ ${DIM}⚡${effort}${RST}}${DIM} · ${RST}${sname:-$proj}${branch:+${DIM} ⎇ ${RST}${branch}}"
```

## Also on stdin, no fragment needed

| Field | Worth knowing |
|---|---|
| `.workspace.repo.{host,owner,name}` | Repo identity parsed from `origin` — build a clickable repo link |
| `.workspace.added_dirs` | Extra working directories added via /add-dir |
| `.exceeds_200k_tokens` | Boolean — a loud `⚠ 200k+` when true is a kindness |
| `.vim.mode` | NORMAL/INSERT/…; `hideVimModeIndicator: true` in settings suppresses Claude Code's own indicator if yours replaces it |
| `.agent.name` | Present under `--agent` — label agent sessions |
| `.context_window.current_usage` | Per-component token breakdown (input/output/cache split); null after /compact until the next response |
| `.version`, `.session_id`, `.transcript_path` | Plumbing — the transcript path feeds every widget in `patterns-session.md` |
