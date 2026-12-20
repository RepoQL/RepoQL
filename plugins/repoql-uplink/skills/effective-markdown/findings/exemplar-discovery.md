---
description: Discovery for a fictional local code-search tool — the problems its north star must solve, ranked by evidence.
tags: [findings, discovery, code-search]
---

# Local Code Search: Discovery

**Question**: What problems should a north star for local code search solve, and in what context do they occur?

---

**Finding**: Four problems, ranked by the weight of their evidence.

1. **Search misses what developers mean.** 41% of search sessions contain a chain of reworded queries, with a median of three. Every developer interviewed said they ask a colleague when they need to know where something is done.
2. **Results are ranked by where a string appears, not by which match matters.** Results are sorted alphabetically by path. When a session ends in a click, 63% of those clicks are below the first screen.
3. **Developers abandon results they can't check.** Both developers who tried a cloud semantic search tool gave it up because they couldn't tell why it ranked results as it did, not because it was inaccurate. This problem limits the first two: better recall that nobody can explain goes unused.
4. **Everything has to run on a laptop.** The code is private, policy prohibits indexing it in the cloud, and no team machine has a GPU.

---

## The context that limits what counts

The tool runs on developer laptops, next to an IDE and a browser. The laptops have no GPU and 8 to 32 GB of shared memory, and the code never leaves the machine. Findings that assume a GPU, a hosted service, or monitoring the team won't allow were set aside as out of context.

## The research

| Document | Source | What it establishes |
|----------|--------|---------------------|
| `search-telemetry.md` | Telemetry | Six weeks of search-session logs: how often queries are reworded, how far down people click, and how often they give up |
| `developer-interviews.md` | Interviews | Nine developers from one team, describing in their own words where search fails them |
| `current-tooling.md` | Existing architecture | What the ripgrep wrapper does today, and where ranking and indexing decisions are made |
| [Embedding models research](../research/exemplar.md) | Existing research | Which embedding models run acceptably on developer laptops without a GPU |

## Problem: search misses what developers mean

41% of 11,204 sessions contain a chain of reworded queries: the same intent, phrased differently. Chains were identified by edit distance plus clicks on the same results. The median chain is three queries long, and 18% of chains end with no click at all. The interviews agree. grep works for identifiers and fails for concepts, so developers ask a colleague instead.

The cost is not slow search. It is wrong answers that get accepted. Two developers separately described shipping a duplicate implementation because search never showed them the existing one.

> `search-telemetry.md`, section "Reformulation chains": six-week window, 11,204 sessions, all nine developers opted in. The query used to classify chains is recorded next to the table
> `developer-interviews.md`, section "Where is this done?": all nine describe failing to find concepts

## Problem: results are ranked by the wrong thing

The wrapper sorts results alphabetically by path. There is no relevance score of any kind. When a session ends in a click, the click is below the first screen in 63% of sessions. Seven of the nine developers say scrolling past the first screen is routine.

> `current-tooling.md`, section "Result ordering": the sort is `ORDER BY path`, and no relevance signal exists to sort by
> `search-telemetry.md`, section "Click depth": the percentage is of sessions that end in a click, not of all sessions

## Problem: developers abandon results they can't check

Two developers tried a cloud semantic search product, and both stopped using it within a month. Neither said it was inaccurate. One put it this way: "it found things, but I couldn't tell why, so I couldn't tell when it missed."

This limits the two problems above. Anything that improves recall has to stay explainable, or developers will stop using it, just as they stopped using that tool.

> `developer-interviews.md`, section "The cloud trial": both accounts quoted in full. The sample is two developers out of nine

## Problem: everything has to run on a laptop

Policy prohibits indexing this codebase in the cloud, and no team machine has a GPU. This limits the options but doesn't rule anything out. Embedding models that run on a CPU exist, and they fit in 8 to 32 GB of memory at usable speeds.

> `current-tooling.md`, section "Deployment constraints": the policy, confirmed with the person who owns it
> [Embedding models research](../research/exemplar.md): CPU-first models that fit the available memory

## Open questions handed on

- **How much recall is worth how much explainability?** The evidence suggests explainability should win a close call, since the cloud trial failed on it. But nobody has measured the trade-off between the two.
- **Should search cover one repository or every checkout?** The telemetry covers a single monorepo. The interviews mention trouble searching across repositories twice, which is a signal but not proof.

## Not consulted

- **Search inside the IDE isn't monitored.** If most conceptual searches happen there, the telemetry understates the first problem. Measuring it could swap the order of problems one and two.
- **The interviews cover one team of nine.** The sample leans towards backend work in a monorepo. A second team might weigh the ranking problem differently against the trust problem.
- **Local-first search tools weren't surveyed.** A mature local tool could make adopting one better than building one. That isn't this discovery's question, or the north star's, but the design will need to ask it.

---

## Why This Works as an Exemplar

- **The answer comes first.** The ranked list of problems is complete in the opening. Everything after it is evidence
- **Reporting and conclusions are kept apart.** Every number comes from a research document. This document only ranks the problems and says how they relate
- **It describes problems, not solutions.** It never proposes semantic search. The evidence only makes clear what outcomes the north star will need
- **It says which problem limits the others.** The trust problem is stated as a limit on the first two, so the ranking is a real judgment
- **It names its blind spots.** Each source it didn't consult says what that source could change, so the reader can see how much weight the ranking can bear
- **It has no `verified` key, honestly.** The research documents are fictional, so nothing here can be checked against a commit
