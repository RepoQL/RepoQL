---
description: How a fictional team saw, opened and checked search results, from the tool, its logs and interviews.
tags: [research, code-search, result-order, trust]
---

# Inspecting search results

The same nine developers who described [looking for existing code](finding-code.md) also described how they chose which matches to open.

## What appeared first?

The team's wrapper around ripgrep sorted matches by file path. Seven of the nine developers said scrolling beyond the first screen was routine.

> Wrapper listing supplied with the study, `results.sql`, final clause `ORDER BY path`. Team interviews, “Reading the list”, all nine participants.

Among sessions that ended in a click, 63% ended with a click below the first screen.

> Six-week command-line log for all nine developers in the monorepo. The recorder counted rows visible before scrolling in each session.

```sql
SELECT avg(CASE WHEN last_click_row > visible_rows THEN 1.0 ELSE 0 END)
FROM sessions WHERE ended_in_click;
```

## Could people check why something matched?

Two of the nine had tried a cloud search product on public code. Both stopped using it within a month. Both said they couldn't tell why it returned a result. One put it this way.

> “It found things, but I couldn't tell why, so I couldn't tell when it missed.”
>
> Team interviews, “The cloud trial”, one of the two participants who tried the product.

## Gaps

The log records which result someone opened. It doesn't record whether that result helped. The interviews included no other users of the cloud product, and the trial didn't measure its accuracy.
