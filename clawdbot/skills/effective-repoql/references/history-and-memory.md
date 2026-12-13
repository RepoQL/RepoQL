---
description: "Find why a symbol changed, map evidence to a durable source address, recall prior discoveries, or preserve a useful local term or invariant."
tags: [effective-repoql, history, blame, memory, provenance]
---

# Recover a change's reason or a previous discovery

Use the exact symbol URI you already have; the history and blame modifiers operate at that scope.

| Question | Call |
|---|---|
| Which changes built this behavior? | `repoql_read(uriGlob="<symbol-uri> => history", tokenBudget=1800)` |
| Which changes concern this topic? | `repoql_read(uriGlob="<source-scope> => history: <topic>", tokenBudget=1800)` |
| Who last changed these lines? | `repoql_read(uriGlob="<symbol-uri> => blame", tokenBudget=1800)` |
| What differs in the working copy? | `repoql_read(uriGlob="<source-scope> => changes", tokenBudget=1800)` |
| Where is this evidence on disk or GitHub? | `repoql_read(uriGlob="<uri> => where", tokenBudget=600)` |
| What has a previous session learned here? | `repoql_read(uriGlob="<source-glob> => concepts", tokenBudget=1500)` |

Replace angle-bracket inputs with your addresses/topics. A `HEAD` web link is movable; use the actual commit SHA and verified source span when evidence must remain reproducible. For joins with history, ask help for the relevant git table function. [Read](help:///tools/read.md) owns the modifier contract.

If history reports unavailable, `history=true` only establishes configuration. Blame may still work. Use the underlying Git checkout if the required history evidence is unavailable through RepoQL; an empty history result alone cannot prove that code never changed.

## Preserve something the next session would otherwise rediscover

| Knowledge | Capture |
|---|---|
| The repository's term and the borrowed words that lead to it | `capture_vocabulary` |
| A reusable invariant, its evidence, scope, and invalidation conditions | `capture_concept` |
| A dated measurement, transient failure, or investigation transcript | The investigation record, rather than permanent memory |

[Capture concept](help:///tools/capture-concept.md) owns the capsule contract. Verify a new capture at its returned URI; search recall can lag while indexing is pending. Do not duplicate it merely because semantic discovery has not surfaced it yet.
