---
description: Guide for writing design documents — the target-state architecture and contracts that let a skilled professional say "yep, that will work" before any code.
tags: [skill, effective-markdown, design, two-scales, target-state]
---

# Writing Design Documents

A design commits to an architecture. It describes the system as it will be once the design is built, not the steps to get there; the steps belong in plans. It brings the north star, the flows, and the research together into a structure that makes the flows work. It settles the concerns that cut across several flows, and it contains whatever complexity is left.

Aim for the simplest system that meets the goal, avoids the known problems, and stays easy to maintain and change. The test is whether a skilled reviewer, reading only the document, can say "yep, that will work" before any code exists.

## Capsule: TwoScales

**Invariant**
A capability design decides the overall architecture, and an increment design makes one piece of it buildable. Don't try to do both in one document.

**Example**
A design for remote access settles the topology, the trust model, and the one decision everything else depends on. Each piece of it, such as the ownership record, the listener, or the token issuer, then gets its own increment design that a reviewer can read in one sitting. The list of increments and their order lives on the plan series board, not in either design.
//BOUNDARY: If an increment design takes more than one sitting to review, it is really a capability design that hasn't been split up yet.

**Depth**
- Choose the scale before writing any section
- The list of increments, their order, and their state belong on the plan series board. A roadmap inside a design goes out of date as soon as the first increment lands
- A capability design links to the increment designs that exist, and each increment design links back to it in its Context section
- There is no word limit, but there is a length limit: one review sitting per document

## Capsule: RightLevel

**Invariant**
Write at the level a skilled reviewer can judge. External contracts need exact detail. Internal structure stays at the level of architecture.

**Example**
| Too abstract | Right level | Too detailed |
|--------------|-------------|--------------|
| "Store data" | "PostgreSQL for transactions, Redis for the session cache" | "Npgsql with pooling and a 30-second timeout" |
| "Handle errors" | "A circuit breaker on external calls, and retries with backoff" | "Polly, 3 retries, 100 ms base delay" |
| "Fast lookup" | "An HNSW index over the stored vectors, with exact re-scoring" | "M=16, efConstruction=200" |
//BOUNDARY: Spell out a wire payload byte for byte. Describe the code behind it in a sentence.

**Depth**
- If the reviewer can't judge it, it's too abstract. If they find themselves reviewing implementation choices, plan-level detail has crept in
- Some internal facts decide whether the design is viable at all. "The token is stored only as a hash, is single-use, and expires" is architecture, not implementation
- Flow documents follow the same rule one level up: flows state facts that prove a process can work, and designs make the choices

## Capsule: TargetState

**Invariant**
Describe the system as it will be once the design is built. Don't describe the change needed to get there.

**Example**
✗ "The authorize request gains the instance's self-description."
✓ "The authorize request carries the instance's self-description."
✗ "The legacy gate retires." The finished system simply has no legacy gate. If keeping it was considered, record that under Alternatives Considered.
//BOUNDARY: If a sentence would need rewording on the day the code lands, it describes the change, not the system.

**Depth**
- Context describes the world as it is now. The Design section describes the world as it will be. The difference between the two is exactly what the plans cover
- Words that give the change away: becomes, gains, adds, retires, replaces, migrates, "the change is"
- A mechanism the finished system doesn't have appears nowhere in the Design section. A reviewer who wonders about it will find it under Alternatives Considered, with the reason it was rejected
- The benefit comes later: the proposal and the documentation are the same sentences, so when the code lands the document only needs its `verified` commit updated

## Capsule: DecisionAsHeading

**Invariant**
Each heading in the Design section states a decision as a claim the reader could disagree with. The paragraphs under it make the argument.

**Example**
✓ "The failure record explains failures; it never decides success"
✓ "Only the serve host writes; everything else reads"
✗ "Caching". This is a topic, and a reviewer can't agree or disagree with a topic.
//BOUNDARY: If the heading would work just as well over the opposite decision, it doesn't state a decision.

**Depth**
- Point out the decision the rest depends on, so the reviewer knows where to focus their skepticism
- Sometimes the simplifying decision belongs in Context instead. One sentence there, such as "the container boundary is the trust boundary", can remove whole subsystems
- An agent reading the document's structure view gets the list of decisions; the paragraphs hold the arguments

## Capsule: ContainComplexity

**Invariant**
When you find complexity, remove it, hide it behind a simple interface, or accept it and write it down. Never let it spread.

**Example**
Four listeners that each enforce their own exposure rules means four separate checks for someone to remember. One middleware that enforces a rule per listener is a single check in a single place, and every endpoint must declare its class or it fails.
//BOUNDARY: The worst outcome is a component that looks simple but pushes complexity onto everything that calls it.

**Depth**
- Remove it: simplify the requirement, drop the feature, or change the approach
- Contain it: the complexity still exists, but the interface around it stays simple
- Accept it: some complexity is inherent. Write it down rather than hiding it
- Extracting shared code too early spreads complexity too. Two similar implementations can be cheaper than coupling them. Extract when the third one appears

## Capsule: DesignedToProveItself

**Invariant**
A design decides how the built system will show that it works. Testability is part of the architecture, not a list of tests added afterwards.

**Example**
A decision table for startup whose rows are also the test cases. Dependencies that can be swapped for fakes. A regression test that checks every endpoint against every listener class, so an unclassified endpoint fails the build instead of slipping through review.
//BOUNDARY: If the design depends on something nobody has tried, start with a working proof of that part.

**Depth**
- The Testing section says what the fakes exercise, what the live check observes, and what the regression tests enforce
- A capability design has no Testing section. Each increment design, and the plan that builds it, carries its own tests
- If you can't say how the system will prove that it works, the design isn't finished. Treat that as a finding

## Capsule: TheDesignStaysTrue

**Invariant**
A design stays the reference for as long as its architecture stands. When code or another document makes one of its sentences false, fix the sentence in the same change. Rewrite it; don't add a note.

**Example**
An increment makes startup wait for admission. That makes the parent design's sentence "everything local runs unchanged" false, so the commit that lands the increment also rewrites that sentence in the parent design.
//BOUNDARY: A design that no longer matches the running system still reads as true, and that makes it worse than no design.

**Depth**
- `verified` records that the claims were checked against their sources. A proposed design carries it when its Context and Constraints make claims about the existing system that can be checked. (Flow proposals are different; don't borrow their rule.)
- Because the design is written about the finished system, landing the code changes none of its wording. Checking it again and updating the commit is all that's needed
- Change history belongs in git. The document itself only ever describes the current design

## Who reads it

| Reader | What they read | What they decide |
|--------|----------------|------------------|
| Reviewer | North Star, Context, the Design section, Failure Modes | "Yep, that will work", or exactly where it breaks |
| Implementing agent | Contracts, Testing, Placement | Plans come from it, and questions that come up during the build are answered by it |
| Someone reconsidering it later | Trade-offs, Alternatives Considered | Whether things have changed enough to choose differently |

Alternatives Considered exists for that last reader. Record each rejected option with its real reason. The next person then won't argue the same point again, or will know exactly when they should.

## Structure

The template has three parts. North Star through Failure Modes says what the system is; the reviewer gives their verdict from this part alone. Trade-offs through Risks and Mitigations explains why it is right, and answers "why not X?". Extension Points through Related says how it proves itself and where it goes. Sections in [brackets] are optional. Include one only when the table below says it is needed, never just to fill in the template.

```markdown
---
description: Design for [what this commits to, in one sentence]
tags: [design, ...]
verified: { "commit": "[the commit Context and Constraints were checked against]" }
---

# [Capability or Increment] — Design

## North Star

[What great looks like for this system, in a sentence or two. It must be
possible to check, because every decision below is judged against it.]

## Context

[The problem, the flows this design supports, and for an increment the
defects you observed, with links to the code. This is the one section that
describes the world as it is now: what you saw, never what you hope. If one
simplifying decision frames everything else, it can go here.]

## Constraints

[The facts that limit the design, each with what it forces or rules out.]

| Constraint | Consequence |
|------------|-------------|
| [A fact that limits the design] | [What it forces or rules out] |

## [Components]

[The structure in one carefully made diagram. Read the mermaid skill first,
and use color to show the important distinctions. Add a decision table
beside it when cases vary.]

## [Contracts]

[The exact boundaries: wire payloads byte for byte, decision tables, file
formats. State each one once, here; the Design section refers to them by name.]

## Design

[Describe the finished system throughout.]

### [A decision, stated as a claim: "X does Y, never Z"]
[The argument: why it is right, what it contains, and what it rules out.]

### [Another decision. Say which one the rest depends on]
...

### [Cross-cutting concerns: how the concerns shared by several flows are handled]

## [Failure Modes]

| Failure | Behavior |
|---------|----------|
| [A fault while running] | [How the mechanism responds. Failures in the user's journey belong in the flow] |

## Trade-offs

| Chose | Over | Because |
|-------|------|---------|
| [What was picked] | [The closest rejected option] | [The reason, in one clause] |

## Alternatives Considered

[Approaches not taken, each with the real reason it was rejected. A design
that was set aside, or a mechanism the finished system doesn't have, is
recorded here rather than deleted.]

## [Risks and Mitigations]

| Risk | Mitigation |
|------|------------|
| [Something unproven, or a bet that could fail] | [The proof or the fallback] |

## [Extension Points]

[Where the design deliberately leaves room to grow, each one answering a
flexibility question someone actually asked.]

## [Testing]

[What the fakes exercise, what the live check observes, and what the
regression tests enforce.]

## [Placement]

[Which layer and project each piece goes in, and for a capability design,
where its increment designs live.]

## [Out of Scope]

[Nearby work this design deliberately doesn't do.]

## Related

- [North star, flows, related designs, research, and the code this extends]
```

| Element | Include when… |
|---------|---------------|
| Components | There is real structure, merging, or branching worth a diagram. Read `../../mermaid-diagrams/SKILL.md` first |
| Contracts | Other code will depend on exact boundaries: payloads, decision tables, formats |
| Cross-cutting concerns | Several flows or components meet. This is where the concerns the flow map lists get settled |
| Failure Modes | The mechanism can fail at runtime in ways of its own |
| Risks and Mitigations | Something is still unproven. This is project risk, separate from runtime behavior |
| Extension Points | Someone asked a real question about flexibility. An empty list is padding |
| Testing | Always, for an increment design. A capability design leaves testing to its increments |
| Placement | Where the pieces go isn't obvious, and always when a capability design places increment designs |
| verified | Context or Constraints make claims about the existing system. Nearly every real design does |
| Out of Scope | Nearby work needs ruling out so the review stays focused |

## Questions to ask

Before writing:
- Is this a capability design or an increment design?
- Which flows does it support, and what does the flow map hand over to it?
- What are you assuming that a quick experiment could settle? A design built on assumptions will be argued over again
- Where is the complexity, and are you removing it, containing it, or accepting it?
- Which decisions can only a person make? Put them in the owning project's `docs/open-questions.md` rather than guessing in the design

After drafting:
- Could it be simpler?
- Can a reviewer read it in one sitting? If not, is it really two designs?
- Does the structure view read as a list of decisions?
- How will the built system show that it works? If you can't say, what is missing?
- Would each trade-off still make sense to someone reading it in two years?

## What to avoid

| Pattern | Problem |
|---------|---------|
| Describing the change: "becomes", "gains", "retires", "the change is" | Plans describe the change. A design sentence should need no rewording when the code lands |
| A list of increments in order, with "goes first" or "proves X" | That sequence belongs on the plan series board. Inside a design it goes out of date as soon as the first plan lands |
| Topic headings, such as "Caching" or "Security" | A reviewer can't disagree with a topic. State the decision |
| A decision without its reason | Whoever reads it later won't know why, and will reopen it |
| Implementation detail | That belongs in the plan. The reviewer ends up reviewing code that doesn't exist yet |
| Only the success path | Reviewers decide whether a design works by looking at how it fails |
| Repeating the flow's failures under Failure Modes | The flow covers failures in the user's journey. The design covers failures in the mechanism |
| Hopes in Context | Context records what you observed: the defects you saw and the code you read |
| Optional sections filled in for form's sake | An empty Extension Points list is padding. Leave the section out |
| Abstraction you don't need yet | Flexibility you don't need is complexity you chose |
| Clever solutions | Clever is harder to review than simple, and harder to trust |
| Notes about how the document changed | Git holds the history. The document describes the current design |

## Checklist

- [ ] A skilled reviewer could say "yep, that will work" from the document alone
- [ ] The scale is chosen, and the list of increments lives on the plan board, not here
- [ ] The whole document describes the finished system; no sentence needs rewording when the code lands
- [ ] Design headings are decisions, so the structure view reads as the list of decisions
- [ ] Each piece of complexity is named as removed, contained, or accepted
- [ ] External contracts are exact, internal structure stays architectural, and nothing is at plan level
- [ ] Trade-offs have Chose, Over, and Because; each alternative has its real reason for rejection
- [ ] The design says how the built system will show that it works
- [ ] Claims about the existing system are verified; sentences that became false were rewritten, not annotated

## Exemplar

`exemplar.md` is an increment design: ANN acceleration for the semantic search tool described in the research exemplar.
