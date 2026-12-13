---
description: Design for ANN acceleration of a fictional local semantic search tool — HNSW proposes candidates; exact re-scoring keeps every score true.
tags: [design, semantic-search, ann, hnsw]
---

# Semantic Search at Scale — Design

An increment on the local semantic search tool. It adds approximate-nearest-neighbor (ANN) search, so that search stays fast on codebases a hundred times larger than the tool was built for.

## North Star

Search answers in under a second on a monorepo. Every result it returns is one that exact scoring would also have returned, with the same score. Nothing added here can make an answer wrong. At worst it makes an answer slower until a rebuild finishes.

## Context

The tool embeds each chunk of code with MiniLM, which produces 384-dimension vectors. It stores them as BLOBs in SQLite. To search, it loads every stored vector and computes its exact cosine similarity to the query.

The original design set a limit of a thousand files. It listed slow similarity search at larger sizes as a risk, and named an ANN index as the fix. Users went past the limit anyway. A 40,000-file monorepo produces about 330,000 chunks. One search there reads and scores half a gigabyte of vectors and takes eleven seconds. The risk has become a real defect, and this design builds the fix the original design named.

## Constraints

| Constraint | Consequence |
|------------|-------------|
| The tool needs no configuration | The index is built, sized, and rebuilt automatically. No tuning settings may be added |
| The tool is a single binary that works offline | No native library per platform. The ANN code is managed code inside the binary |
| SQLite is the source of truth | Everything added can be rebuilt from SQLite, and can be deleted without losing anything |
| Finding every match matters more than precision, including at this scale | How much the approximation misses is measured against exact search, never assumed |
| It runs on a laptop | The ANN index is about the same size as the vectors it indexes. Above the design limit of one million chunks, the tool doesn't build it and falls back to exact search |

## Components

How a query is answered:

```mermaid
flowchart LR
    Q["query arrives,<br/>embedded"] --> Floor{"fewer than<br/>5,000 chunks?"}
    Floor -->|yes| Exact["exact scan<br/>(SQLite, every vector)"]:::truth
    Floor -->|no| Fresh{"is the index file<br/>up to date?"}
    Fresh -->|"stamp matches"| ANN["HNSW candidates<br/>(topK × 4)"]:::fast
    ANN --> Rescore["exact re-score<br/>(SQLite, candidates only)"]:::fast
    Fresh -->|"missing, stale,<br/>or unreadable"| Exact
    Fresh -.->|"schedules"| Rebuild["background rebuild<br/>(temp file, then rename)"]:::repair
    Exact --> R["results with exact scores"]
    Rescore --> R

    classDef truth fill:#90EE90,stroke:#2E7D32,color:#000
    classDef fast fill:#81D4FA,stroke:#0277BD,color:#000
    classDef repair fill:#FFE082,stroke:#F57C00,color:#000

    %% MEANING: the three ways a query is answered; every returned score is an exact cosine, and the ANN index only proposes candidates
    %% COLOR: green = exact search; blue = accelerated search; amber = background rebuild
    %% GOTCHA: indexing is unchanged from the original tool and is not shown
```
*Green is exact search. Blue is accelerated search: candidates first, then exact scoring. Amber is the background rebuild. Every path ends in results with exact scores.*

## Contracts

**`IIndex` is the only interface consumers use.** `Search(queryEmbedding, topK)` is everything they see. The acceleration is invisible through it.

**The index file** is `index.hnsw`, stored next to the database. Its header holds the format version, the embedding model id, and a stamp computed from the chunks table. If any of these don't match, the file is stale. The file is written to a temporary name and then renamed into place, so the published file is always complete.

**Choosing how to answer.** Each query checks these rows in order:

| Observation | What the query does |
|-------------|---------------------|
| Fewer than 5,000 chunks | Exact scan. Below this size, scanning everything is fastest |
| The index file exists and its stamp matches | HNSW proposes topK × 4 candidates, and exact scoring picks the top K |
| The index file is missing, stale, or unreadable | Exact scan now. A background rebuild publishes a new index file for later queries |

## Design

### The index file only speeds up search; SQLite remains the source of truth

Everything else depends on this decision. The HNSW index is built entirely from the chunks table and can be thrown away at any time. Deleting it costs a rebuild, never a correct answer. Vectors are stored in SQLite and nowhere else, so every problem with the index file has the same recovery: treat the file as missing. That is why the Failure Modes table below is short.

### ANN only proposes candidates; exact scoring produces every result

The HNSW index proposes candidates, and the tool computes the exact cosine for each of them. The scores users see therefore use the same measure, and mean the same thing, as before. The only thing that can be approximate is recall: whether the true best chunks were among the candidates. Recall is measured, and the build fails if it drops too low (see Testing).

### A stamp in the file header decides whether the index is up to date

Each query compares the stamp in the index file's header with the chunks table. That costs one header read per query. A stale or missing index never blocks a query. The query runs as an exact scan while the rebuild runs in the background. Because the new file is renamed into place in one step, a query sees either the old index or the new one, never a half-written one.

## Failure Modes

| Failure | Behavior |
|---------|----------|
| The index file is corrupt or truncated | Its header or graph fails to parse, so it is treated as missing. Exact scan answers, and the rebuild replaces the file |
| The tool crashes during a rebuild | Only the temporary file is affected. The published file is always complete, and the next rebuild overwrites the leftover temporary file |
| The embedding model changes | The model id in the header no longer matches, so the index is stale. The rebuild recreates it from the newly embedded vectors |
| The codebase is larger than the design limit | The rebuild doesn't run. It reports the limit and what it means, and exact search continues. It is slower, but the reason is stated, and it never runs out of memory |

## Trade-offs

| Chose | Over | Because |
|-------|------|---------|
| A managed HNSW implementation | Native hnswlib bindings | It needs no native library per platform, and build speed isn't the bottleneck at this size |
| A separate index file | A vector extension inside SQLite | It adds no native dependencies, and it keeps the source of truth separate from the acceleration, so deleting the file is a full recovery |
| Candidates plus exact scoring | Trusting the ANN distances | Scores keep their exact meaning. Recall is the only approximation, and the build checks it |
| Exact search below 5,000 chunks | Always using ANN | Scanning everything is faster below that size, and the common small codebase keeps no extra moving parts |
| Exact search while a rebuild runs | Waiting for a fresh index | A stale index only costs speed, never availability or correctness |
| Recall of at least 0.99 | Literally never missing a match | At this scale the tool's original promise becomes a measured check that the build enforces. It is recorded here because it relaxes that promise on purpose |

## Alternatives Considered

**A vector extension in SQLite.** This would keep everything in one store with no extra file. It was rejected because it needs a native extension for each platform, which breaks the single offline binary. It would also tie the acceleration to the source of truth, so a corrupt index could no longer simply be thrown away.

**IVF or product quantization.** These compress the vectors, which solves a memory problem this scale doesn't have. Their recall is also harder to explain than to enforce.

**Faster brute force using SIMD and sharding.** It is honest and simple, and the exact path is free to use it. But it would only cut the eleven seconds by a small factor, not reach the one-second target.

**A vector database.** The original design rejected this because of deployment complexity, and nothing about that reasoning has changed.

## Testing

- **Recall**: using a fixed test corpus and a set of prepared queries, the top 10 results from accelerated search must overlap the exact top 10 by at least 0.99. If not, the build fails, so the approximation can never ship worse than measured.
- **Staleness**: index a corpus, run an accelerated search, change a file, re-index, and search again. The first query after the change returns exactly correct results straight away, and acceleration resumes once the rebuild lands.
- **Corruption**: truncate the index file partway through. Search stays correct, the rebuild starts, and the new file is complete.
- **The 5,000-chunk threshold**: corpora just below and just above 5,000 chunks each use the intended mode.

## Related

- [`../research/exemplar.md`](../research/exemplar.md): the research on embedding models that shaped the original tool. Its choice of model is why this design works with 384-dimension vectors

---

## Why This Works as an Exemplar

**It describes the finished system.** Every sentence describes the system once it is built ("the index file only speeds up search", "HNSW proposes candidates"), never "we will add" or "X becomes Y". When the code lands, the document already describes it correctly and needs no rewording.

**It builds on the previous design's record.** The original design recorded its size limit as a risk and named the fix. This design's Context starts from that record. That is why Trade-offs, Alternatives Considered, and Risks are kept rather than tidied away: they become the context for the next decision.

**It stays at the right level.** HNSW, the candidate multiple, the 5,000-chunk threshold, and the recall target are all named, so a reviewer can judge each one. The HNSW tuning parameters, M and efConstruction, are deliberately left out, because choosing them is the plan's job.

**It shows complexity being contained.** `IIndex` is the only interface consumers see, and the complexity sits behind it, in a file that can be deleted. The Failure Modes table has four rows because "treat the file as missing" is the whole recovery story.

**It changes a promise openly.** The tool's original promise, never miss a match, becomes a measured recall check here. That change is recorded as a trade-off, not made quietly.

**It leaves out what it doesn't need.** Components shows only the query path, because indexing is unchanged. There is no Placement section (it is a one-project tool), no Extension Points (nobody asked a flexibility question), no Risks section (every open question became a check the build enforces), and no cross-cutting concerns (there is one component). The template is a guide, not a form.

**It has no `verified` key, honestly.** Nothing in a fictional system can be checked. A real design whose Context describes live code, and whose Constraints cite shipped behavior, carries the key. It records that those claims were checked, not that the design has been built.
