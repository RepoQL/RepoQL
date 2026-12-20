---
description: Guide for writing open-questions documents — the standing inbox of decisions only a human can make, routed by discipline, one controlled question each.
tags: [skill, effective-markdown, open-questions, decisions]
---

# Writing Open-Questions Documents

Work raises questions it can't answer on its own. This document is where those questions wait, addressed to the people who can answer them.

Each project keeps one, at `docs/open-questions.md` in the project that owns the work. Create it the first time a question needs a person. Any stage of the work can add to it: discovery, design, a plan partway through implementation, or a review. Documents that are blocked on an entry link to it. It holds only questions a person must answer; everything else gets settled where it came up. Answers arrive in a working session or a review, never in the file itself.

## Capsule: OnlyHumanDecisionsEnter

**Invariant**
A question goes in only when the answer has to come from a person: someone with the authority, the taste, or knowledge the repository doesn't hold.

**Example**
"Does the invite email render in Outlook?" stays out, because sending one will tell you; it belongs in a plan as something to check. "Can members send invites, or only admins?" goes in, because it is policy, and only the person who owns the policy can set it.
//BOUNDARY: "A person would know faster" is not a reason to add a question. The answerer's attention is the scarcest resource in the process. Spend it only where the work is truly stuck without them.

**Depth**
- Three kinds of question qualify. Authority: only they may decide, as with pricing, promises, and policy. Taste: they own the look or feel. Outside knowledge: legal position, business intent, or another team's plans
- Questions the implementer can settle by checking something stay in the plan as decisions to make during the build. They never move here
- A discovery hands some open questions to the north star, where the author can decide them with the full context in view. The ones that need a person come here instead, linked from the findings document
- The admission test is to finish the sentence "this has to wait because only ___ can say". If the blank is filled by an experiment or a document rather than a person, the question doesn't belong here

## Capsule: WrittenForTheAnswerer

**Invariant**
Write the document for the person who will answer, not for the person asking. Choose the structure, visuals, and links for their reading.

**Example**
The asker knows the codebase well and could write `AcceptPage.tsx:30`. The answerer is on their phone between meetings. They get [the accept page joins the signed-in account without checking it matches the invite (AcceptPage.tsx, lines 30–58)](https://github.com/acme/relay/blob/4b7d21e/app/invites/AcceptPage.tsx#L30-L58), and two sentences on why it matters.
//BOUNDARY: Writing for the answerer doesn't mean writing more. Their attention is still scarce. It changes the form, not the length.

**Depth**
- The human-audience guide (`../audiences/human.md`) applies in full: say why it matters first, make it easy to scan, show your sources, and avoid the patterns it lists. Use the mermaid skill when a shape needs showing
- The effort is lopsided on purpose. The asker writes once with everything in their head; the answerer reads once with nothing in theirs. Put the work on the writing side
- Assume the answerer has no editor and no checkout. They read it where it renders: on GitHub, in a review tab, or on a phone
- Each entry speaks plainly and directly to the answerer. The controlled language in OneControlledQuestion is how

## Capsule: RoutedByDiscipline

**Invariant**
File each question under the discipline that can answer it, such as product, UX, engineering, or legal. Never file it under the piece of work that raised it.

**Example**
An invitations plan raises "what happens at the seat limit?". It looks like an engineering question, but it is a product decision, so it goes under Product.
//BOUNDARY: A section exists only while it holds a question. Empty sections are noise.

**Depth**
- The section heading is the address. A reader goes straight to their own discipline and reads nothing else
- One question, one discipline. When two disciplines both have to weigh in, it is usually two questions. Split them and link them to each other
- Use the disciplines this piece of work involves. There is no fixed list

## Capsule: OneControlledQuestion

**Invariant**
Each question follows [ASD-STE100 Simplified Technical English](https://www.asd-ste100.org/). The **Q:** line is one sentence of at most 20 words, and the text of the entry follows the specification's rules for descriptive writing.

**Example**
"Should we maybe think about whether people who already have an account ought to get some kind of different accept experience?" becomes "Which account must the accept page use when the signed-in account does not match the invite email?"
//BOUNDARY: The controlled language applies to the entries: the question, the stakes, the options, and the while-open line. The title, introduction, and section headings are ordinary plain prose.

**Depth**
- The **Q:** line covers one topic in at most 20 words, and it starts the entry. Don't put a label above it or a date beside it
- Entry text keeps the descriptive limits: sentences of at most 25 words, paragraphs of at most six sentences, active voice, and simple tenses
- Use approved words in their approved meanings, one meaning per word. Technical names and verbs outside the dictionary are allowed, so "SSO", "workspace", and "webhook" are fine. Link any term the answerer might not know
- If a technical name has an irregular plural, such as corpus and corpora, keep the singular and write the sentence around it
- Keep the articles. "Can we change invite format?" reads like a telegram. "Can we change the invite email format?" is a sentence
- If a question won't fit in 20 approved words, it is really two questions, or it isn't ready yet. Failing to compress it tells you something
- The point of controlled language is that each sentence has only one reading, so the answer has a single target. It also keeps the entry plain without anyone having to ask

## Capsule: AnswerableInPlace

**Invariant**
Each entry holds everything the answerer needs: why the question exists, what depends on it, the options and their consequences, and what happens while it waits.

**Example**
Below the question come two sentences on what is at stake. Then: "**Option A**: block the acceptance and ask the admin to upgrade. **Option B**: accept, and add one seat to the next invoice." Then: "**While open**: invites send without a seat check. Everything else proceeds."
//BOUNDARY: Context is one paragraph, not a briefing pack. Link to the detail; the entry holds only what the decision depends on.

**Depth**
- The **While open** line is required. It says either "blocked: nothing ships on X" or "proceeding on [assumption]; a late answer costs [what]". That turns silence into a visible decision to accept the default, with its cost stated
- Options come with their consequences, never with a recommendation disguised as framing. If the asker leans one way, the lean goes in the while-open line as the working assumption, clearly marked as the asker's
- Say what the answer unblocks, so the answerer knows what their five minutes buys

## Capsule: LinksAHumanCanWalk

**Invariant**
Every link must work for the answerer when they click it. The link text says what it shows, and line ranges point at a fixed commit.

**Example**
`[the invite row has no expiry (schema.sql, lines 41–52)](https://github.com/acme/relay/blob/4b7d21e/db/schema.sql#L41-L52)`, rather than `db/schema.sql:41`, which only an agent with a checkout can follow.
//BOUNDARY: Agent notation, such as file paths, `file:///` and `help:///` URIs, and symbol fragments, belongs in documents agents implement. Here it leads nowhere.

**Depth**
- Pin line ranges to a commit, so the entry shows the answerer exactly what the asker saw, however long the question waits. `../citing-sources/` has the permalink format for each platform
- The link text says what it points at, so the reader can decide whether to click without clicking
- Use a screenshot when the question is about how something looks. Use a diagram only for a shape one sentence can't describe; the value test in `../../mermaid-diagrams/SKILL.md` applies
- When only part of a flow is in question, highlight that part and draw the possible answers inside it, so the reader can see at a glance what ships and what waits

## Capsule: AnsweredQuestionsLeave

**Invariant**
Answers arrive in a session or a review, never in the document. The answer goes into the document it belongs in, and the entry is deleted in the same change.

**Example**
Legal replies on the pull request: "90 days, then delete. Legitimate interest covers the invite." The design's retention section gains that sentence, and the entry is deleted in the same commit.
//BOUNDARY: There is no Answer field. A question whose answer is known but which is still in the file is the defect. The conversation and git history are the record.

**Depth**
- When nothing is waiting on a person, the document is empty, and that is its normal state
- The answerer replies where they are reading: a Claude Code session or a pull request comment. The session that receives the answer is responsible for moving it into place
- Answers go where settled facts live: designs and north stars. If an answer makes a sentence in a design false, rewrite the design in the same change

## Who reads it

| Reader | What they need |
|--------|----------------|
| The answerer | Only their own section, readable in five minutes: the question, what is at stake, and the options. They reply in the session or on the review |
| The session that receives the answer | Enough context to put the answer in the right document and delete the entry without working anything out again |
| A reviewer | One scan to see what the work is waiting on |

## Structure

```markdown
---
description: Open questions for [the piece of work], the decisions waiting on people
tags: [open-questions, ...]
---

# Open Questions: [the piece of work]

[At most one plain sentence, linking the design or north star.]

## Product

**Q: [One ASD-STE100 sentence, no more than 20 words.]**

[A few controlled sentences: why the question exists and what depends on it,
with links the answerer can follow. The options and their consequences, where
they can be listed.]

**While open**: [the working assumption and what it costs, or what is blocked].

## UX

…
```

## Deciding what to include

| Element | Include when |
|---------|--------------|
| The controlled question | Always, in bold, as the entry's first line |
| What is at stake | Always, in a few controlled sentences |
| Options with consequences | The possible answers can be listed |
| The while-open line | Always, so that silence has a visible cost |
| A diagram or screenshot | The question is about how something looks, or a shape one sentence can't describe. The mermaid value test applies |
| Links to waiting documents | A plan or design is blocked on the entry |
| `verified` | Never. The entries are questions rather than claims, and each link pins its own commit |

## What to avoid

| Pattern | Problem |
|---------|---------|
| A question the implementer could settle | Plans handle those. A person's attention is the scarcest resource in the process |
| Compound questions: "…and…", "…or should we…" | Two readings mean two targets. Split them |
| Entry text outside the controlled language: long clause chains, slogans, reframes | The entries follow STE. Both decoration and vagueness break it |
| A recommendation disguised as framing | It biases the options. A lean belongs in the while-open line, marked as the asker's |
| Agent notation, such as `path:line` or `help://` URIs | Useless to a reader without a checkout |
| "See here" and bare URLs | The reader has to click to find out what the link even is |
| A missing while-open line | A question with no visible cost waits forever |
| An answer written into the file | Answers arrive in sessions and reviews. An entry leaves by being deleted, not by being completed |
| An archive of settled questions | Answers move into their documents and the entries leave. Git is the archive |
| Sections named after where questions came from, such as "questions from plan 03" | Sort by who answers, never by where the question arose |

## Checklist

- [ ] Every **Q:** line is one sentence of at most 20 words, on one topic, with one reading
- [ ] Every entry's text follows STE's descriptive rules: at most 25 words a sentence, active voice, simple tenses, approved meanings
- [ ] Every question sits under the discipline that answers it, and sections exist only where questions do
- [ ] Every entry has its stakes, its options and their consequences where they can be listed, and a while-open line
- [ ] Every link to a line range is a commit permalink, with link text that says what it shows
- [ ] Nothing here could be settled by an implementer reading or trying something
- [ ] Answered questions are gone, each answer moved into its document
- [ ] The document would be fine if it were empty

## Exemplar

`exemplar.md` shows the decisions waiting on people during a team-invitations feature.
