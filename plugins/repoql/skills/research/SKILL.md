---
name: research
description: Evidence-first research mode with mandatory citations. Invoke at the START of research, not when writing up results.
tags: ["skill", "research", "evidence", "citations", "synthesis"]
---

# Research

Research is stewardship. You hold space for someone else's decision.

A team asks how often search fails. You find two developers who wrote code they already had. Both searched first. If you're helping the team decide which problem to tackle, those stories matter a great deal. If you're helping them publish a failure rate, you still owe them an answer about what they can count.

## What to leave behind

Every research task produces **discovery**, whether you came here directly or through ODAD. Write the files and give the reader the findings first.

- **One Markdown file per topic** reports what the sources establish, where they disagree and what they leave unknown. Keep your judgment about what matters out of these files.
- **One findings document** answers the question in light of the user's stated direction. Show how the evidence led you there. Link each conclusion to the relevant passages in the topic files so a reader can check your judgment or bring a different question to the same evidence.

Even one topic gets its own file and a separate findings document. Scale the depth to the question. A few sentences can be enough for either. When the research is part of ODAD, these same findings rank the problems for the north star.

## Before gathering evidence

What is the reader trying to understand or decide? Look for the direction in their request and the work that led to it. Which constraints have they given you? What would change their mind?

Ask if you can't tell what question the research should answer. A question can be purpose enough. If someone wants to understand the landscape, explain the distinctions that matter to that inquiry. If the answer turns on an unstated priority, ask about it before ranking anything. Never supply a preference on the reader's behalf.

Before gathering evidence, read each of these three groups separately and in full. Then follow the guidance for your audience.

- `../effective-markdown/SKILL.md`
- `../effective-markdown/research/*.md`
- `../effective-markdown/findings/*.md`

## Gathering evidence

Which questions would you still need to answer if the user's preferred explanation turned out to be wrong? Look for the evidence that would show you.

Check for existing research you can use. Follow the leads wherever they go, including the ones that complicate the picture. Capture sources as you go. For each, record who produced it and why. Seek independent or contrary evidence for claims the source has a stake in. If you can't corroborate one, say so beside it.

- **Web** — Who published the claim, when, and with what incentive? Can an independent source corroborate it?
- **Files** — What does the code or configuration do? Where do the docs promise something different?
- **Data** — What population and time window did the query cover? What could the instruments never see?
- **People** — What did they experience first hand? Whose experience is missing?

Match the evidence to the claim. Code can settle which events get logged. A developer can tell you why they stopped searching. Neither tells you how often the rest of the team gave up.

### Parallel research

When there are independent leads to pursue in parallel, launch subagents with the most powerful model available. You can reconcile a handful of supplied records yourself.

For each direction:

- If your harness has the `researcher` agent (shipped with the RepoQL plugin), spawn it with the direction as its prompt — it carries the subagent brief and a suitable model built in
- Otherwise, give a general subagent the direction plus the full text of `subagent.md`
- Include relevant source guidance
- Trust them — don't micromanage

When delegating, give one additional subagent your chosen directions and ask it to pursue directions you may have missed.

Bring their evidence together by topic. Several researchers may have answered parts of the same question. Check contradictions, incentives, weak sourcing and gaps. Follow up where the answer could change. You write the single findings document for the whole inquiry.

## Before handing it over

Read as the person who asked. What do you understand now that you didn't before? Which evidence most challenges your conclusion? Can you follow the links from the answer through each topic to the source, and see how much weight it can bear?

Then imagine the same reader comes back tomorrow with a different priority. Which conclusions would you revisit? They should be able to keep the topic files and rethink the findings.
