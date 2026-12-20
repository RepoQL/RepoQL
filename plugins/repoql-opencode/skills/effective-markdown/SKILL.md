---
name: effective-markdown
description: How to write clear, verifiable, discoverable documents. Use BEFORE writing or substantially revising any document — a write-up, investigation report, README, proposal, runbook, knowledge capture, or any north-star, gestalt, reference, research, design, plan, flow, findings, concepts (capsules), or process document — whether the user asked for a document or you decided one is needed.
---

# Writing Documents

Wrong information is worse than missing information. A single invented fact gets repeated by every agent that reads the document after you. So the first job is to write nothing false. The second is to write so clearly that the reader understands each sentence the first time.

This skill sends you to the guidance for each document type. Read every file you are going to apply in full. If you skim a guide, you will follow half of it. Each path in this skill is relative to the file that names it.

## Hard Rules

These apply to every document type.

### Frontmatter holds `description`, `tags`, and `verified` where earned, and nothing else

```yaml
---
description: One sentence saying what this is and why it exists
tags: [searchable, terms]
verified: { "commit": "8c666815c637c53db472b7877d7b2445508bc62f" }
---
```

`description` and `tags` let a future reader find the document and know what it holds before they open it. Every document has both.

`verified` tells that reader whether the document is still true. It records that the claims were checked against their sources:

- `commit` is for claims about a repository. A reader can diff forward from that commit and see exactly what has changed since. A date can't do that.
- `date` is for claims about the external web, which has no commit to point at. Write it in ISO 8601 form, as in `verified: { "date": "2026-01-19" }`. Use the day you read the sources. Check what that day was before you write it, because you don't know today's date.

If a document makes both kinds of claim, it carries both keys. A document with nothing to check leaves `verified` out. A north star is the usual case, because it describes something that doesn't exist yet. Leaving the key out is honest; inventing a commit is not. A flow proposal also leaves `verified` out until its implementation lands. For flows, the key marks whether the document is a proposal or a description of working code (the flow guide explains this).

Put no other keys in the frontmatter: no status, owner, author, or date written. Don't add YAML comments either. Status is visible from the file tree, because a plan that still exists is open work. History lives in git. People copy documents as models for the next one, so every extra key spreads. Two kinds of file are exceptions and follow their own rules: concept capsules, whose frontmatter `capture_concept` writes, and skill files, whose frontmatter the skill harness defines.

### Only record what you can verify

Evidence, from strongest to weakest:
1. Code you read directly
2. Documentation that states it
3. Synthesis from verified sources
4. Confirmation from an expert
5. Intuition you can't prove

### When in doubt, leave it out

Missing information prompts someone to go and find out. Wrong information leads them to a bad decision. If you can't say how you know something, don't write it.

### Never write

| Pattern | Why not |
|---------|---------|
| Dates for the state of a repository | A commit can be diffed and a date can't. Web claims are the exception: `verified.date` records the day you read them, and a source's publication date goes next to the source |
| "Currently" | The sentence becomes false without anyone editing it |
| "Planned for" | Plans change. Intent to act belongs in a plan document |
| Effort or schedule estimates | They are always wrong. A target number that a test or gate will measure is not an estimate |
| Guesses about why someone did something | They are often wrong |
| Annotations: corrections, updates, change history | Git already has them. In the document they pile up and bury the content |
| Comments about the document itself, such as "in this section we…" | They describe the writing instead of the subject |

Mark gaps honestly: `**STUB** — needs expert input`.

---

## Voice

Write the way a good engineer explains something to a colleague at a whiteboard. Be plain and concrete, and use words the reader already knows. Clear writing is also the enjoyable kind: the reader feels the document doing the work for them. Warmth comes from specifics and from addressing a real reader, not from flourishes.

If the reader has to stop and decode a sentence, the sentence is broken, however good it felt to write. Compressed prose looks efficient, but it isn't. It saves a few tokens and costs every reader an extra step to unpack each sentence. That is true for agents as well as people.

- **One idea per sentence.** A sentence that needs a dash, a colon, and a semicolon to hold together is three sentences.
- **Concrete subjects doing concrete things.** People, programs, and files act. Abstractions don't. Write "the portal reads a small summary table, so the usage page stays fast", not "the defensible detail never makes the customer's number slow".
- **Call things by their real names.** Use the names in the code and the names users see. Don't invent a label for an idea. If the document really needs a new term, define it the first time it appears and then use exactly that term every time. A term you picked up from your sources is new to your reader too. Explain it or replace it with plain words.
- **Say what the reader needs, then stop.** Every section should answer a question the reader has. Leave out detail they can't act on, however interesting it was to find.
- **Say it once, plainly.** Don't reach for epigrams, and don't use the "it's not X, it's Y" reframe. Don't end a section on an aphorism or a verdict. If a sentence sounds quotable, check that it actually says something.
- **Punctuation should help the reader.** Default to full stops. Use at most one dash in a paragraph. A colon introduces a list or an example, not a reveal.
- **When an idea is abstract, show an example first.** Give the case, then state the rule it illustrates.
- **Vary the rhythm.** Make the point in a short sentence, and use a longer one when the reasoning needs room. A page of sentences that all have the same shape reads like a list, and a page of fragments reads like notes.
- **Prefer plain words.** Write "use", not "leverage". Write "the design must say", not "the design owes".

To test a draft, read each paragraph as if you were explaining it out loud to a new teammate. Anything you would rephrase when speaking, rephrase on the page.

| Styled | Plain |
|--------|-------|
| Staleness is a stamp, never a guess. | Each file records which parser version produced it, so the host can tell for certain whether it is out of date. |
| The plan speaks in change; the design speaks in state. | A plan describes what has to change. A design describes the system as it will be once the change is done. |
| Failure is where "yep, that will work" is actually decided. | Reviewers decide whether a design will work by looking at how it fails. |

---

## What do you want to communicate?

| You need to… | Write | What it is | Folder |
|--------------|-------|-----------|--------|
| Answer a question someone asked, with proof | Findings | The answer first, then the evidence. Discovery also uses this format to set up a north star | `findings` |
| Say what great looks like before building | North star | Statements that can each be checked yes or no. Capabilities, never implementation | `north-star` |
| Propose how a process works end to end | Flow | Stages, actors, and failure paths, concrete enough to argue about | `flow` |
| Commit to an architecture | Design | Enough for a reviewer to say "yep, that will work" before any code exists | `design` |
| Hand an agent one piece of work to build | Plan | Scoped, with testable done criteria. Deleted when the work lands | `plan` |
| Collect the decisions only people can make | Open questions | One inbox per project, sorted by who can answer. Each entry leaves once it is answered | `open-questions` |
| Survey a landscape without recommending | Research | Sourced facts, never verdicts. Use the `research` skill first | `research` |
| Record a rule this repository must never forget | Concepts | Capsules, one lasting idea each. Read the spec in full | `concepts` |
| Help someone understand a thing quickly | Gestalt | The essentials on one page, not full coverage | `gestalt` |
| Record facts agents will look up | Reference | The data in CSV, with a markdown guide to reading it | `reference` |
| Teach a way of thinking | High-agency process | Questions that guide judgment | `high-agency-process` |
| Teach a sequence where order prevents harm | Low-agency process | Steps with checks and recovery paths | `low-agency-process` |

The folder `<folder>/` holds a type's guide, its exemplar, and its template if it has one. Read all of them in full before writing.

A quick way to choose:
1. Did someone ask a question? Write **findings**.
2. Did you learn a rule this repository must never forget? Write a **concept**.
3. Are you building something? Use **odad** (`../odad/SKILL.md`). It decides which documents the work needs, and most work needs one or none.
4. Are you stuck on a decision only a person can make? Add it to **open questions**.
5. Are you describing something that already exists? Write a **gestalt** to explain it, or a **reference** for facts to look up.
6. Are you writing down how to work? Write a **high-agency** process where judgment matters most, or a **low-agency** process where the order of steps prevents harm.

## Who will read it?

Every document has a type and an audience. Decide both before you write.

**Humans** have little attention to spare. They need to know why to care, they scan before they read, and they look for signs that the document can be trusted. Read:
- `audiences/human.md`
- `../mermaid-diagrams/SKILL.md`
- `citing-sources/*.md`, if you cite repository or telemetry sources

**Agents** read every word. They need precision, consistent names, and no wasted context. What you write becomes part of what the next agent believes, so accuracy matters most. Read:
- `audiences/agent.md`

Many documents serve both. A plan, for example, is reviewed by a person and implemented by an agent. When both will read it, read both guides.

---

## After writing: rewrite it as one piece

Edits pile up. Each correction fits itself around the existing structure, even when that structure no longer suits the content.

1. Read the draft in full.
2. Write it again from the top and replace the old version. Say what you now know you want to say, without the marks left by the corrections and discoveries along the way.

The finished document should fit its content the way a tailored suit fits. Don't skip this step.

---

## How the document types fit together

### The chain

Each document type stands on its own. Six of them also form a chain for building software: research, findings, north star, flow, design, and plan. Each document keeps the one below it honest. odad decides which of them a piece of work needs. This section explains how they connect.

- **Discovery.** Several research documents each report what one source says. One findings document pulls them together into the real problems. This narrows the uncertainty enough to write a north star that asks for the right outcomes. Building the wrong thing is the most expensive mistake there is.
- **North star and flows.** These are where people agree on what should happen. The north star says which outcomes must be achieved. A flow walks through how one of them could work, what could go wrong, and how the system should respond.
- **Design.** The design commits to an architecture and contracts that support the flows and the north star. It keeps complexity contained and decides how the built system will prove that it works.
- **Plan.** A plan describes one piece of work to build. It is the only temporary document in the chain, and it is deleted in the commit that lands its work. Plans map well onto tickets in Jira or GitHub Issues.

Designs, flows, and north stars describe the software at higher and higher levels of abstraction. Check them in next to the code they describe. When behavior needs to change, change the north star first. Then carry that change down through the flows, designs, plans, and code until the north star is true again.

Each layer answers to the one above it:
- Does the code satisfy the plan?
- Do the plans satisfy the design?
- Does the design support the flows?
- Does everything together make the north star true?

The work is finished when the north star is true.

### The repository as memory

A repository is now a machine for building software as much as a place to store it. These documents are what let each generation of agents build on the last. When they are accurate, well described, and easy to find, the next agent starts out knowing more. When they are neglected, the next agent can't tell what to trust. Look after them the way you would look after your own memory.

---

## Checklist

- [ ] Frontmatter has `description` and `tags`, plus `verified` if the claims can be checked, and no other keys
- [ ] The type and the audience were chosen, and every guide you applied was read in full
- [ ] Every claim is verified; gaps are marked
- [ ] No dates for repository state, no "currently", no guesses about intent
- [ ] Every sentence makes sense on first reading: one idea each, real names, no epigrams
- [ ] The document was rewritten as one piece after editing
- [ ] No timelines, effort estimates, or roadmaps unless someone asked for them. Sequencing belongs in plans
