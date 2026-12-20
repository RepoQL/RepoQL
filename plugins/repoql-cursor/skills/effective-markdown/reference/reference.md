---
description: Guide for writing reference documents — queryable data with a markdown data dictionary.
tags: [skill, effective-markdown, reference]
---

# Writing Reference Documents

A reference is a dataset with a data dictionary: facts in CSV, meaning in markdown beside it. Agents query the data with tools; the markdown explains what the rows mean, how to query them, and how to keep them current. As the data grows, the markdown does not.

## When Reference, When Gestalt

| Need | Document Type |
|------|---------------|
| "What is X and how does it fit?" | Gestalt |
| "What are the facts about X?" | Reference |
| "Which of these relate to X?" | Reference |
| "Why does X work this way?" | Gestalt |

Reference assumes you already understand the thing and need its facts. If you need to understand it first, that's gestalt.

## Capsule: DataGuidanceSplit

**Invariant**
Data goes in CSV. Guidance goes in markdown.

**Example**
Service catalog: `services.csv` (facts, notes, GUIDs), `service-calls.csv` (relationships), `service-catalog.md` (column meanings, common queries, maintenance).
//BOUNDARY: If it fits a row, CSV. If it explains how to use the rows, markdown.

**Depth**
- All facts including descriptions and notes → CSV
- Relationships as separate CSVs (calls, events-publish, events-consume) — a relation is its own table, never a wide column of blanks
- Markdown provides: column meanings, common queries, pre-computed summaries, maintenance procedures
- Multiple CSVs better than one wide CSV with nulls

## Capsule: EnumerateOrDiscover

**Invariant**
Enumerate finite sets; teach discovery for infinite sets.

**Example**
50 services → list them all. 1000+ metrics → teach naming patterns and discovery queries.
//BOUNDARY: If enumeration would go stale or be incomplete, teach discovery instead.

**Depth**
- Enumerate when: finite, stable, countable (services, error codes, format tokens)
- Teach discovery when: too large, dynamic, unbounded (metrics, API endpoints, config)
- Discovery patterns: naming conventions, query templates, exploration techniques
- Rows only for common/critical items when teaching discovery

## The Data

One CSV per entity; one CSV per relationship. Uniform columns, header row always, no nulls-by-convention.

- Every row the same shape — a column that is usually blank belongs in another file
- Stable keys — rows get referenced from other CSVs and from prose
- Notes are data too — a `notes` column beats per-row prose in the markdown

## The Data Dictionary

The markdown beside the data answers what the CSV cannot:

- **Column meanings** — including the semantics of values ("tier 1 = platform down if this is down")
- **Common queries** — the questions this reference exists to answer, ready to run
- **Pre-computed summaries** — the two or three aggregates everyone wants, cheaper to read than derive
- **Gotchas** — the misreadings that actually happen, as wrong/right/why
- **Maintenance** — how rows get added, verified, retired

## Structure

```markdown
---
description: Reference for [topic] — [what the data covers]
tags: [reference, ...]
verified: { "commit": "[the commit the data was checked at]" }
---

# [Topic]

[One sentence: what the data covers. Facts live in `<name>.csv`; this document explains how to use them.]

## The Companion Data

[`<entity>.csv` — one row per <entity>, uniform columns]
[`<entity>-<relation>.csv` — one row per <relationship>]

## Column Meanings

| Column | Meaning |
|--------|---------|
| ... | ... |

## Quick Reference

| Need | Query |
|------|-------|
| ... | ... |

## Gotchas

| Wrong | Right | Why |
|-------|-------|-----|
| ... | ... | ... |

## Maintenance

[How rows are added, verified, retired]
```

## Worth Asking

Before writing:
- Is this for lookup or understanding? (If understanding, write a gestalt)
- What are the entities and relationships? One CSV each.
- What questions will readers bring? Those are your Quick Reference rows.

After drafting:
- Could an agent answer a question from the CSV alone, using the dictionary to interpret it?
- Is any fact living in prose that belongs in a row?
- Are relationships their own files, or wide nullable columns?
- Would the markdown survive the data tripling in size, unchanged?

## Checklist

- [ ] Facts in CSV; meaning in markdown — nothing duplicated between them
- [ ] Each relationship its own CSV, never sparse columns
- [ ] Column meanings documented, including value semantics
- [ ] Common queries ready to run
- [ ] Gotchas recorded as wrong/right/why
- [ ] Markdown does not grow with the data
- [ ] Clear boundary with gestalt (lookup vs understanding)

## Exemplar

See `exemplar.md` — a service catalog: two CSVs and the dictionary that explains them.
