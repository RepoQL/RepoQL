---
description: Guide for structuring research documents.
tags: [skill, effective-markdown, research]
---

# Writing Research Documents

**Use the `research` skill before writing a research document.** That skill covers how to do the research. This guide covers how to present it. If you haven't used that skill yet, stop and use it now.

A research document reports what the sources say so that someone else can decide. It never makes the decision for them.

## Structure

Research usually compares options, so structure it for comparison.

```markdown
---
description: Research for [the decision this informs], [the landscape surveyed]
tags: [research, ...]
verified: { "date": "[YYYY-MM-DD, the day the sources were read]" }
---

# [Topic] Research

Research for [the decision this informs].

## Context
[The decision, the scope, and the constraints]

## [Option or area A]
[Facts, capabilities, limitations, and what practitioners say about it]
> [Source](link): what it establishes

## [Option or area B]
[The same, for B]
> [Source](link): what it establishes

## Comparison
| Dimension | Option A | Option B |
|-----------|----------|----------|
| [Metric]  | [Value]  | [Value]  |

## Gaps
[What you couldn't find out]
```

## Formatting

- **Tables** for feature matrices and direct comparisons
- **Prose** for context, nuance, and what practitioners say
- **Sources next to the claims they support**, not collected at the end
- **Dates wherever freshness matters**: the day you did the research goes in `verified`, and each source's own publication date goes next to the source

## Kinds of source

Research usually compares options, benchmarks, or licenses. It can also survey a single kind of source, reporting what that source says without drawing conclusions. Each kind of source has its own rules of evidence:

| Source | Rules of evidence |
|--------|-------------------|
| Telemetry | Record the query, the time window, and the population next to every number, so that anyone can run it again. "Users don't do X" and "our instruments can't see X" are different findings; say which one you have |
| Interviews and feedback | Say who said what. Quote word for word where the exact words matter. State the sample, so its bias is visible |
| The market and the web | Note dates, because the web has no commit to point at and its claims go stale. `verified` holds the day you read the sources; each source's publication date goes next to it |
| Existing architecture | Point to the code, with commits and line ranges. This is the strongest kind of evidence. `verified` holds the commit |
| Existing research | Cite the document that already exists. Don't gather it again |

Keep each document to one kind of source, so the whole document follows one set of rules of evidence.

## Before and after

What you will be tempted to write:
```
Option A has better performance and cleaner API design,
making it the clear choice for our use case.
```

What to write instead:
```
| Metric | Option A | Option B |
|--------|----------|----------|
| p99 latency | 50ms | 120ms |
| API style | REST | GraphQL |

Option A is widely used for workloads where latency matters.

> [Benchmark source](link)
```

The first makes the decision. The second gives the reader what they need to make it.

## Before finishing

Check the document:

1. **The purpose is clear.** The reader knows which decision this informs by the end of the first paragraph
2. **Sources are present.** Every claim has a source next to it
3. **Gaps are stated.** What you couldn't find out is written down
4. **It stays neutral.** No recommendation crept in while you were writing
5. **Dates are noted.** It is clear how current each source is, where that matters

## Exemplar

`exemplar.md` surveys embedding models for developer laptops.

## Template

`template.md` is the structure, with a self-check.
