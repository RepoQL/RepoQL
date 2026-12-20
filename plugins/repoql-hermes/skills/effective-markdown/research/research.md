---
description: How to organise the evidence for a discovery by topic so readers can use it again when the question changes.
tags: [skill, effective-markdown, research, discovery]
---

# Writing research documents

Imagine opening a search result and recognising the solution to your problem. Now imagine opening the very same result, reading it twice and asking a colleague for help. The search log records one click either way.

A person deciding whether to count clicks as successes needs that distinction. So does the colleague who keeps getting interrupted. They need different answers, but they can share the research.

The `research` skill guides the inquiry from the start. Every discovery leaves **one Markdown file per topic** and **one [findings document](../findings/findings.md)**. These are the two halves of the same job. This guide covers the topic files.

## Where does one topic end?

Name a file for a question someone might come back with. "How do developers find code when they don't know its name?" is one topic. Put the query logs and interviews that bear on it together. Readers can see where the two agree, where they conflict and what each can tell them.

Would someone come back separately to understand how developers inspect the matches they get? Give that question its own file. The same interviews may answer both questions. Cite the relevant passage in each file. If two topics need the same observation, record it once and link to it from the other.

Keep comparable options together when the comparison answers one question. A new source, a second researcher or another row in a table is no reason to split a topic. Where an existing document already covers the topic, check it and link to it.

## What can the reader rely on?

Describe the scope early. Gather related observations under headings a reader could link to. Tables help people compare like with like. Prose gives you room to show why two apparently comparable numbers measure different things.

Keep the source beside each claim. When a source gives an opinion, say whose it is. Preserve the disagreement if the evidence leaves it open.

| Source | What a reader needs to check the claim |
|--------|-----------------------------------------|
| Telemetry | The query, time window and population for each number. Which events could the instruments miss? |
| Interviews and feedback | Who said what, the sample and how it was selected. Quote word for word where the exact words matter |
| The market and the web | A link, publisher and publication date where available. `verified.date` records the day you read the sources |
| Existing architecture | The code, commit and line range. Use `verified.commit` for the revision you checked |
| Existing research | A link to the relevant section and the limits of what it established |
| Records supplied by the reader | Identify the record and passage. If you only saw a summary, attribute it to whoever supplied it. Leave out links and verification details you don't have |

A calculation someone can repeat from the observations belongs with them. Show the inputs and the arithmetic. Explain what the result means for the decision in the findings.

Use each source's rules wherever it appears. A file that draws on code and the web can carry both verification keys.

## Where does judgment belong?

"Seven of the nine developers interviewed said they routinely scrolled past the first screen" belongs with the evidence. So does the observation that the log records which result they clicked and never asks whether it helped.

"Counting a click as success could hide the very failures we're trying to measure" belongs in the findings. The reader can now see how you got there. If they dispute what success means, they can still use the research.

## Read the same evidence twice

Start with [finding existing code](finding-code.md) and [inspecting search results](inspecting-results.md). In this fictional example, two people come to that research with different questions.

- A team lead wants to know [whether they can report a failure rate](search-measurement.md).
- A team about to invest in search asks [which problems matter most](../findings/exemplar-discovery.md). They also need the [constraints on where search runs](local-search.md) and an existing [survey of embedding models for laptops](exemplar.md).

Read the openings side by side. What would the team lead lose if you gave them the second answer?

The [topic template](template.md) shows what to keep with each observation.
