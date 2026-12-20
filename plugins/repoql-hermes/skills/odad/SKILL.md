---
name: odad
description: Outcome driven agentic design — decide what preparation a piece of work deserves and orchestrate the document toolbox (discovery via research + findings, north star, flow, design, plan). Use when starting a capability, feature, or change and deciding whether it needs discovery, a north star, a design, or nothing at all; or when asked to run odad. A toolbox, not a conveyor belt.
---

# Outcome Driven Agentic Design

Prepare in proportion to the decision. A one-line fix needs no documents. A new capability that could be built wrong in expensive ways may need several.

The documents in this toolbox help a team of people and agents understand a problem, agree on the outcomes they want, and shape a solution before mistakes get expensive. Each document settles something the documents after it depend on. When those later documents drift, it is also what they get checked against. A document that settles nothing for anyone is paperwork, so don't write it.

Nothing is required by default. Decide what this piece of work needs settled and write only those documents. Before you write any of them, tell the user which ones you plan to write and why. A one-line judgment is much cheaper to correct than the documents it would commission.

## The toolbox

| Document | What it is for | Write it when | Guidance |
|----------|----------------|---------------|----------|
| Discovery | Understanding the problem, and the context it lives in, before deciding anything | The problem is assumed rather than proven, and being wrong would be expensive | `../research/SKILL.md` covers both research and findings |
| North star | Starting from the outcomes the user of the work needs, instead of from a solution someone already has in mind | The work arrived as a solution rather than a need, or people could disagree about what "done well" means | `../effective-markdown/north-star/*.md` |
| Flow | Showing how a process works end to end, so that failure cases come up while they are still diagrams rather than code | The behavior involves several stages or actors, and how it fails matters as much as how it succeeds | `../effective-markdown/flow/*.md` |
| Design | Working out how the software will achieve the outcomes, at the highest level that still lets a reviewer judge it, and finding and containing the complexity before code | The architecture could be wrong in ways a code review wouldn't catch | `../effective-markdown/design/*.md` |
| Plan | Handing one piece of implementation to an agent with confidence | An agent will build it with only the plan to go on | `../effective-markdown/plan/*.md` |

Before writing any of these, read its guidance in full, together with the effective-markdown skill (`../effective-markdown/SKILL.md`). The rules in that skill apply to every document here.

The `research` skill produces the whole discovery. Each topic has one Markdown file reporting the evidence without judgment. For ODAD, the question the findings document answers is which problems matter most to the outcome we want and why. Rank them by the weight of the evidence, including any that limit the others. The north star is written against that list.

## Deciding what to write

Ask these questions. Each one points to a document when the answer calls for it.

- **What would building the wrong thing cost?** If the cost is high and nobody has proven the problem is real, do discovery. If being wrong is cheap, skip the documents: code is the cheapest experiment.
- **Are we working towards an outcome, or implementing a solution someone brought?** A solution everyone likes can still solve the wrong problem. Write a north star that states the outcomes any solution has to deliver.
- **Does the behavior pass through several stages or actors, and does it matter how it fails?** Write a flow. If people could disagree about what the system should do, settle it in the north star and the flow, where the argument is cheap. Otherwise it happens anyway, later, in design review or in production.
- **Could it be wrong in a way that passing tests wouldn't reveal?** Write a design.
- **Who will build it, and what will they have to go on?** If an agent will build it from a brief, write a plan. The agent will have nothing else.
- **Which of these documents already exist, and are they still accurate?** Out of the documents the work needs, start with the highest one in the chain that is missing or out of date, and work down from there. If an existing document is wrong, fix it first and carry the fix down to the documents below it. Never work around it in code.

A bug fix starts at the code. A change in behavior starts at the north star that described the old behavior. Writing the whole chain is rare.

## When you write more than one

- **Changes flow down.** Change the highest affected document first, then update each document below it until the code matches. Get agreement on each document before writing the next one; that keeps disagreements cheap.
- **Evidence flows up.** When a plan lands, the numbers it measured and any rulings it discovered move into the design, and the plan is deleted in the same commit. The findings stay, as the record of why the problem was believed to be real.
- **The work is done when the north star is true.** Merging the code is not the finish line.

## What odad does not cover

odad is for building something. Other needs have their own document types:

- To write up an established answer, findings can stand alone. To research a question, use `research` directly, even when the user supplies all the sources.
- To record a hard-won rule, write a concept.
- To describe something that already exists, write a gestalt. Never write a north star after the fact, because a north star only works if it comes before the thing it describes.
- A decision that only a person can make, raised at any stage, goes in the owning project's `docs/open-questions.md`, under the discipline that can answer it. Create the file the first time you need it. Read `../effective-markdown/open-questions/*.md` in full before adding an entry.
