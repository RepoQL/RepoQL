---
description: "Find an implementation, read its exact body, or recover from an empty or partial result. Choose the next call from the address or symptom you already have."
tags: [effective-repoql, discovery, symbols, empty-results]
---

# Find the implementation or recover the missing result

| What you have | Next useful call |
|---|---|
| A behavior, unfamiliar local names | `discover_vocabulary` with your terms and source scope, then `explore` with the returned names and your actual question |
| A subsystem path | `read("<subtree> => tree: headlines", 1800)` to locate files, or `=> structure` for their contracts |
| A candidate file | `read("<file-uri> => structure", 1500)` to obtain declarations and their addresses |
| An exact symbol URI | `read("<symbol-uri> => content", 1500)` |
| Several relevant symbols | `read("<uri-1>;<uri-2> => content", 2500)`; one trailing modifier applies to all |
| A known implementation, unknown related files | `read("<candidate-glob> => similar: <seed-file-uri>", 1800)` |
| A scoped area to understand | `explain` with that scope and the behavior you need explained |

Replace angle-bracket inputs with your addresses. Symbol globs such as `file:///src/**/*.cs#symbol=*Handler.CanHandle` retrieve matching implementations across files. When names vary, semantic search or similarity supplies candidates that a symbol-name pattern cannot.

## A result is empty, incomplete, or unexpectedly shallow

| Symptom | Resolve this distinction |
|---|---|
| Weak semantic hits | Vocabulary or scope may be wrong. Refine using names returned by the repository; a source subtree can exclude a dominating fixture corpus |
| Symbol not found | Retrieve `uri`, `name`, `qualified_name` from `Functions` or `Types` for that file. Use the returned URI, including namespace qualification |
| No declaration row | Check that file in `indexing_registry`. If parsed, use `=> grep: <literal>` and a line read to distinguish parser coverage from source absence |
| Only some requested URIs returned | Reconcile requested and returned addresses; retry the missing item alone |
| Headline or clipped structure returned | The budget selected a shallower representation. Narrow to the symbol/span needed for the claim |
| Tree refuses its budget | Narrow the subtree or use the reported minimum; a full tree may be larger than a useful map |
| No destination-filtered references | Use the resolution check in [graph reasoning](graph-reasoning.md) |

For a source-access or indexing failure, use troubleshooting-repoql. For exact fragment/modifier syntax, [read](help:///tools/read.md) and [URI patterns](help:///tools/uri-patterns.md) own the contract.
