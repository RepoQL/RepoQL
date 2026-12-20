---
description: Detailed reference for writing patterns optimized for human readers.
tags: [skill, effective-markdown, audiences, human, voice, readability]
---

# Writing for Humans

People don't read like slow agents. They decide in seconds whether a document is worth their time, they scan before they read, and they stop as soon as they have what they came for. Write for that reader.

Diagrams are one of the best ways to show a person how things relate. Read `../../mermaid-diagrams/SKILL.md` before you write for a human audience.

## Capsule: AttentionEconomy

**Invariant**
A person's attention is limited, so every element on the page has to be worth reading.

**Example**
A reader opens a wall of text, decides it isn't worth the effort, and closes it. The same content with clear headings and short paragraphs gets read.
//BOUNDARY: Cutting too much loses the context that makes the rest trustworthy. Aim for short, not bare.

**Depth**
- Readers decide whether to invest within the first few seconds
- The opening decides whether the rest gets read
- Your document competes with everything else asking for their time

## Capsule: PlainVoice

**Invariant**
Write so that a person understands each sentence the first time they read it.

**Example**
Styled: "The record interprets failure; it never gates success."
Plain: "The record explains why something failed. It never decides whether something succeeded."
//BOUNDARY: Plain is not padded. Keep sentences short; just make each one say its thing directly.

**Depth**
- The effective-markdown skill's Voice section is the full rule; this capsule is the human-reader reason for it
- Readers skim. A sentence that needs decoding gets skipped, and whatever it carried is lost
- Real names beat invented ones. A reader who has to learn your private vocabulary before they can follow you will usually give up instead
- Warmth comes from specifics and from talking to the reader directly. Flourishes don't create it

## Capsule: Claudeisms

**Invariant**
Some patterns have become signs of unreviewed AI writing, and readers stop trusting a document when they spot them.

**Example**
A reader sees "It's not just X — it's Y!" and stops reading closely. The writing may be fine, but the pattern tells them the sender probably didn't read it either.
//BOUNDARY: The point is not to hide that an AI wrote it. The point is to write something that deserves the reader's attention.

**Depth**
Patterns to avoid:
- "It's not just X, it's Y" and other reframes
- Personified abstractions, such as "the detail makes the number slow" or "the design owes the reviewer"
- Invented labels for ordinary ideas, such as "the delta register" or "the room", used as if the reader already knows them
- Colon reveals, such as "The answer: simplicity."
- Lists of three by reflex, such as "fast, simple, and durable"
- Italic closing lines that sum up a section as a slogan
- A dash in every sentence
- "Key insight:" or "Critical:" labels that tell readers what to find important
- "Let's now turn to…" and other empty transitions
- "It's worth noting that…" and other openers that delay the point

None of these is wrong in itself. Readers have learned that they often mean nobody reviewed the text. When they see them, they feel their attention is being wasted.

## Capsule: MotivationFirst

**Invariant**
People need to know why they should care before they will spend attention on the details.

**Example**
Weak opening: a technical specification of the authentication flow.
Strong opening: how this stops users getting locked out, followed by the technical details.
//BOUNDARY: This is honest framing of why it matters to them, not a sales pitch.

**Depth**
- What problem does this solve for the reader?
- What happens if they ignore it?
- Why does it matter now?

## Capsule: ScanningBehavior

**Invariant**
People scan before they read, so structure the document for readers who jump around.

**Example**
A reader scrolls, reads the headings, finds the section they need, reads it, and leaves. They never see what lies between the headings.
//BOUNDARY: Scanning is how most people read documents. Design for it rather than against it.

**Depth**
- Headings are for navigation, so make each one say what its section contains
- The first sentence of each section carries more weight than the rest
- Bold the key terms a scanning eye should catch
- Give longer documents a table of contents

## Capsule: CognitiveLoad

**Invariant**
People can hold only a handful of new items in mind at once; give them more and they stop taking any of it in.

**Example**
A list of fifteen considerations shown all at once. The reader remembers about three, feels overwhelmed, and gives up.
//BOUNDARY: Grouping helps, but only so far. Decide what matters most and cut the rest.

**Depth**
- Group related items, three to five per group
- Explain a term before you use it
- One new idea per paragraph
- White space gives the reader room to think

## Capsule: TrustSignals

**Invariant**
People want signs that information is reliable before they accept it, even if they never check.

**Example**
A document with linked sources feels trustworthy. Readers rarely click the links, but they notice whether the links are there.
//BOUNDARY: If the signals are missing, readers doubt the whole document.

**Depth**
- Links to sources, even ones readers won't click
- Honest statements of what the document doesn't know
- Careful presentation: no typos, broken tables, or dead links
- Consistency with what the reader already knows, or an explanation where it differs

## Capsule: VisualProcessing

**Invariant**
People take in structure faster from a table or diagram than from the same content written as prose.

**Example**
A comparison written as prose takes 200 words and two minutes to absorb. The same comparison as a table takes ten seconds.
//BOUNDARY: Diagrams take effort to make and to read. Use one when the structure is genuinely hard to describe in a sentence.

**Depth**
- Diagrams for relationships and flows
- Tables for comparisons and attributes
- Bold and bullets for emphasis
- White space to separate ideas

## Capsule: EmojiAsAnchors

**Invariant**
Emoji can help readers scan and remember, but only when used sparingly.

**Example**
An evidence list marked with emoji (📄 Code, 📚 Docs, 🧠 Synthesis) is easy to scan and remember. The same document with an emoji on every line of fifty is just noise.
//BOUNDARY: One emoji per category, not one per sentence. Lists and hierarchies benefit most.

**Depth**
- Useful as category markers, status indicators, and hierarchy levels
- Not useful as decoration or emphasis, or on every bullet
- For agent readers, emoji cost tokens without adding meaning; use them sparingly in documents agents read
- Test: remove the emoji. If no meaning is lost, it wasn't doing anything

## Capsule: ReinforcementLearning

**Invariant**
People remember key ideas better when they meet them more than once, in different forms.

**Example**
An idea is introduced in the summary, explained in the body, shown in an example, and recalled at the end. Readers retain it.
//BOUNDARY: Show the same idea from a different angle each time. Repeating the same words is just redundancy.

**Depth**
- A summary at the top says what the reader will learn
- The body explains it, with examples
- A short recap at the end says what to remember
- Unlike agents, people benefit from this kind of repetition

## Capsule: ThreeSegments

**Invariant**
The first screen must tell the reader why to care and what the point is; the rest adds depth for those who continue.

**Example**
A hundred readers start. Fifty finish the first section, twenty-five reach the middle, and ten reach the end. A document can be long, but the first screen has to work on its own.
//BOUNDARY: Length is fine. Burying the point is not.

**Depth**

**Beginning (one screen)**
- Gets attention and conveys the core idea
- A reader who stops here still has the point
- Says why to care, what this is, and the most important thing to know
- Is the whole idea in short form, not a teaser

**Middle (depth)**
- For readers who want more
- Supporting detail, examples, nuance, and edge cases
- Structured for scanning, because readers jump to what they need
- Each section makes sense on its own

**End (credibility)**
- For readers who need to check before they trust
- Shows how the conclusions were reached
- Explains the judgments and the evidence behind them

## Practical guidance

| Element | For human readers |
|---------|-------------------|
| Paragraphs | Three to five sentences at most |
| Headings | Every two to four paragraphs |
| Lists | Five to seven items at most |
| Sentences | Mostly short, with some variety; one idea each |
| Examples | Concrete, familiar, and early |
| Diagrams | When more than three things relate to each other |

## Checklist

- [ ] The first paragraph says why the reader should care
- [ ] Scannable: descriptive headings, bold key terms, short paragraphs
- [ ] Every sentence makes sense on first reading
- [ ] No Claudeisms from the list above
- [ ] Information is grouped and prioritized
- [ ] Sources are linked and limitations stated
- [ ] Key ideas appear more than once, in different forms
