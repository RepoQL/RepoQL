---
description: "Rendering techniques — palette discipline, OSC 8 links, percentage bars, sparklines, extra rows with tree connectors, width-responsive layout, self-refresh."
tags: [skill, statusline-builder, patterns, garnish, ansi, osc8, sparkline, layout]
---

# Garnish — rendering techniques

Not widgets — the techniques that make widgets legible. Each is a fragment to lift.

## palette — colour discipline

```bash
DIM=$'\033[2m'; CYAN=$'\033[1;36m'; GREEN=$'\033[32m'; YEL=$'\033[33m'; RED=$'\033[31m'
LINK=$'\033[4;36m'; RST=$'\033[0m'
```

The convention that keeps a dense line readable: **values bright, labels and separators DIM**. One accent colour (here cyan) for the anchor segment; green/yellow/red reserved for meaning (good/attention/broken), never decoration. A rainbow line is a line nobody can scan.

## links — OSC 8 hyperlinks

`🔗 dashboard` (clickable)

```bash
O8=$'\033]8;;'; ST=$'\033\\'
line+="${O8}${url}${ST}${LINK}label${RST}${O8}${ST}"
```

iTerm2, Kitty, WezTerm, and recent Windows Terminal render the label clickable; terminals without support show the plain label — degradation is free.

## bar — percentage bars

`▰▰▰▱▱ 58%`

```bash
bar() {
  local pct=${1%.*} width=${2:-5} out="" i filled
  filled=$(( (pct * width + 50) / 100 ))
  for ((i = 0; i < width; i++)); do (( i < filled )) && out+="▰" || out+="▱"; done
  printf '%s %d%%' "$out" "$pct"
}
```

Five cells read at a glance; ten is a progress bar, not a status glyph.

## spark — sparklines

`▃▃▃▄▃▇▄▄▃▅█`

The block characters ▁▂▃▄▅▆▇█ are consecutive codepoints (U+2581–U+2588), so a value scaled to 0–7 maps with one addition. SQL-side: `chr(9601 + least(7, (value / nullif(max_value, 0) * 7.99)::INT))`, aggregated with `string_agg(…, '' ORDER BY …)` — the session `spark` widget is the worked example. The same arithmetic works in bash over any number list if the data doesn't come from SQL.

## rows — extra lines and tree connectors

```
main status line
├ ⟳ import fastapi · running · 62%
└ Token spend - read 13k · Bash 4k
```

Every stdout line after the first renders as its own row. Accumulate row strings, print the main line with **no trailing newline**, then the rows:

```bash
printf '%s' "$line"
n=${#ROWS[@]}
for ((i = 0; i < n; i++)); do
  (( i == n - 1 )) && c="└" || c="├"
  printf '\n%s %s %s%s' "$DIM" "$c" "${ROWS[$i]}" "$RST"
done
```

Rows are for detail that earns space only sometimes — live operations, per-tool spend, recent sessions. A permanently three-row status line is a dashboard squatting in your prompt.

## width — responsive layout

Claude Code sets `$COLUMNS` (≥ 2.1.153). Drop the garnish before the instruments:

```bash
if (( ${COLUMNS:-120} < 100 )); then imports_seg=""; spark=""; fi
```

Decide the drop order when assembling: variable-length trailers first, then decorations, never the segments the user picked the line for.

## tick — self-refreshing line

```json
"statusLine": { "type": "command", "command": "…", "refreshInterval": 5 }
```

Re-runs the script every 5 seconds instead of only per message — operation progress ticks, rate-limit resets count down. Set `--cache-seconds` in `QOPTS` to roughly the interval so refreshes are served from the host's query cache and stay nearly free.

## glyphs — what renders everywhere

Stick to widely-supported Unicode: `⛁ ⚒ ⎇ ● ⟳ ± ↑ ↓ ⌚ ⇧ ✉ ⇄ ▰ ▱ ▁–█`. Nerd-font glyphs are tofu for anyone without the font. Emoji work but some render double-width — check alignment in the target terminal before committing to them as column anchors.
