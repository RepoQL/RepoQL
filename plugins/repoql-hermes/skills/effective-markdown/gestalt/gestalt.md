---
description: Teach how a system fits together, what limits it and where a change belongs. Test the explanation on a case the reader hasn't seen.
tags: [skill, effective-markdown, gestalt, mental model, architecture, ownership]
---

# Writing a gestalt

You've just joined a team. It has a fine service catalog. You can find every owner and see which services call each other. Someone asks whether the team can offer immediate revocation of access without making reports unavailable during a sign-in outage. Where would you start?

A gestalt gives a newcomer the understanding an experienced teammate draws on when an unfamiliar question comes up. It also gives someone returning to the work a way to recover that understanding.

## What makes this system work the way it does?

Read the [Identity example](exemplar.md). Imagine another system with exactly the same screens. In that one, Reports asks Identity to check permission every time someone opens a report. While everything is running and permissions stay the same, Mira sees the same report in both systems.

When would she notice which system she's using?

### Capsule: EssentialEssence

**Invariant**
Explain the relationships that account for several things a reader might otherwise have to remember separately.

**Why**
Two systems with the same parts can make very different promises. A reader who knows who makes a decision and what they know at the time can work out which promises are possible.

**Example**
Reports checks a copy of Mira's permissions that Identity signed earlier. That explains both why she can keep reading during an outage and why a change to her permissions can take time to reach her.
//BOUNDARY: A signed token alone tells you neither answer. Another service could check for revocation on every use.

**Depth**

- Ask someone who knows the system what they would check first, and why. An experienced person's first question can reveal a distinction they take for granted.
- Try changing the design in your head. Which constraint would you have to relax to get a different result?
- Look for a fact that explains both an advantage and the price paid for it. Check both against the real system before writing.

## Which part of the picture is hard to see?

Follow one request when the important thing is **when** something happens. Trace what crosses each boundary. Who can act independently from then on? Where would a failure become visible? In the example, keep following Mira after sign-in. Stopping as soon as she receives a token would hide the decision that Reports makes later.

Sometimes the difficulty is **what counts as the same thing**. Mira belongs to two organisations. Which facts about her can differ between them? Try holding the person fixed and changing the organisation. A table of what belongs to each can explain more than a sequence of calls.

If a past decision shaped the system, show what made the alternative attractive, what it would have cost and what still depends on that choice. Link to the evidence that settled it. A present-day consequence alone can't tell you why someone chose the design.

## How does the whole emerge from the parts?

Imagine starting with a folder of fifty accurate service descriptions. Where would someone learn that losing one service stops new sign-ins while reports keep opening? If the answer lives between pages, write the page that connects them.

Choose a case that crosses those boundaries. At each crossing, let the reader see how the next part contributes to the result. Link out where a reader would ask for the proof, the full set of dependencies or the design decision. A [reference](../reference/reference.md) can answer which other services use Identity. Check how they use it before extending the same prediction to them.

A single case can also give the wrong impression. If one part of the system operates on a different principle, give that part a case of its own and show where the two meet.

## Capsule: GestaltTest

**Invariant**
A reader can use the explanation to reason about a change you left out.

**Why**
A reader can repeat the description of every part without understanding how they work together.

**Example**
After reading the Identity example, consider a proposal to change only the permissions database so that removing access takes effect at once. How would Reports learn of the change on Mira's next request?
//BOUNDARY: Where the page leaves a fact open, a good answer identifies what to find out and how the answer depends on it.

**Depth**

- Ask where a new responsibility would belong, what else would be affected and what could stay as it is.
- Try a question from a different part of the system. Can the reader recognise where the comparison stops working?
- If a reader gives a plausible wrong answer, ask what they pictured happening. Repair the connection they missed, then try a different question.
