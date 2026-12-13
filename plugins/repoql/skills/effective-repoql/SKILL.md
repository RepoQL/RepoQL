---
name: effective-repoql
description: "Effective use of RepoQL — the workflow, the techniques, and the wild magic. Use when you want to get more out of RepoQL or need to understand what's possible."
---

# Effective RepoQL

RepoQL makes a repository an addressable, queryable evidence graph. Meaning finds candidates; structure exposes their shape; SQL computes across them; precise reads establish what they actually do. The power is in carrying the same URIs between these operations. Optimize for the cost of reaching a correct answer, including the discoveries you would otherwise miss.

## Keep this in working memory

- **Choose the scope deliberately.** `file:///**` is the repository this host serves; `github://owner/repo/**` is an import; `help:///**` is RepoQL's own documentation. `explore` and `discover_vocabulary` require a scope; join several with `;` to search them together. In a workspace of repositories each repository has its own root URI and `file:///` holds only the loose files beside them: `SELECT uri, kind FROM Filesystems` lists the roots. Use the canonical URI returned by a tool as the next tool's input.
- **Discover before guessing.** On unfamiliar ground, `discover_vocabulary` translates your terms into the repository's names. `explore` then takes those names as `keywords` and your actual question as `question`. Its ranking is a lead to evidence, not the answer itself. If you already have an exact URI or symbol, go straight there.
- **Buy the representation your question needs.** Trees and headlines locate; structure reveals contracts; symbol or line reads prove behavior. Start around 800–2000 tokens and inspect the returned representation and footer. Narrow before increasing a large-tree budget.
- **Compose instead of collecting.** Search results are tables you can join to declarations, dependency edges, history, and structured data. Query for a count, comparison, or traversal; read the small set of resulting URIs for the explanation. A symbol glob or multi-URI read can replace a loop of file reads.
- **Treat datasets as query inputs.** CSV, JSON, XLSX, Parquet, and other structured files can become relations for profiling, joins, statistics, and time-series analysis. Native DuckDB readers also reach accessible files outside the index. Ask help for the reader and output recipe for your use case; the dataset need not concern code.
- **Readiness belongs to a capability and a scope.** Registered, parsed, structure-embedded, fully embedded, history-enabled, and references-resolved are different facts. A global warning may concern another import. An empty result may mean the source is pending, excluded, unsupported, unresolved, or addressed incorrectly. Establish which before concluding absence.
- **The graph is derived evidence.** A resolved edge is an analyzer's binding, not compiler proof. Check important endpoints against source. Synthesized explanations and relevance scores guide investigation; cite the source spans that support your conclusion.

## Learn the next capability through RepoQL

For an unfamiliar use case, ask `explain` to gather the instructions from the running host's help. Give it your outcome and scope; ask for exact names and a runnable recipe:

```text
explain(uriGlob="help:///**", keywords="import readiness embeddings",
        question="How do I check parsing and embedding completion for one imported repo? What are the tables and columns called? Give me a runnable scoped query and the caveats needed to interpret it.",
        tokenBudget=1800)
```

Run the useful query or tool call it hands you. Guide reads and schema inspection close gaps; they are not automatic follow-up steps. Already have a usable recipe? Run it directly.

## Load depth when the task needs it

Load a reference only if it resolves a current uncertainty. Read the selected skill reference in full with `read("<help URI> => content", tokenBudget=4000)`; summaries can omit its operating constraints. Each entry below is a route to action, not a stage to complete.

| Your next problem | Reference |
|---|---|
| “How do I do this in RepoQL? What are the tables called?” | [Get a recipe from help](references/learning-from-help.md) |
| “Where is the implementation?” or “Why did that read return nothing?” | [Find or recover source](references/discovery-and-evidence.md) |
| “Compare these implementations or repository properties” | [Compose a comparison](references/composing-queries.md) |
| “I have datasets to analyse” | [Read and analyse structured files](references/structured-data-analysis.md) |
| “What depends on this?” or “Is that negative dependency result meaningful?” | [Follow and interpret edges](references/graph-reasoning.md) |
| “Add this repo” or “Can I use this import yet?” | [Import and check readiness](references/corpus-and-readiness.md) |
| “Produce a file or compose several operations” | [Execute and write artifacts](references/execute-and-artifacts.md) |
| “Why did this change?” or “What should the next session remember?” | [History and memory](references/history-and-memory.md) |

Stop when the question has enough evidence. Capture a reusable invariant or local vocabulary when discovering it was expensive; keep incidental counts, benchmark conditions, and open defects in an investigation record rather than turning them into timeless instructions.
