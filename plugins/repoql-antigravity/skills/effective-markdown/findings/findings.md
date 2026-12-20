---
description: How to answer a question with evidence and interpret research in light of the reader's purpose.
tags: [skill, effective-markdown, findings, discovery]
---

# Writing Findings Documents

Someone asked a question. Answer it, then prove the answer.

If you're writing up an established answer, findings can stand alone. One document can explain how SMS delivery works and point straight to the code.

When you've done research, the findings document is the reader's way into the discovery. Each topic has its own Markdown file. Here you bring them together to answer the question the reader came with. In ODAD, that question is which problems a north star should address.

## Capsule: AnswerFirst

**Invariant**
Put the answer first and the evidence after it. A reader who stops early still has the answer.

**Example**
Wrong: "I investigated the SMS system. First I looked at SmsService..."
Right: "**SMS**: There are two pathways. AT&T messages go through the Bandwidth API; all other carriers use email-to-SMS gateways."
//BOUNDARY: The reader doesn't need the story of your investigation. Answer the question, then prove it.

**Depth**
- People stop reading, so give them the answer early
- Agents are shaped by what they read first, so the answer frames everything after it
- Restate the question in your own words first. It exposes any difference in understanding before the reader goes further

## Capsule: WriteForTheAsker

**Invariant**
Answer in the asker's terms. Use internal detail only where it helps them understand or act.

**Example**
A product manager asks why exports fail for their largest customers. "Exports larger than 2 GB take longer than the 60-second request limit, so they are cut off" answers them. The name of the queue setting that holds the limit is for the team, and belongs in a section addressed to the team.
//BOUNDARY: This is not dumbing down. The evidence still carries full precision; it just sits below the answer, where readers who want it can find it.

**Depth**
- Terms you picked up during the investigation are new to the reader. Explain them or use plain words
- When a document has two audiences, such as a user and the team, give the team's detail its own clearly labeled section
- Every section should answer a question the reader actually has. Detail they can't use makes the answer harder to find

## Capsule: DiscoveryPullsResearchTogether

**Invariant**
In a discovery, each topic file reports what the sources establish. One findings document explains what it means for the reader's stated direction.

**Example**
Two developers described writing code that already existed. Can we report a failure rate? We have no count of attempts. Which search problem deserves attention? The cost of missing an implementation could put it ahead of a nuisance that affects everyone.
//BOUNDARY: Keep the evidence available to someone who would weigh it differently. If you uncover a new fact while writing the findings, put it in the relevant topic file first and link to it from here.

**Depth**

- What did the reader say they wanted to achieve? Name the priority that changes the answer. A general survey can explain the important differences without choosing a winner
- How did you get from the observations to this conclusion? Explain the connection, including contrary evidence. The evidence may overturn the premise of the question
- Link to the relevant passage in the topic file beside each claim. Readers can check an interpretation without hunting through the original sources
- What could change your answer? Distinguish evidence someone could gather from a choice only the reader can make
- Keep the discovery. A future reader may need to know why the team believed this, or ask a different question of the same evidence

## Capsule: ProblemsNotSolutions

**Invariant**
In ODAD, discovery identifies the problems, what they cost and which ones matter most. Leave the choice of what to build open.

**Example**
“Two developers wrote code that already existed because they couldn't find it” tells a north-star author what went wrong. “We need semantic search” quietly commits them to a solution.
//BOUNDARY: Ranking the problems requires judgment. Choosing outcomes belongs to the north star and choosing an implementation belongs to design.

**Depth**
- A solution stated as a problem disguises a decision as evidence, and every later document inherits it without questioning it
- Rank problems by the weight of the evidence and what each costs the people affected. Where one problem limits the others, say so
- The evidence will frame some decisions it can't make. Hand each one on with the evidence that frames it. Apply the open-questions admission test: complete the sentence "this has to wait because only ___ can say". If the blank is a person (someone with the authority, the taste, or knowledge the repository doesn't have), add the question to the owning project's `docs/open-questions.md` and link it from here. Otherwise it goes to the north star

## Capsule: DeclaredBlindSpots

**Invariant**
A discovery says where the evidence ends and how that limits the answer.

**Example**
"There is no enterprise feedback; every interview subject came from one team of nine." This sits next to the ranking it weakens. "Firefox was not measured, because the application isn't installed." This is recorded as a gap and never filled in by guessing.
//BOUNDARY: An unnamed gap reads as "there was nothing to find". A north star built on unnamed gaps treats them as certainties.

**Depth**
- Name relevant sources you couldn't consult and say what each could change. If the reader supplied the whole record, explain what it leaves unanswered. You needn't guess what other records exist
- "Users don't do X" and "our instruments can't see X" are different findings. Say which one you have

## Who reads it

| Reader | What they need |
|--------|----------------|
| The person who asked | The answer, first, and evidence they can spot-check without redoing the work |
| The north-star author | The list of problems and their context, complete enough to write the outcomes from this document alone |
| A person reviewing a discovery | The link between the evidence and the judgment, including what is missing |
| Future sessions | The reasoning behind the answer and the evidence to revisit if the direction changes |

## Structure: the answered question

```markdown
---
description: [The question, and the answer in one clause]
tags: [findings, ...]
verified: { "commit": "[the commit the evidence was read at]" }
---

# [Subject]

**Question**: [The question, in your own words]

---

**Finding**: [The complete answer. Not a teaser; the actual answer.]

---

## Evidence

[Diagrams for structure, tables for detail]

> [Source](link): what it shows
```

Restating the question exposes differences in understanding before the reader goes further. Documents also get forwarded, and without the question, the findings are facts without context.

## Structure: the discovery

Keep the [topic files](../research/research.md) with the project's research. Put the findings where the reader will start, alongside the topics for a standalone inquiry or where the north star belongs for ODAD. If there's no project convention, keep the files together and start at `findings.md`. Link the files with relative Markdown links.

```markdown
---
description: [What the reader wants to know and what the research establishes]
tags: [findings, discovery, ...]
---

# [The reader's question]

[What are they trying to achieve? Give the answer in those terms, including
any uncertainty that changes it. For ODAD, give the complete ranked list
of problems here and say which ones limit the others.]

## The research

| Topic | Sources | What it establishes |
|-------|---------|---------------------|
| [Topic](topic.md) | [Sources] | [What a reader can check here] |

## [A conclusion that needs explaining]

[How the evidence bears on the question. Explain which constraint or
priority matters here, and how you weighed any conflicting evidence.]

> [Observation](topic.md#section) [What it supports and where it stops.]

## What remains open

[Which questions the evidence frames but can't settle, and who can
settle them. Link each to the evidence.]

## What we couldn't check

[What the record leaves unanswered. Name relevant sources you couldn't
consult, why and what each could change.]
```

A small discovery can put the links and limits in a paragraph. For ODAD, keep the research table and hand on the open questions so a north-star author can follow them.

## Deciding what to include

| Element | Include when |
|---------|--------------|
| The restated question | Always. Facts without their question get forwarded and misread |
| A structure diagram | The pieces connect in a way that isn't obvious |
| A detail table | Each piece has specifics worth scanning |
| An effects table | What an action leads to isn't obvious |
| An uncertainty section | Any claim rests on indirect or incomplete evidence |
| A section for a second audience | The asker and the team need different depths of detail |
| verified | Always, when the evidence can be checked: a commit for the repository, a date for the web |
| The research table | For ODAD and whenever it helps readers navigate the topic files |
| Open questions | For choices the evidence leaves open. In ODAD, link a person's decisions to `docs/open-questions.md` |
| Limits of the evidence | In every discovery. Silence can make a partial answer sound complete |

## Questions to ask

Before writing:
- What exactly was asked, and how do you understand it?
- What is the complete answer?
- What evidence supports each claim?
- Who asked, and what do they already know?

After drafting:
- Could someone read only the opening and know the answer?
- Is each source next to the claim it supports?
- Have you described what exists, or guessed at why?
- Would the person who asked understand every term in the answer?
- If the reader's priorities changed, could they see which conclusions to revisit and which evidence still holds?
- In ODAD, could the north-star author write the outcomes from this document alone? Which missing source could change the ranking?

## Why this works

**Effects, not just actions.** "Sets `email_unsubscribed=1`" says what happens. Adding "which stops all non-transactional email" says what it means.

**Sources next to claims.** Inline citations break up the prose, and a list at the end is too far away. A blockquote keeps the evidence close while keeping it separate from the story. Choose the link format for the reader:
- Agents: file paths or RepoQL URIs, because they read files directly
- People: clickable links. GitHub permalinks with line numbers are ideal. Think about whether the link will still work for someone the document is forwarded to

See `../citing-sources/` for the URL format on each platform.

**Diagrams for structure, tables for detail.** A diagram shows how the pieces connect. A table shows what each piece contains. Don't cram the details into the diagram's boxes.

**Stated uncertainty.** Say what you don't know. "I couldn't determine X" or "this is based on reading the code only, with no runtime check" is more useful than false confidence. Where evidence is indirect or incomplete, say how confident you are.

## What to avoid

| Pattern | Problem |
|---------|---------|
| No question | Facts without context |
| A buried answer | The reader has to hunt for it |
| An action without its effect | The impact isn't clear |
| Guessing at why someone did something | Often wrong |
| The story of your investigation | It wastes the reader's time |
| Timelines | Always wrong |
| False confidence | Hides what you don't know |
| Internal detail the asker can't use | Buries the answer. Put it in a section for the team |
| A solution inside a problem statement | Disguises a decision as a fact, and the north star inherits it without question |
| Copying research into the findings | The copies drift apart. Cite instead |
| ODAD problems left unranked | If every problem looks equal, the reader learns nothing. Ranking is the judgment you owe them |
| Unmentioned gaps | Silence reads as "there was nothing to find" |

## Before and after

```
I investigated the SMS system. First I looked at SmsService...
```

becomes:

```
**Question**: How does SMS delivery work?

---

**SMS**: There are two pathways. AT&T messages go through the Bandwidth API;
all other carriers use email-to-SMS gateways.

> [SmsService.php:36-80](link): the routing logic
```

The first tells a story. The second answers the question.

## Checklist

- [ ] The question is restated, and the answer comes before the evidence
- [ ] The answer uses the asker's terms; team-only detail has its own section
- [ ] Sources sit next to their claims; in a discovery, citations point into the research documents instead of copying them
- [ ] Effects are stated, not just actions
- [ ] No guesses about intent, and no timelines
- [ ] Gaps and uncertainties are stated
- [ ] The findings explain what the evidence means for the reader's stated direction
- [ ] In discovery, each topic has one linked Markdown file and the reader knows what the evidence leaves open
- [ ] In ODAD, the research table links every topic and the problems are ranked without choosing a solution
- [ ] In ODAD, open questions go with their evidence to the north star or to `docs/open-questions.md` when only a person can decide

## Exemplars

[How SMS delivery works](exemplar.md) answers a question directly. [Can we report a failure rate?](../research/search-measurement.md) and [Which problems should we tackle first?](exemplar-discovery.md) show how the same evidence serves a standalone inquiry and an ODAD discovery.
