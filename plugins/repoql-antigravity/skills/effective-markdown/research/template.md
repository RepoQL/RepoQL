---
description: Structural template for research documents.
tags: [skill, effective-markdown, research, template]
---

# Research Template

Use this template as a guide, not a form. Research usually compares options, so structure it for comparison, and report without recommending. Keep the parts your research needs.

> Use the `research` skill before writing. That skill covers how to do the research; this template covers how to present it.

---

```markdown
---
description: Research for [the decision this informs], [the landscape surveyed]
tags: [research, ...]
verified: { "date": "[YYYY-MM-DD, the day the sources were read]" }
---

# [Topic] Research

Research for [the decision this informs, stated in the first paragraph].

## Context

[The decision, the scope, the constraints that bound what counts as relevant.]

## [Option / Area A]

[Facts, capabilities, limitations, and what practitioners say. Use prose for nuance.]

> [Source](link): what it establishes

## [Option / Area B]

[The same structure as A, so the comparison is fair.]

> [Source](link): what it establishes

## Comparison

| Dimension | Option A | Option B |
|-----------|----------|----------|
| [Metric] | [Value] | [Value] |

## Gaps

[What you couldn't find out, where to look next, and which claims are unverified.]
```

---

## Deciding What to Include

| Element | Include when... |
|---------|-----------------|
| `verified` date | The research cites the web. Use the day its sources were read |
| `verified` commit | The research cites the repository. Use the commit its code claims were read at, instead of or as well as the date |
| Comparison table | Options share dimensions worth lining up |
| Prose sections | Context, nuance, and what practitioners say matter |
| Sources next to claims | Always. Never collect them at the end |
| Summary tables | There are enough entries that a table to scan would help |
| Gaps section | Always. Not finding evidence is a finding in itself |

---

## Self-Check

- Does the reader know what decision this informs within the first paragraph?
- Does every claim have a source near it?
- Did a recommendation creep in? ("clearly the best choice" is a verdict, not research)
- Is what you couldn't find out stated plainly?
- Are dates noted wherever it matters how current a source is?
- Could a reader reach a different decision from the same evidence?
