---
name: effective-markdown
description: How to write clear, verifiable, discoverable documents. Use BEFORE writing or substantially revising any document — a write-up, investigation report, README, proposal, runbook, knowledge capture, or any north-star, gestalt, reference, research, design, plan, flow, findings, concepts (capsules), or process document — whether the user asked for a document or you decided one is needed.
---

# Writing Documents

## Who will read it?

Imagine you've already paid to generate the embeddings that make your code searchable. You upgrade the search tool, open the dashboard and see progress bars moving again on every repository.

“Is that expected?”

“Yes. This upgrade checks every file.”

Would you close the dashboard and get back to work? In the exchange that prompted this example, the reader had to ask another question.

“Am I paying for embedding twice?”

**What is it like to be the reader at the moment they reach for this document?** Try to pick up the thought they were halfway through. What can they see from where they are? What are they trying to do? What might it cost them to trust your answer?

An engineer and an agent investigating the bill need much the same thing. What counts towards that progress bar? Where can they check which embeddings the provider billed for? If the records can't settle it, say so.

Now give the same exchange to an agent redesigning the dashboard. What matters here is that the progress bar could be perfectly accurate and still leave you wondering whether to stop the work.

Cover up the last line of that exchange. What else might the reader have needed? Perhaps someone was waiting for a search result. Empathy can help you see possibilities. Check your guess against what the reader tried, where they stopped and what they asked next. If it would change what you write and you can ask them, ask.

Sometimes a direct answer or a working link is enough. When a document will help, let the reader's need shape what goes into it. Choose the [audience guidance](#how-will-the-reader-encounter-it) that fits how they'll read it.

This skill sends you to the guidance for each document type. Read every file you are going to apply in full. If you skim a guide, you will follow half of it. Each path in this skill is relative to the file that names it.

## What should the reader be able to work out afterwards?

A team has a page for every service. Each page accurately describes what the service does and links to every service it calls. Identity goes down. Can people who are already signed in keep working?

You could add the answer to the Identity page. Now someone asks why a person whose access they just removed can still open a report. What would you have to explain once for a reader to work out both answers?

In the [Identity example](gestalt/exemplar.md), Reports decides whether to open a report using a copy of the person's permissions that Identity signed earlier. The same copy that lets someone keep working during an outage can let them keep access after an administrator removes it. Where would you have to make a change for revocation to take effect immediately?

Think about a time you had to learn what you're writing about. What used to look the same to you that you now treat differently? What looked unrelated until you understood how it worked? Keep enough of that experience for another reader to make the connection.

When a story helps, pause just before the discovery. What does the reader believe by now? What would they expect to happen next? If they'd shrug at something that took you by surprise, what did you know at that point that they don't?

## Hard Rules

A single invented fact can pass from a document to an agent's answer and into the next document. Check what you write. Make each sentence clear on the first reading.

These rules apply to every document type. When a reference includes a data file, follow that format’s own schema for the data.

### Markdown frontmatter holds `description`, `tags`, and `verified` where earned

```yaml
---
description: One sentence saying what this is and why it exists
tags: [searchable, terms]
verified: { "commit": "8c666815c637c53db472b7877d7b2445508bc62f" }
---
```

Give each Markdown document a `description` and `tags`. In RepoQL a reader may choose among dozens of files from their descriptions alone. Name what the reader can find here. For a page about a single function, that might include its signature.

`verified` records the revision you checked or the day you checked a web source. It gives the next reader a starting point for checking what has changed.

- `commit` is for claims about a repository. A reader can diff forward from that commit and see exactly what has changed since. A date can't do that.
- `date` is for claims about the external web, which has no commit to point at. Write it in ISO 8601 form, as in `verified: { "date": "2026-01-19" }`. Use the day you read the sources. Check what that day was before you write it, because you don't know today's date.

If a document makes both kinds of claim, it carries both keys. A document with nothing to check leaves `verified` out. A north star is the usual case, because it describes something that doesn't exist yet. Leaving the key out is honest; inventing a commit is not. A flow proposal also leaves `verified` out until its implementation lands. For flows, the key marks whether the document is a proposal or a description of working code (the flow guide explains this).

Put no other keys in the frontmatter: no status, owner, author, or date written. Don't add YAML comments either. Status is visible from the file tree, because a plan that still exists is open work. History lives in git. People copy documents as models for the next one, so every extra key spreads. Two kinds of file are exceptions and follow their own rules: concept capsules, whose frontmatter `capture_concept` writes, and skill files, whose frontmatter the skill harness defines.

### Only record what you can verify

Match the source to the claim. Check behaviour in the code or a test. For a decision, find the exchange or record that settled it. A proposal can read convincingly right up to the reply that rules it out. If you draw a conclusion from several sources, distinguish what they show from what you infer.

### When an unknown changes the answer, say so

If the code shows that Reports checks a signature, you know who checks it. You still need to know where Reports gets the key before you can predict what happens during an outage. Say which observation would settle the question. Leave unsupported conclusions out.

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
- **Keep the details that change understanding.** A failed attempt may be the only way to see why the obvious approach fails. If you remove it, could the reader still recognise the same mistake in a different setting?
- **Say it plainly.** Let an observation show what's important. Avoid announcing an insight, setting up a false contrast or closing with an epigram. Return to an idea when a second example shows where the first one would mislead.
- **Punctuation should help the reader.** If a sentence asks the reader to hold several qualifications in mind, try making the condition a sentence of its own.
- **Help readers see what carries over.** If you start with an example, show which detail mattered. If you start with a principle, let the reader see it change a decision.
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
| Research a question | Discovery | Start with `research`. Write one neutral Markdown file per topic and one findings document that interprets the evidence for the reader's purpose | `research` and `findings` |
| Record a rule this repository must never forget | Concepts | Capsules, one lasting idea each. Read the spec in full | `concepts` |
| Help someone understand how something works | Gestalt | How the parts fit together, so a reader can predict behaviour and see where a change belongs | `gestalt` |
| Make facts and relationships easy to look up | Reference | How to query an existing source, a CSV or linked `.rqlobject` files and interpret the answer | `reference` |
| Teach a way of thinking | High-agency process | Questions that let the reader exercise judgment in a different case | `high-agency-process` |
| Teach a sequence where order prevents harm | Low-agency process | Steps with checks and recovery paths | `low-agency-process` |

The folder `<folder>/` holds a type's guide, its exemplar, and its template if it has one. Read all of them in full before writing. For research, load both `research` and `findings` even when the reader supplies every source. Findings can stand alone when you're simply reporting an established answer.

When several types seem to fit, start with what the reader came for.

1. Are you reporting the answer to an investigation? Write **findings**.
2. Did you learn a rule this repository must never forget? Write a **concept**.
3. Are you building something? Use **odad** (`../odad/SKILL.md`). It decides which documents the work needs, and most work needs one or none.
4. Are you stuck on a decision only a person can make? Add it to **open questions**.
5. Are you describing something that already exists? Write a **gestalt** to explain it or a **reference** for lookup. A map of a system can use both. Show how the parts fit together at the entry point and link to the records that answer detailed questions.
6. Are you writing down how to work? Write a **high-agency** process where judgment matters most, or a **low-agency** process where the order of steps prevents harm. One firm limit can sit beside a judgment call. State that limit directly.

## How will the reader encounter it?

**People** might be looking for a quick answer or settling in to learn how something works. Give them a reason to read and a way to find what they need. Read the [human audience guide](audiences/human.md) and the [diagram guide](../mermaid-diagrams/SKILL.md). If you cite repository or telemetry sources, choose the appropriate guide from `citing-sources/*.md`.

**Agents** may see a headline, an outline or one section in isolation. Read the [agent audience guide](audiences/agent.md) to help them find and interpret the right passage wherever they start.

When both will read it, read both guides. Think of a plan. A reviewer needs to judge whether the scope is right. The implementer may have only the plan to go on. What do you remember from the design discussion that they would have to guess?

---

## After writing: rewrite it as one piece

Edits pile up. Each correction fits itself around the existing structure, even when that structure no longer suits the content.

1. Read the draft in full.
2. Write it again as one piece. Remove the history of editing the page. Preserve the history of a discovery when going through it helps the reader recognise the same situation for themselves.

Try the result from the reader’s starting point. Can they find it with the words they had before they knew the answer? Imagine them replying “Yes, I know that. What I need to know is…” How would they finish the sentence?

For a page that teaches, save a question for the test. When you can, give a fresh reader the page and the question, without your notes or hints about which part applies. Listen to the reason they give. They might get the right answer by copying the example.

Working alone? Take a case you left out and answer it using only what you wrote. At each step, point to the passage that warrants the inference. Pay attention to the step that feels too obvious to need a reason. That's where you may be supplying something from memory.

Try changing a detail that *looks* important. Then change one that *is*. Where did the reader's reasoning diverge from yours? Check the evidence together. Sometimes the reader has spotted a condition you missed.

---

## How the document types fit together

### The chain

Six document types work together when building software. They are research, findings, north star, flow, design, and plan. Each document keeps the one below it honest. odad decides which of them a piece of work needs. This section explains how they connect.

- **Discovery.** Research brings the evidence together by topic. For ODAD, the findings document ranks the problems that evidence reveals. This narrows the uncertainty enough to write a north star that asks for the right outcomes. Building the wrong thing is the most expensive mistake there is.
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

- [ ] Markdown frontmatter follows the rules for this type of document. Record `verified` only for claims you checked
- [ ] The document serves the reader's purpose. You chose the type and read every applicable guide in full
- [ ] Claims are supported and the reader can tell which questions remain open
- [ ] Where the aim is understanding, the reader can reason through an unfamiliar case
- [ ] No dates for repository state, no "currently", no guesses about intent
- [ ] Each sentence makes sense on first reading. Terms match the names readers will encounter
- [ ] The document was rewritten as one piece after editing
- [ ] No timelines, effort estimates, or roadmaps unless someone asked for them. Sequencing belongs in plans
