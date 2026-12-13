---
description: "Get a task-specific RepoQL recipe from explain over help, or repair missing names, syntax, or contradictory guidance with targeted discovery."
tags: [effective-repoql, help, explain, schema]
---

# Get the recipe for an unfamiliar RepoQL task

Give `explain` your outcome, input scope, and the answer you need. Substitute your actual task:

```text
explain(uriGlob="help:///**", keywords="XLSX Parquet join",
        question="How do I join monthly Excel sales sheets to customer records in Parquet? Give me the exact reader names, path and sheet arguments, a runnable query, and the constraints needed to interpret it.",
        tokenBudget=1800)
```

The answer can gather the relevant parts of several guides. Run the recipe when it supplies what you need. Already have one that fits? Use it directly. Neither a vocabulary call nor reading the cited guides is a prerequisite.

## The answer leaves a specific gap

| Gap | Next move |
|---|---|
| One argument or interpretation is missing | Ask a narrow follow-up or read the cited section |
| Unknown column or failing macro call | `DESCRIBE SELECT * FROM <actual call> LIMIT 0` |
| A claimed missing capability contradicts a known recipe | Run the recipe and inspect its result columns with `DESCRIBE SELECT` |
| You need to understand a wrapper | Read its entry under `help:///schema/functions/**` |
| Search repeatedly misses the terminology | `discover_vocabulary` in `help:///**` |
| You want a map of available capabilities | `explore` in `help:///**`, or a scoped tree such as `help:///patterns/** => tree: headlines` |

For a function lookup, search the published help by name or purpose:

```text
explore(uriGlob="help:///**", keywords="parquet reader",
        question="Which function reads a Parquet dataset, and what arguments does it take?")
```

Verify a consequential extra claim if you need to rely on it; a useful recipe does not validate every side claim in a long answer. When selecting guide sections, use returned locations rather than assuming Markdown headings are code symbols. Skills and selected skill references still load in full under their loader contract.
