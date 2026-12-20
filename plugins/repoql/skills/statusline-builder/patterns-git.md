---
description: "Git widgets — dirty count, ahead/behind upstream, last-commit age, commits today. Mostly plain git, so they work even when the host is down."
tags: [skill, statusline-builder, patterns, git, branch, dirty, upstream]
---

# Git Widgets

`dirty` reads the host's live working-copy view; the rest shell out to plain git — cheap, host-independent, so append them *outside* the chassis's host-gated branch and they keep working when the host is down. Rendered examples captured live.

## dirty — uncommitted files

`±3`

Working-copy files that differ from HEAD — the "you have local state" nudge.

```sql
(SELECT count(*) FROM git_status()) AS dirty
```

```bash
(( ${dirty:-0} > 0 )) && seg+="${YEL} ±${dirty}${RST}"
```

Host-independent fallback: `dirty=$(git -C "$pdir" status --porcelain 2>/dev/null | wc -l | tr -d ' ')`.

## sync — ahead/behind upstream

`↑5` · `↑2↓1`

Unpushed and unpulled commits against the tracking branch. Disappears when there is no upstream, shows nothing when even.

```bash
ab=$(git -C "$pdir" rev-list --left-right --count '@{upstream}...HEAD' 2>/dev/null)
if [[ -n "$ab" ]]; then
  behind=${ab%%[[:space:]]*}; ahead=${ab##*[[:space:]]}
  sync=""
  (( ahead  > 0 )) && sync+="↑${ahead}"
  (( behind > 0 )) && sync+="${RED}↓${behind}${RST}"
  [[ -n "$sync" ]] && seg+="  ${sync}"
fi
```

The left count is upstream-only commits (you are behind by them); the right is HEAD-only (ahead).

## age — last commit age

`⌚ 21h`

How stale HEAD is — a long-running session with an aging HEAD is a nudge to commit.

```bash
age=$(git -C "$pdir" log -1 --format=%cr 2>/dev/null | sed -E 's/^([0-9]+) ([a-z]).*/\1\2/')
[[ -n "$age" ]] && seg+="  ${DIM}⌚ ${RST}${age}"
```

The sed collapses "21 hours ago" to "21h" ("3 days ago" → "3d", "40 minutes ago" → "40m").

## today — commits today

`⇧ 5`

Today's commit count on the current branch — a small momentum meter.

```bash
n=$(git -C "$pdir" log --since=midnight --oneline 2>/dev/null | wc -l | tr -d ' ')
(( n > 0 )) && seg+="  ${DIM}⇧ ${RST}${n}"
```

## Branch name

Belongs to the identity segment (`patterns-stdin.md` → identity): `git -C "$pdir" branch --show-current`, with `.workspace.git_worktree` / `.worktree.branch` from stdin taking precedence inside worktree sessions.
