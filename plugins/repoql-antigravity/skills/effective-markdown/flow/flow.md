---
description: Guide for writing flow documents — a process made clear enough for a room of stakeholders to simulate, critique, and agree on.
tags: [skill, effective-markdown, flow, two-lives, flow-map]
---

# Writing Flow Documents

A flow proposes how a process should work, from the event that starts it to every way it can end. It is what you bring to the whiteboard: backed by research, and concrete enough to discuss with colleagues and domain experts. Together with the north star, flows are where people agree on what should happen before anyone designs how.

A flow is only useful if the people discussing it can read it, keep the whole sequence in their heads, and say what happens next. If it is too vague, there is nothing to discuss. If it is too detailed, it has already made decisions that should have been made together. If it is too long, nobody finishes it, and an unread flow gets no agreement.

## Capsule: SizedForTheRoom

**Invariant**
Size a flow so the people discussing it can hold the whole sequence in one sitting and retell it afterwards.

**Example**
S3 import is four flows (first import, reconciliation, credentials, and removal). Each is one sequence you can narrate, and a README maps the four.
//BOUNDARY: If a process is too simple to be worth writing up, it isn't its own flow. If its stages are crammed together or its branches are hard to narrate, it is more than one flow.

**Depth**
- The limit is length as well as scope. A complete flow that nobody finishes has failed at its only job
- Splitting a flow gives you a family of flows, and a README (the flow map) that shows how they relate
- A lifecycle with repeating phases stays one flow only while it still narrates cleanly

## Capsule: TwoLives

**Invariant**
A flow is a proposal until its implementation lands. After that, it documents how the process works. The `verified` frontmatter key shows which of the two it is.

**Example**
As a proposal, it has no `verified` key, and its claims are worded as proposals: "this flow proposes treating `active_clients` as the source of truth".
As documentation, it has `verified: { "commit": ... }`, and its sentences describe what the system does.
//BOUNDARY: Moving from proposal to documentation means rewriting the claims as facts. Adding the `verified` key to proposal wording is not enough.

**Depth**
- A reader has to be able to tell whether "EventBridge retries three times" is a proposal or a fact, because the two carry different risks
- Show which one it is through how the claims are worded. Don't add commentary about the document
- Make the switch in the commit that lands the code and deletes the plan
- The worst state is a flow without `verified` that describes a live system. It reads like fact, and nothing backs it up

## Capsule: RightLevel

**Invariant**
Include detail that shows the process can actually work. Leave choices, and the arguments for them, to the design.

**Example**
Right: "Stripe PaymentIntent API, with a webhook for payment_intent.succeeded". An internal fact can also belong, such as "the token is stored only as a hash, is single-use, and expires".
Wrong: "Notify the payment system" (too vague), "HttpClient with a Polly retry" (a design choice), or a paragraph explaining why the retry policy is shaped the way it is (a design argument).
//BOUNDARY: For each detail, ask whether it shows the process can work, or whether it is a preference or a defense of one.

**Depth**
- Concrete external boundaries show the process can be built, rather than hand-waving it
- Internal facts can show it works too. State the fact, and leave the structure to the design
- Keeping internals abstract leaves room for the decisions that should be made together

## Capsule: TheStageQuad

**Invariant**
Every stage answers four questions: who acts, what they do, what it produces, and what can go wrong. The last question is the one that exposes what the success path hides.

**Example**
Answered: "**Failure**: none, because the environment is always available."
Dodged: filling the field with timing variation, or leaving it out so nobody can tell whether failure was considered or forgotten.
//BOUNDARY: "None" is a claim and needs its reason. A missing Failure line looks exactly like a question nobody asked.

**Depth**
- Asking "what fails here?" at every stage is how hidden problems surface: gaps where nothing happens, work that half-finishes, input nobody recognizes
- Keep the answer short: what fails, then what happens next. Several real failures get several short answers. A Failure field that argues why the response is right has drifted into design
- The actor is always named. "The system" is not an actor, and without a named actor nobody can check the stage

## Capsule: FailuresHaveTwoHomes

**Invariant**
A stage's Failure line covers what goes wrong at that stage and where the flow goes next. The Error Handling table covers policy that applies across stages. Never put the same fact in both.

**Example**
Stage: "Database unavailable. The write is redelivered (see Error Handling)."
Table: "Database unavailable | EventBridge redelivers it: 3 attempts over 1 hour, then to the dead-letter queue."
//BOUNDARY: If deleting a table row would lose nothing the stages don't already say, the row is a repeat. Give it the policy or delete it.

**Depth**
- The stage answers "then what?" for that one place. The table answers "what do we do about this everywhere?"
- Retry budgets, dead-letter queues, alerting, and idempotency apply across stages, so no single stage owns them

## Capsule: FlowMap

**Invariant**
When several flows belong together, their README is a map: one row per flow, from the event that starts it to how it ends, followed by the concerns that span several flows.

**Example**
"[build-gate](build-gate.md) | A script turns a query result into a build verdict → the build passes or fails on the rule, with no model involved"
//BOUNDARY: If you can't say how a flow ends in its row, the flow doesn't yet have a clear end condition.

**Depth**
- The map's second job is listing concerns no single flow shows, each with the flows it affects. This is the part the design uses
- Shared vocabulary and the list of actors are written once, at the family level
- Declarations in the north star that describe a journey get flows. Declarations that describe a capability don't need one
- The family shows whether it is a proposal or documentation in the same way a single flow does

## Who reads it

| Reader | Needs to see | Will object to |
|--------|--------------|----------------|
| Domain expert | The business process, in their own terms | "That's not how refunds work" |
| Engineer | Whether it can be built, and where it connects to other systems | "That API doesn't support webhooks" |
| Architect | System boundaries and failure cases | "That couples X to Y" |
| Agent | Clearly structured stages and relationships | Gaps in the logic and unnamed actors |

Start with the business process so domain experts can follow it. Add technical detail where it shows the process can be built. Make the failure paths visible. Diagrams help people and tables help agents, so use both. Read `../../mermaid-diagrams/SKILL.md` before drawing.

## Structure

The story comes first: Why, Trigger, Diagram, Stages, and Termination. Readers comparing several flows spend their attention on what happens. External Boundary, Error Handling, how you will know it works, and related documents come after, for whoever wants the detail.

The diagram gives readers the overall picture, so put it early when the shape isn't obvious from the stages. It can be simpler than the stages, which fill in what it leaves out. It can leave things out, but it must never contradict them. The Termination section lists every way the flow can end and what each ending means, and confirms that each one leaves a trace. It is not a repeat of the last stage's output.

Treat the template as a guide, not a form. Include the sections this flow needs and leave out the rest. The one exception is the four questions: every stage answers all four.

```markdown
---
description: Flow for [what this achieves, in business terms]
tags: [flow, ...]
verified: { "commit": "[the commit the landed implementation was checked against]" }
---

# [Process Name] Flow

[One sentence: what this achieves, in business terms]

## Why

[Why this process exists, and what it costs to ignore it. A paragraph at
most. Leave it out when everyone in the room already knows.]

## Trigger

[What starts the flow]

## Flow Diagram

[The overall picture, shown early. It can be simpler than the stages, which
fill in what it leaves out. It can leave things out; it must not contradict them.]

## Stages

### 1. [Stage Name]
**Actor**:
[A name, never "the system"]
**Action**:
[What happens]
**Output**:
[What is produced or changed]
**Failure**:
[What can go wrong here and where the flow goes next, briefly. "None, because X" when the stage really can't fail]

### 2. [Stage Name]
...

## Termination

[Every way the flow can end, and what each ending means. Confirm that every
ending leaves a trace. An ending can be deliberately invisible to a
participant, but never to the operator. This is the full set of acceptable
endings, not the last stage's output repeated.]

## External Boundary

[The contracts this flow depends on, concrete enough to show it can be
built. Payloads go here once, after the story, and stages refer to them by name.]

| Contract element | Role |
|------------------|------|
| [API, event, or field] | [What the flow needs from it] |

## Error Handling

[Only policy that applies across stages: retry budgets, dead-letter queues,
alerting, idempotency. A row that repeats a stage's Failure line doesn't belong.]

| Error | Behaviour |
|-------|-----------|
| [Error condition] | [What happens everywhere it occurs] |

## How We'll Know It's Working

- **On a machine**: [how to run it locally and watch it happen]
- **In tests**: [how to trigger it, and what to assert]
- **In production**: [what telemetry shows it working, and what alerts when it breaks]

## Relationship to Other Documents

- [Link]: [why it matters: commissioned this flow, is implemented by it, replaces it, or uses it]
```

| Element | Include when… |
|---------|---------------|
| Why | The cost of ignoring the process isn't already obvious to everyone |
| Flow Diagram | There is real branching or parallel work. A simple handoff, even between several parties, reads fine as stages |
| External Boundary | The flow depends on any contract you don't own |
| Error Handling | There is policy that applies across stages, beyond what the Failure lines say |
| How We'll Know It's Working | Always. If you can't fill it in, that tells you something about the design |
| Relationship to Other Documents | Documents that commissioned, inform, or use this flow exist. Never invent them |
| verified | Only once the implementation has landed and the claims have been checked against it |

## Questions to ask

Before writing:
- What starts this? How does it end, and in which ways?
- Could one room hold the whole sequence, or is this more than one flow?
- Who acts at each stage?
- What can go wrong?
- What research supports this?

After drafting:
- Could someone who wasn't in the room walk through it from start to finish and retell it?
- Could domain experts check the business logic, and engineers check that it can be built?
- How will you know it's working: on a machine, in tests, and in production? If you can't answer, a design problem has surfaced early
- Is this a proposal or documentation, and do the claims match?

## What to avoid

| Pattern | Problem |
|---------|---------|
| Only the success path | Failures are where understanding matters most |
| Design creeping in | Implementation choices, or paragraphs defending them. The flow agrees on what happens, not how |
| Vague transitions | "Then it gets processed" hides the complexity |
| Only technical language | Domain experts can't check the business logic |
| Invented timing precision | "~50ms" in a proposal is a guess dressed as a measurement. A real timing fact is a requirement or a measurement, stated where it applies |
| Dodging the Failure question | Filling it with non-failures or leaving it out. "None, because X" is the only honest way to say nothing fails |
| `verified` added to proposal wording | Moving to documentation means rewriting the claims, not just adding the key |

## How flows relate to other documents

A flow sits between research and design. Research shows what is possible. The flow proposes how the process should work. The design decides how to build it and makes the arguments for its choices. A design written without flows tends to miss concerns that span several of them. A flow written without research may propose something that can't be built.

## Checklist

- [ ] Readers can finish it: the story reads in minutes and can be retold from memory
- [ ] The trigger is explicit, and every actor is named, never "the system"
- [ ] Every stage answers the Failure question briefly, and policy that spans stages is in Error Handling, with no fact in both
- [ ] Termination lists every ending, each leaving a trace the operator can see
- [ ] Boundaries are concrete enough to show it can be built, and choices and their arguments are left to the design
- [ ] It is clear whether this is a proposal (no `verified`) or documentation (with it), and the claims match
- [ ] Domain experts can check the business logic, and engineers can check that it can be built

## Exemplar

`exemplar.md` covers email bounce handling, from the ISP rejecting a message through to suppression.
