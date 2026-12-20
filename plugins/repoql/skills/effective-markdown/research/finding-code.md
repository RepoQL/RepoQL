---
description: How nine developers searched for existing code when they didn't know its name, from a fictional team's interviews and search logs.
tags: [research, code-search, reformulation, interviews]
---

# Finding code without knowing its name

Nine developers on one backend team opted in to a six-week study of searches in their monorepo. The study covered their command-line search tool. Searches inside the editor were outside the study.

## What happened when the name was missing?

All nine said they could look up an identifier they knew. When asked how they found where something was done, all nine described asking a colleague. Two separately described looking for an implementation, writing one and later discovering the original. Two mentioned difficulty searching across repositories.

> Team interviews, all nine participants, “Where is this done?” The notes have no session identifiers or count of successful lookups.

## How often did a query change?

Of 11,204 sessions, 41% included a sequence the study classified as a rewording. The median sequence was three queries long. In 18% of those sequences, the last query received no click.

> Six-week session log, all nine participants. The recorder grouped consecutive queries by text similarity or a click on the same result. It recorded one row per session in `sessions` and one per sequence in `rewordings`.

```sql
SELECT count(*), avg(CASE WHEN reworded THEN 1.0 ELSE 0 END) FROM sessions;
SELECT median(query_count), avg(CASE WHEN last_query_clicks = 0 THEN 1.0 ELSE 0 END)
FROM rewordings;
```

## Gaps

The recorder didn't ask what someone was looking for or whether they found it. A change of wording could also mark a change of subject. The two accounts of duplicate work can't be matched to individual searches.
