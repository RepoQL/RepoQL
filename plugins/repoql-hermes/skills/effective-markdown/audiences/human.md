---
description: Decide what to give away at the start, how to teach through an example and how to help people who jump straight to one section.
tags: [skill, effective-markdown, audiences, human, voice, readability, teaching]
---

# Writing for people

A colleague on call asks, “Can I restart Identity while people are working?” A new teammate asks the same question in a design session. How would you begin each conversation?

The first colleague needs to know who could lose access before they act. Give the answer and the conditions it depends on straight away. With the new teammate you might trace one person's request and ask when that person would first notice the restart. They need to be able to reason through the next outage, too.

## Capsule: MotivationFirst

**Invariant**
Start where the reader can see why the answer matters to them.

**Why**
The reader's purpose decides what they need first. Someone weighing a decision needs to see the choice. Someone following a procedure needs to see whether it's safe to start.

**Example**
For a finding, lead with what you found. For a lesson in judgment, you might lead with the same puzzle that made you investigate.
//BOUNDARY: Keep urgent actions and the warnings that govern them in plain sight. A teaching exercise can wait.

**Depth**

- For a mixed audience, give the operational answer up front. Follow it with a case the answer alone won't solve.
- When the reader needs to practise a choice, let them make a prediction while more than one outcome still feels plausible. Give them enough evidence to make an informed attempt.

## Capsule: ScanningBehavior

**Invariant**
Help someone who jumps straight to a section tell whether the advice applies.

**Why**
A reader following a link into the middle of a page misses any qualification you left in the introduction.

**Example**
“Which requests still work when Identity is down?” takes the on-call reader to the relevant section. “Existing sessions keep working” would offer false reassurance to someone whose token is about to expire.
//BOUNDARY: If a step is unsafe on its own, put the prerequisite next to it and link back to the starting point.

**Depth**

- Read only the headings. Can a reader tell where two similar cases part company?
- Put the deciding condition beside the action. Use emphasis where a missed word would change what a person does.
- On a long page, give people a way to return to the passage they'll use again.

## Capsule: CognitiveLoad

**Invariant**
Let a reader use one new distinction before asking them to keep track of another.

**Why**
An expert already knows which details belong together. A newcomer reading a glossary of related terms has to discover those relationships while learning the names.

**Example**
Mira can sign in once and still have different permissions in Harbour and Hill. That gives the reader a reason to distinguish her identity from her membership. Now a token for just one organisation makes sense.
//BOUNDARY: If the reader is looking up a term they already know, a glossary with links to worked cases can be exactly right.

**Depth**

- Follow the same person or object while the explanation builds. It gives the reader something familiar to return to.
- Introduce a term where it helps explain something the reader has just seen. Use the name they will see on screen or in code.
- When comparing alternatives, put the corresponding facts alongside each other so a reader can see what changed.

## Capsule: VisualProcessing

**Invariant**
Choose the form that makes the important relationship easiest to see.

**Why**
A sequence of events can hide who owns each decision. A diagram of ownership can hide the moment a decision becomes irreversible.

**Example**
To show which facts about Mira can vary by organisation, put the organisations side by side in a table. To show who must be available during sign-in, trace the calls. To show why the team changed its mind, put the reader at the moment the surprising evidence arrived.
//BOUNDARY: A diagram earns its place when it answers a question the prose leaves hard to picture.

**Depth**

- Name the question before drawing. Follow the [diagram guidance](../../mermaid-diagrams/SKILL.md) for a human audience.
- Try reading the picture without the paragraph. What would someone infer from each arrow?
- If a symbol or colour carries meaning, name it in text as well.

## Capsule: PlainVoice

**Invariant**
Let the reader see who did what and what happened as a result.

**Why**
A familiar term can hide two meanings. A polished sentence can hide the missing connection just as easily.

**Example**
“The update is eventually consistent.” Which person will see the old value? “Even after the administrator removes her permission, Mira can keep reading until her token expires. Reports checks the permissions in that token each time she opens a report.”
//BOUNDARY: Keep an exact term when it helps the reader recognise the concept elsewhere. Explain what it means here.

**Depth**

- Use the names a colleague would use at a whiteboard. Read the sentence aloud. Where would you stop to draw, give an example or say it another way?
- If the draft announces a key insight, try showing the observation that made you believe it. A reader can disagree with a particular inference and still use the observation.
- If you close with a memorable line, ask what someone who remembers only that line would do next.

## Capsule: Claudeisms

**Invariant**
Replace stock turns of phrase with the observation or explanation the reader needs.

**Why**
A polished sentence can sound conclusive even when it leaves the reader to supply the reason. A reader who recognises the formula may also wonder whether anyone checked the claim.

**Example**
“The real game changer is resilience.” What happened when a service went down? “When Identity went offline, Mira could still open Harbour reports. She couldn't switch organisations because that required a new token.”
//BOUNDARY: Changing the rhythm of a sentence won't fix an unsupported claim. Check the evidence first.

**Depth**

- Look for grand contrasts between two things the reader could easily believe at once. What relationship were you trying to explain?
- If every paragraph opens by announcing what matters, try beginning at the first specific observation.
- If a paragraph ends with a slogan, ask whether it hides a consequence, exception or decision. Write that down.

## Capsule: TrustSignals

**Invariant**
Put readers in a position to check the claim that matters to their decision.

**Why**
When a claim conflicts with a reader's experience, the difference can reveal a condition that matters to both of you.

**Example**
A colleague says she lost access immediately. Was she still using the original token? A trace of which token Reports checked would distinguish a new sign-in from a change to how Reports validates existing tokens.
//BOUNDARY: If you don't have that evidence, leave the alternatives open.

**Depth**

- Put the relevant observation next to the claim and link to the source for people who need the detail.
- When a familiar rule fails, show why applying it once made sense. The reader who still believes it has a reason to reconsider.

## When is another example worth it?

Suppose a reader has just understood why removing access can leave someone able to read a report. Ask why *giving* someone access might leave them unable to read it. They can now use the same explanation in the other direction.

Try a case where that explanation would fail, too. A service that asks for permission on every request can behave differently. Which evidence would tell the reader what kind of service they're looking at?

If a reader gets stuck, ask them to talk through what they expected to happen. You may need a different example, a missing fact or enough of the original story for them to see why the fact matters.
