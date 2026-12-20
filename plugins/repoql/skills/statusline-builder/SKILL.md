---
name: statusline-builder
description: "Compose a personalized Claude Code status line from a menu of RepoQL-powered widgets — session cost, burn rate, cache hit ratio, context and rate-limit gauges, PR state, index health, live operations, git state. Shows the user what is possible, lets them pick, assembles and tests the script. Use when asked to set up, build, improve, customize, or extend a status line."
---

# Statusline Builder

A status line is a one-line dashboard under the Claude Code prompt: your script runs on every render, receives the live session as JSON on stdin, and every stdout line becomes a row. RepoQL turns it into a real instrument — the session transcript (cost, cache, per-tool spend) joins the indexed graph (engine state, live operations, imports, lint) and git, alongside everything Claude Code streams directly (context fill, rate limits, PR state).

You are not writing a script to a spec. You are helping someone assemble a personal instrument from parts they mostly don't know exist. The build lives or dies on one move: **show the menu before asking what they want** — nobody can want what they haven't seen.

Every widget in this skill's pattern files carries a rendered example, what it tells you, and a fragment verified against a live host. Compose them; don't re-derive them.

## The build

**1. Probe before offering.** Thirty seconds of reconnaissance decides which widgets are worth offering:

- Host reachable? `rql query "SELECT 1" --no-launch` from the project dir.
- Imports exist? (`SELECT count(*) FROM Filesystems WHERE scheme NOT IN ('file','help','concept','vocabulary')`) — no imports, don't lead with the imports widget. All four excluded schemes are RepoQL's own: the workspace, the docs, and the two repo-memory stores. Drop `vocabulary` from that list and a repo with zero imports probes as one.
- Upstream configured (`git rev-parse @{upstream}`)? Gates the sync widget. Lint annotations present? Gates the lint badge.
- **An existing `statusLine` in settings.json means you are extending, not replacing** — read their script first and carry its segments into the menu as already-picked.
- Rate-limit and PR widgets can't be probed statically — offer them with their conditions attached (Pro/Max subscription; open PR).

**2. Show the menu, then ask.** Present the presets below as rendered lines, plus the widget menu — then use your ask-the-user affordance: preset first, add/remove à la carte second (multi-select where available), and one taste question: strictly one line, or are detail rows welcome? Mention that examples here are monochrome and the real line is coloured.

**3. Read only the pattern files the selection needs.** The menu's File column says which.

**4. Assemble on the chassis.** Start from `skeleton.md` — the probe, options, parsing, and host-down hint are already right there, and its snap-in discipline says exactly where fragments land. Layout order: identity anchor left → session instruments (fixed width) → status light → links → variable-length trailers (imports, spend-by-tool) last, so growth never pushes instruments off-screen.

**5. Test before wiring.** The synthetic-stdin harness is in `skeleton.md`. Rehearse what the line will actually meet: a fresh session (empty transcript path), the host down, and — if selected — no upstream, no PR. Run it and show the user the output before touching settings.

**6. Wire and hand over.** Point settings.json at the script — project-level `.claude/settings.json` travels with the repo; `~/.claude/settings.json` follows the user everywhere:

```json
{ "statusLine": { "type": "command", "command": "$CLAUDE_PROJECT_DIR/scripts/your-statusline.sh" } }
```

Optional settings: `padding` (horizontal inset), `refreshInterval` (seconds — add it when they picked ops or limits; see garnish → tick), `hideVimModeIndicator`. A separate `subagentStatusLine` config styles per-subagent rows. Hand over with a one-line map of which fragment renders which segment, so they can tweak without you.

## The menu

Presets are starting points, not bundles — every selection is à la carte after the first pick.

**minimal** — just enough to trust
`Fable · RepoQL.Core ⎇ main ±3 · ● ready`

**accountant** — where the money goes
`Fable · RepoQL.Core · $6.06 ⛁ 94% ▃▃▄▃▇▅█ · ● ready`
`├ Spend - fable $6.06  ·  ⛁read $3.90  ⛁write $1.10  out $0.94  in $0.12`

**pilot** — the gauges that gate a heavy day
`Fable ⚡high · ▰▰▰▱▱ 58% · 5h 42% · 7d 61% · ⇄ #123 approved · ● ready`

**operator** — what the index is doing right now (pairs with `refreshInterval`)
`Fable · RepoQL.Core ±3 · ● embedding 45% · 🔗 dashboard · 📦 fastapi aspire`
`├ ⟳ import fastapi · running · 62% · 812/1310 · 74s`

**kitchen sink** — most of it at once: `reference-statusline.md`, copy and prune.

| Widget | Looks like | Tells you | File |
|---|---|---|---|
| cost | `$6.06` | metered session spend | patterns-session.md |
| cache | `⛁ 94%` | prompt-cache hit ratio | patterns-session.md |
| tools | `⚒ 34` | tool calls this session | patterns-session.md |
| spark | `▃▃▄▃▇▅█` | cost shape, last 16 calls | patterns-session.md |
| spend-by-tool | `read 13k · Bash 4k` (row) | context footprint per tool | patterns-session.md |
| spend-by-model | `fable $30.91  sonnet $0.85` | dollars per model | patterns-session.md |
| spend-by-sku | `⛁read $17.60 ⛁write $1.90` | dollars per billing SKU | patterns-session.md |
| prompts | `✉ 8` | messages typed (approx.) | patterns-session.md |
| recent | 3 rows of titles | recent sessions here | patterns-session.md |
| context | `▰▰▰▱▱ 58%` | context-window fill | patterns-stdin.md |
| limits | `5h 42% · 7d 61%` | Pro/Max rate-limit burn | patterns-stdin.md |
| pr | `⇄ #123 approved` | open PR, clickable | patterns-stdin.md |
| delta | `+120/-45` | lines changed this session | patterns-stdin.md |
| clock | `⏱ 2h15m · api 28%` | duration and API share | patterns-stdin.md |
| identity | `Fable ⚡high · RepoQL.Core ⎇ main` | model, effort, project, branch | patterns-stdin.md |
| status | `● ready` / `● embedding 45%` | the honest index state | patterns-index.md |
| ops | `⟳ import … · 62%` (rows) | live index operations | patterns-index.md |
| imports | `📦 fastapi aspire` | imported repos, by readiness | patterns-index.md |
| dashboard | `🔗 dashboard` | clickable live dashboard | patterns-index.md |
| size | `4k files · 15M tok` | what the index holds | patterns-index.md |
| lint | `⚠ 12` | indexed error/warning counts | patterns-index.md |
| dirty | `±3` | uncommitted files | patterns-git.md |
| sync | `↑5↓2` | ahead/behind upstream | patterns-git.md |
| age | `⌚ 21h` | last-commit age | patterns-git.md |
| today | `⇧ 5` | commits today | patterns-git.md |

Rendering techniques — palette discipline, OSC 8 links, bars, sparklines, detail rows, width-responsive layout, self-refresh, glyph safety — live in `patterns-garnish.md`.

## The contract

What Claude Code gives the script (verified against the statusline docs, July 2026; authoritative list: `https://code.claude.com/docs/en/statusline.md`):

| stdin field | Notes |
|---|---|
| `.model.{id,display_name}`, `.workspace.{current_dir,project_dir,added_dirs}`, `.cwd`, `.session_id`, `.transcript_path`, `.version`, `.output_style.name` | always present |
| `.cost.{total_cost_usd,total_duration_ms,total_api_duration_ms,total_lines_added,total_lines_removed}` | always; cost is Claude Code's own running total (see honest numbers) |
| `.context_window.{used_percentage,remaining_percentage,current_usage,…}` | always, but null before the first API call and right after /compact |
| `.rate_limits.{five_hour,seven_day}.{used_percentage,resets_at}` | Pro/Max subscribers only |
| `.pr.{number,url,review_state}` | only while a PR is open for the branch |
| `.effort.level`, `.session_name`, `.workspace.repo.*`, `.workspace.git_worktree`, `.worktree.*`, `.agent.name`, `.vim.mode`, `.exceeds_200k_tokens`, `.thinking.enabled` | conditional — guard everything with `// empty` |

Rendering: each stdout line is a row; ANSI colours and OSC 8 work; `$COLUMNS`/`$LINES` are set; renders are debounced ~300ms and an in-flight run is cancelled by the next; the line hides during menus and permission prompts. The script must be fast and side-effect-free.

## The rules (each one is a scar)

1. **Never let the status line launch a host.** A second host on the same DuckDB file corrupts it. Every query carries `--no-launch`; the chassis probes once and renders a red recovery hint when down — a blank status line looks broken.
2. **`rql` wants the SQL positional FIRST, then options.** Build options as a suffix array (`QOPTS`) and append.
3. **Cache rapid re-renders.** `--cache-seconds N` serves identical queries from host memory; size N to the render cadence (or `refreshInterval`).
4. **The header row always comes.** Even a 1×1 result prints its column name first — slice with `tail -n1` (single row) or `tail -n +2` (multi-row), and `2>/dev/null` the summary headline that goes to stderr. (An older version of this skill claimed bare-scalar output; that is wrong against current `rql` — verified live.)
5. **Parse the TSV through `\037`.** Tab is IFS-whitespace, so `IFS=$'\t' read` collapses empty (NULL) fields and silently shifts every later column. `tr $'\t' $'\037'` first, then `IFS=$'\037' read`.
6. **One batched query.** Per-render process spawns are the latency budget — every single-value widget is a `(SELECT …) AS name` column in ONE query (a CTE inside a scalar subquery is fine, verified). Only multi-row widgets (ops, recent, spend-by-tool) earn their own query. Bonus: values that share a query can never disagree on screen.
7. **Report honest numbers.** A metric you can't defend is worse than no metric. The load-bearing cases: derived cost vs Claude Code's own total — `claude_session_cost` and stdin `.cost.total_cost_usd` share cache-write multiples, but the derived figure reads lower wherever the transcripts miss tokens, and differs either way wherever Claude Code applies a pricing adjustment it does not, so show one and know which (patterns-session.md, cost basis); per-tool spend is context footprint, never summed input tokens (~1000× inflation); index state is `engine_status.state`, never a bare percent that reads 100 over failed files (patterns-index.md → status); thinking volume is unmeasurable — transcripts strip thinking text; prompts is approximate. Label derived figures for what they are.
8. **Fixed-width before variable-length.** Imports and spend-by-tool grow; they trail, or they push your instruments off-screen.
9. **The PATH binary goes stale** (RepoQL developers only). `deploy.ps1` does not update the `rql` on PATH that the status line shells out to; refresh it after a deploy or the line runs the old build — on macOS re-sign after a raw copy: `cp artifacts/publish/rql ~/.local/bin/rql && codesign --force --sign - ~/.local/bin/rql`.

## Did it land?

- Did the user pick something they didn't know was possible? If the menu held no surprise for them, you showed too little of it.
- Can every number on the line be defended when someone asks why it disagrees with another source?
- Did you watch it render sanely in all the states it will meet — host down, fresh session, no upstream, no subscription?
- Does a render finish fast — one batched query, bounded extras, cache window sized to cadence?
- Could the user adjust a segment tomorrow without you, from the fragment map you handed over?

*If a widget's number can't be defended, it doesn't ship; if the menu didn't surprise the user, you didn't show enough of it.*
