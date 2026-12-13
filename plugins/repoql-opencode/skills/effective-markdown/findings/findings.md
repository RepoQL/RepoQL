---
description: Guide for writing findings documents — answer first, then evidence; including the discovery synthesis that pulls a research corpus together into the real problems a north star must solve.
tags: [skill, effective-markdown, findings, discovery]
---

# Writing Findings Documents

Someone asked a question. Answer it, then prove the answer.

Questions arrive in two ways. Sometimes a person asks one, such as "how does SMS delivery work?", and one document answers it with evidence. Sometimes the work ahead raises one: what should we build, and in what context? The answer to that is a discovery. Several research documents each report what one source says, and one findings document pulls them together into the real problems. Both use the same format. A discovery then feeds a north star.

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
A discovery is several research documents that report what their sources say, pulled together by one findings document that draws the conclusions.

**Example**
Research documents, one source each: telemetry (what users actually do), interviews (what they say), the market (what exists elsewhere), the existing architecture (what constrains the work), and research the repository already has (cited, not gathered again). One findings document: the real problems, ranked, in the context that limits them.
//BOUNDARY: Research documents never draw conclusions, and the findings document never gathers new evidence. Keeping reporting and conclusions in separate documents means each can be trusted for what it is.

**Depth**
- Each research document covers one source and follows that source's rules of evidence. The research guide describes the rules for each kind of source
- The findings document's evidence is the research documents themselves. Cite them rather than copying from them, because copies drift apart
- The north-star author reads the findings document first, and follows the citations only where a problem needs more depth
- A discovery is permanent. Long after the north star ships, it records why these problems were believed to be real

## Capsule: ProblemsNotSolutions

**Invariant**
A discovery says what is true and what it costs. It never says what to build.

**Example**
A finding: "Keyword search fails on conceptual queries. 41% of sessions end in a chain of reworded searches." Overreach: "We should build semantic search." The first is evidence. The second is a decision that belongs to the north star, presented as if it were a fact.
//BOUNDARY: Judgments about what is true are the discovery's job: rank the problems, weigh the evidence, and say which problems limit which. Decisions about what to build belong to the north star, which is written with the whole context in view.

**Depth**
- A solution stated in a discovery disguises a decision as evidence, and every later document inherits it without questioning it
- Rank problems by the weight of the evidence, not by which solution sounds exciting. Where one problem limits the others, say so
- The evidence will frame some decisions it can't make. Hand each one on with the evidence that frames it. Apply the open-questions admission test: complete the sentence "this has to wait because only ___ can say". If the blank is a person (someone with the authority, the taste, or knowledge the repository doesn't have), add the question to the owning project's `docs/open-questions.md` and link it from here. Otherwise it goes to the north star

## Capsule: DeclaredBlindSpots

**Invariant**
A discovery names the sources it couldn't consult.

**Example**
"There is no enterprise feedback; every interview subject came from one team of nine." This sits next to the ranking it weakens. "Firefox was not measured, because the application isn't installed." This is recorded as a gap and never filled in by guessing.
//BOUNDARY: An unnamed gap reads as "there was nothing to find". A north star built on unnamed gaps treats them as certainties.

**Depth**
- For each blind spot, say what consulting it could change. That tells the north-star author how much weight the ranking can bear
- "Users don't do X" and "our instruments can't see X" are different findings. Say which one you have

## Who reads it

| Reader | What they need |
|--------|----------------|
| The person who asked | The answer, first, and evidence they can spot-check without redoing the work |
| The north-star author | The list of problems and their context, complete enough to write the outcomes from this document alone |
| A person reviewing a discovery | Five minutes to judge: are these the real problems, and what is missing? |
| Future sessions | A record of why these things were believed, for when the north star is questioned |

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

The findings document sits next to the north star it will feed. The research documents sit with the rest of the repository's research.

```markdown
---
description: Discovery for [capability], the problems its north star must solve, ranked by evidence
tags: [findings, discovery, ...]
verified: { "commit": "[the commit the research documents were read at]" }
---

# [Capability]: Discovery

**Question**: What problems should the [capability] north star solve, and in
what context do they occur?

---

**Finding**: [The problems, ranked by the weight of their evidence. Make it
complete: a north-star author who stops here should know every problem.
Where one problem limits the others, say so.]

---

## The context that limits what counts
[The constraints the system operates under, which filtered every finding below.]

## The research
| Document | Source | What it establishes |
|----------|--------|---------------------|

## Problem: [name]
[What is true and what it costs, with citations into the research documents.]
> [research document, section](link): what it shows

## Open questions handed on
[Decisions the evidence frames but can't make, each with the evidence that
frames it. The ones the north star can settle go to it. The ones only a
person can settle go to the owning project's `docs/open-questions.md`, and
are linked here.]

## Not consulted
[Sources that would be relevant, why they weren't available, and what each
could change.]
```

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
| The research table | In a discovery, so the reader can see at a glance what was consulted |
| Open questions | In a discovery, for decisions the evidence frames but can't make. Link a person's decisions out to `docs/open-questions.md` |
| Not consulted | In a discovery, always. Leaving it out would suggest the coverage was complete |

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
- For a discovery: could the north-star author write the outcomes from this document alone? Which source you didn't consult would most change the ranking?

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
| Problems left unranked | If every problem looks equal, the reader learns nothing. Ranking is the judgment you owe them |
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
- [ ] Discovery: problems are ranked, with no verdict about what to build
- [ ] Discovery: the research table is present, one research document per source
- [ ] Discovery: open questions are handed on with their evidence, to the north star or to `docs/open-questions.md` when only a person can decide
- [ ] Discovery: sources not consulted are named, with what each could change

## Exemplars

`exemplar.md` is an answered question: how SMS delivery works.
`exemplar-discovery.md` is a discovery: research documents pulled together into the problems a north star must solve.
