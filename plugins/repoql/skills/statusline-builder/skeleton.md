---
description: "The chassis — the minimal scaffold every status line starts from. Widgets snap in: stdin widgets read jqr vars, SQL widgets paste as columns into the one batched query, detail widgets append to ROWS."
tags: [skill, statusline-builder, skeleton, chassis, bash]
---

# The Chassis

Every build starts here. It already embodies the rules from SKILL.md — the host probe, `--no-launch`, options as a suffix array, header slicing, the `\037` TSV parse, the host-down hint. Widgets snap in at three marked points; nothing else should need touching.

```bash
#!/usr/bin/env bash
# Assembled by statusline-builder — widgets: <list what you put in>
set -uo pipefail
RQL=${RQL:-rql}                     # override with RQL=/path/to/rql if not on PATH
input=$(cat)
jqr() { jq -r "$1" <<<"$input" 2>/dev/null; }

pdir=$(jqr '.workspace.project_dir // .cwd // "."'); proj=$(basename "$pdir")
tp=$(jqr '.transcript_path // empty')

DIM=$'\033[2m'; CYAN=$'\033[1;36m'; GREEN=$'\033[32m'; YEL=$'\033[33m'; RED=$'\033[31m'
LINK=$'\033[4;36m'; RST=$'\033[0m'; O8=$'\033]8;;'; ST=$'\033\\'
QOPTS=(--no-launch --cache-seconds 3)

seg=""; ROWS=(); host_down=""

# Never let a status line launch a host — probe, and say so when it's down.
host_err=$(cd "$pdir" 2>/dev/null && "$RQL" query "SELECT 1" "${QOPTS[@]}" 2>&1 >/dev/null)
[[ "$host_err" == *"No host is running"* ]] && host_down=1

##### 1. stdin widgets — jqr fields into segments (work host-up or host-down) #####
# <paste fragments from patterns-stdin.md / identity here>

if [[ -z "$host_down" && -n "$tp" && -f "$tp" ]]; then
  esc_tp=${tp//\'/\'\'}

  ##### 2. SQL widgets — ONE batched query; each widget is one column #####
  row=$(cd "$pdir" && "$RQL" query "SELECT \
      1 AS ok \
      /* , (SELECT …) AS cost  — paste columns, comma-first */" \
    "${QOPTS[@]}" 2>/dev/null | tail -n1 | tr $'\t' $'\037')
  IFS=$'\037' read -r ok <<<"$row"   # var list mirrors column order, always
  # <render the parsed vars into $seg, per each pattern's Render line>

  ##### 3. detail widgets — their own queries, rows into ROWS #####
  # <ops / spend-by-tool / recent — paste from their pattern files>
fi

##### assemble #####
line="<identity segment>${seg}"
if [[ -n "$host_down" ]]; then
  line+="  ${RED}● host down · starts on next rql tool use, or: rql serve${RST}"
fi
printf '%s' "$line"                  # main row: no trailing newline
n=${#ROWS[@]}
for ((i = 0; i < n; i++)); do
  (( i == n - 1 )) && c="└" || c="├"
  printf '\n%s %s %s%s' "$DIM" "$c" "${ROWS[$i]}" "$RST"
done
```

## Snap-in discipline

- **Column ↔ variable order.** The `read` list must mirror the column list exactly; every added column adds a variable in the same position. A NULL column arrives as an empty string — that's why the `\037` translation exists (tab-as-IFS would collapse it and shift every later column).
- **Comma-first columns.** Appending `, (SELECT …) AS x` lines keeps the batched query diffable as widgets come and go.
- **Segments guard themselves.** Every widget renders only when its data exists (`[[ -n "$x" ]]`, `(( x > 0 ))`) — an absent widget is silence, not a `0` or an empty label.
- **git widgets** (except `dirty`) are host-independent — paste them in section 1, not inside the host gate.

## Test it before wiring it

Feed a synthetic stdin payload — no Claude Code needed:

```bash
printf '{"model":{"display_name":"Test"},"workspace":{"project_dir":"%s"},"transcript_path":"%s","cost":{"total_lines_added":3,"total_lines_removed":1},"context_window":{"used_percentage":58}}' \
  "$PWD" "$HOME/.claude/projects/<project-slug>/<recent-session>.jsonl" | bash your-statusline.sh
```

Then rehearse the failure modes the line will actually meet: a fresh session (`"transcript_path":""`), and the host down (run it from a directory with no host). Both must render something sane — a blank status line looks broken.
