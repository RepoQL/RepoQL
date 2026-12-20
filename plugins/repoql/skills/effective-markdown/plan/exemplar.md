---
description: Plan for the HNSW index file — the ANN-acceleration increment of a fictional local semantic search tool, proven by a recall gate.
tags: [plan, semantic-search, hnsw]
---

# Plan: HNSW Index File

Implements: [Semantic Search at Scale](../design/exemplar.md), the whole increment: choosing how to answer, the index file contract, the background rebuild, and the recall gate.
Deleted in the commit that lands it; the measured recall and latency numbers move into the design first.

## Scope

**Covers:**
- The managed HNSW index, and building it from the chunks table
- The index file: a header (format version, embedding model id, and a stamp computed from the chunks table) plus the index itself, written to a temporary file and renamed into place
- How `Search` chooses to answer, following the table in the design: exact scan below 5,000 chunks, accelerated when the index is up to date, exact scan otherwise
- The background rebuild, started when the index file is stale or missing
- The fixed test corpus and the recall gate that blocks the build

**Does not cover:**
- The exact scan. This increment depends on it as the fallback, and its code must not change
- Changes of embedding model. The model id in the header already makes the index stale when the model changes, and nothing more is needed
- Corpora above one million chunks. By design the rebuild doesn't run for them; this plan only proves that it reports the limit and what it means

## Prerequisites

- `store/ChunkStore.cs` already computes the stamp the header is compared against. This plan only reads it
- A snapshot of a monorepo-sized corpus, about 330,000 chunks, to freeze as the recall test corpus

## North Star

On the 330,000-chunk monorepo, the search that takes eleven seconds today answers in under a second, and every score it returns is an exact cosine. Deleting `index.hnsw` while searches are running only makes the next query slower.

## Done Criteria

### Choosing how to answer
- While the corpus holds fewer than 5,000 chunks, `Search` shall run the exact scan, and shall neither read nor write the index file
- When the stamp in the index file's header matches the chunks table, `Search` shall take topK × 4 candidates from the index and return exact scores for just those candidates
- When the index file is missing, stale, or unreadable, `Search` shall answer with an exact scan and schedule one rebuild. It shall never block and never fail

### The index file
- The rebuild shall build the index entirely from the chunks table, write it to a temporary file, and rename it into place in one step, so that a reader sees either the old file or the new one and never a half-written file
- If the header or the index fails to parse, then `Search` shall treat the file as missing, so that no query ever fails because of the acceleration

### Live gates
- **Recall, blocking the build**: on the test corpus, the top 10 results from accelerated search overlap the exact top 10 by at least 0.99. This gate is in the build from the first commit that ships the index
- **The corpus that showed the defect**: the 330,000-chunk corpus answers in under a second once warm. The measured number goes into the design's measured-outcome section
- **Staleness**: index, search, change a file, and re-index. The first query after the change returns exactly correct results straight away, and acceleration resumes after the rebuild
- **Corruption**: truncate `index.hnsw` partway through. Results stay correct, the rebuild starts, and the new file parses completely
- **The threshold**: corpora of 4,999 and 5,001 chunks each use the intended mode

## Constraints

- **No tuning settings**: the tool needs no configuration (see the design's Constraints). The implementer fixes the HNSW parameters in code and never exposes them
- **Managed code only**: the tool is a single offline binary, so no native library may enter the build
- **Vectors are stored in SQLite and nowhere else**: after every commit of this work, deleting the index file must still be a full recovery
- Stay inside the search project and its tests. Don't touch the store or CLI projects

## References

- `search/ExactScan.cs:31`: the cosine loop that the re-scoring reuses for the candidates
- `store/ChunkStore.cs:88`: how the stamp that the header is compared against is computed
- [Design](../design/exemplar.md): the table for choosing how to answer, which the criteria follow, and the Failure Modes table, which the corruption and staleness gates prove
- [Research](../research/exemplar.md): the embedding models behind the header's model id

---

## Why This Works as an Exemplar

**It is one ticket.** It covers one whole increment, lands in one commit, and is deleted in that commit. If a second increment appeared, this would become a series with a README holding the status board and the dependency diagram. The board, never the design, is where the set of plans is listed.

**It is written as obligations.** The design says, in the present tense, "the index file only speeds up search; SQLite remains the source of truth". Here every criterion says what `Search` shall do. None of these sentences needs to survive the landing, because the lasting facts are already in the design.

**Done means numbers on a running system.** Recall of at least 0.99 blocks the build, and the corpus from the design's own defect has to answer in under a second. The measured numbers move into the design in the same commit that deletes this file.

**The implementer knows the limits.** An agent with only this file knows what to copy (`ExactScan.cs:31`), what not to change (the exact scan), and what must stay true after every commit (deleting the index file is a full recovery).

**It leaves out what it doesn't need.** There is no Evidence section, because the design's Context already cites the defect. There is no Approach, because the design's table is the path. There is no Error Policy, because the design's Failure Modes settle the behavior and the criteria enforce it.

**It has no `verified` key, honestly.** Nothing in a fictional system can be checked. A real plan cites real code, and carries the key to record the commit that code was read at.
