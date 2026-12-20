---
description: Guide for writing plan documents — the ticket-sized buildable increment, proven by live gates and deleted in the commit that lands it.
tags: [skill, effective-markdown, plan, ticket-sized, shall-statements, done-criteria]
---

# Writing Plan Documents

A plan hands an agent one piece of work to build. It is the repository's version of a work ticket. The design describes the system as it will be once the work is done; the plan says what has to change to get there, and how the change will be proven. A person should be able to review it in a few minutes, and an agent should be able to build from it without stopping to ask questions. It is deleted in the commit that lands its work. Plans are the only documents in the chain that describe a change rather than a state, and that is why they are the only temporary ones.

## Capsule: TicketSized

**Invariant**
A plan covers one piece of work that lands in one commit, and it is deleted in that commit.

**Example**
A format family that lands in five pieces gets five plans and a series README. Each plan lands and is deleted on its own. Five phases in one plan file would be an epic pretending to be a ticket.
//BOUNDARY: If the work can't land in one commit, it is a series of plans that hasn't been split up yet.

**Depth**
- The breakdown of a capability into pieces lives with the plans, on the series board when there are several. It never goes into the design as a roadmap. Each plan makes exactly one piece buildable, and a small enough increment design needs only one plan
- This mirrors the design rule of one review sitting per document: here it is one landing commit per plan
- Work you discover during the build that isn't part of this piece becomes a new plan. The current plan doesn't grow

## Capsule: ShallStatements

**Invariant**
A plan describes what has to change, as "shall" statements the work must satisfy. The design describes the finished system in the present tense.

**Example**
The design says: "The parser emits three node kinds." The plan says: "The parser shall emit exactly three child node kinds." The fact is the same. The design describes the system as it stands; the plan commits the work to making it so.
//BOUNDARY: If a sentence in the plan will still be true after the work lands, it is a description of the system and belongs in the design.

**Depth**
- The EARS forms in the Structure section give each shall-statement its trigger
- Each document has its own tense: the design uses the present, the plan uses "shall", and the record of what landed uses the past, with numbers
- This is why the plan must be deleted: a document that describes a change still sitting in the tree says the work is still open

## Capsule: GatesWithNumbers

**Invariant**
The done criteria end with a running system and measured numbers. Passing tests are the minimum, not the finish line.

**Example**
"120 of 120 documents reachable, up from a measured baseline of 0" is a done criterion. "The parser has unit tests" is not. A stop-go gate, such as a ceiling on the AOT binary's size or an error rate measured on a real corpus, runs first. If it fails, nothing after it is attempted.
//BOUNDARY: If no number or visible state on the running system can prove it, you don't yet know what done means.

**Depth**
- Group the shall-statements, so the reviewer can see the overall shape while the agent works from the precise details
- Order the gates by risk. A gate that could kill the whole piece of work runs before the work it would waste
- A gate that measures a change names its baseline, and a gate that measures a rate names its denominator. Measure both before the work starts, and record them in the design, where later plans can measure against them
- A coverage gate over real-world input is a sum that must add up: files handled plus files that failed with a recorded reason equals the total. It never demands a perfect score
- The plan states target numbers, and the landing records the measured ones. Where they disagree, the measurement wins

## Capsule: DispatchBrief

**Invariant**
The implementing agent has only the plan to go on. Everything it needs is written down, and everything it must not touch is fenced off.

**Example**
Fences: "stay inside the search project and its tests"; "never run git". Equipment: `search/ExactScan.cs:31`, the scoring loop to copy, read at a named commit.
//BOUNDARY: If the implementer has to stop and ask a question, the plan has a hole in it.

**Depth**
- References point at code to copy: a file and line, and what to take from it. "See the docs" helps nobody
- When the right path depends on something only the implementer can check, write the decision into the plan: "check what admission returns; if the name is there, pass it through; if not, add it without changing existing fields"
- A question only a person can settle is not the implementer's to guess. Add it to the owning project's `docs/open-questions.md`, following `../open-questions/*.md`, and link it from the plan's Prerequisites
- Decide what happens on failure before the plan is handed over, through the design's failure modes, the done criteria, or an explicit error policy

## Capsule: SeriesReadme

**Invariant**
When three or more plans serve one capability, add a README that shows every plan, its state, and what it depends on.

**Example**
A status table (landed and deleted, ready, gated, or waiting on a person) next to a small flowchart. Each node is a plan, colored by its state, and each arrow is a dependency. One look tells you what has landed, what is next, and what is blocked.
//BOUNDARY: The README states the rules that apply to the whole set once, for reviewers. A rule the implementer must obey still goes in that plan's Constraints, because the implementer only receives the plan.

**Depth**
- The board is where the capability's breakdown lives: which pieces exist, in what order, and in what state. The design commits to the architecture. A list of plans inside the design would go out of date as soon as the first one landed
- You can write the whole set of plans up front. Writing every plan is the cheapest rehearsal of the work, and it exposes the gaps before anything is built. Check a gated plan against what has actually landed before handing it over
- Read the mermaid skill before drawing, and use its colors so the states are easy to tell apart
- Each landed plan leaves one line on the board, so the record of what the set delivered survives after its plans are deleted
- Delete the README with the last plan it tracks

## Capsule: DiesInTheLandingCommit

**Invariant**
Delete a plan in the same commit that lands its work, after moving its measured numbers somewhere permanent.

**Example**
One commit contains the code, the tests, the measured numbers added to the design, the README board updated to "landed", and the deletion of the plan.
//BOUNDARY: A cleanup commit "later" never happens, and a plan left in the tree says work is open when it isn't.

**Depth**
- While the work is in progress, the plan is the one document that changes: new constraints, sharper criteria, and gate results get recorded in it
- When the work lands, whatever should last moves out: numbers and rulings go to the design, a hard-won rule becomes a concept, and progress goes to the README
- Later plans cite the design and the observable state of the system, never an earlier plan's file, because that file will be deleted. Linking forward to plans that still exist is fine. This rule is about links going stale, not about the order plans are written in
- Record misses honestly. "The ≥ 90% gate measured 0%, and here is why" is worth more than a success written in afterwards

## Who reads it

| Reader | What they read | What they decide |
|--------|----------------|------------------|
| Reviewer | Implements line, Scope, North Star, the gates | Whether this is the right piece of work with the right limits, in about five minutes |
| Implementing agent | Done Criteria, Constraints, References | How to build it without stopping to ask |
| The next session | The README board, and which plans still exist | What is open. A plan that still exists is open work |

## Structure

A plan does three things. It **orients** the reader: which piece of work this is, and what is in and out of scope. It **commits** the work: what must become true, and how that will be proven. It **equips** the implementer: everything they need so they never have to stop. Sections in [brackets] are optional, and the table below says when to include them.

```markdown
---
description: Plan for [the piece of work, in one sentence]
tags: [plan, ...]
verified: { "commit": "[the commit the cited code was read at]" }
---

# Plan: [Name]

Implements: [design](link), [the named increment, or the sections it builds].
Deleted in the commit that lands it; the measured numbers move into the design first.

## Scope

**Covers:** [what this piece builds: surfaces, files, registrations]

**Does not cover:** [only what a reader might reasonably assume is included.
For each exclusion, say where it is handled: another plan, a named later
piece of work, or nowhere yet]

## [Evidence]

[For a fix: the defect as observed, with file and line and the failing behavior.]

## [Enables]

[What this unblocks: later plans, or capabilities users gain.]

## Prerequisites

[What the implementer can check exists: artifacts, landed work, measured
baselines, with their locations. Include any gate that must pass before the
work starts, and link any open question the plan is waiting on. Don't list
formalities: handing over a plan already says the design was agreed.]

## North Star

[The design's north star narrowed to this piece of work. One concrete
scenario with numbers is better than abstractions.]

## [Approach]

[Numbered steps, only when the path isn't obvious from the design. Write in
the decisions the implementer will have to make: "check X; if it is there,
pass it through; if not, add it."]

## Done Criteria

### [Group]
- The [system] shall [observable behavior]
  - [sub-criteria]
- When [trigger], the [system] shall [response]

### Live gates
- [The running system showing its numbers. Stop-go gates first, in the order they run]

## Constraints

- **[Rule]**: [the design decision or standing rule that requires it]
- [Operational limits: what stays untouched, and what must never be run]

## References

- `path/File.cs:line`: [the code to copy, and what to take from it]
- [Design](link): [the sections the criteria depend on]

## [Error Policy]

[Only when failure behavior isn't already settled by the design and the criteria.]
```

The EARS forms for shall-statements. If you can't write the criterion in one of these forms, you don't yet know what done means.

| Pattern | Template |
|---------|----------|
| Always | The [system] shall [response] |
| Event | When [trigger], the [system] shall [response] |
| State | While [state], the [system] shall [response] |
| Unwanted case | If [condition], then the [system] shall [response] |
| Optional feature | Where [feature present], the [system] shall [response] |

The series README, for three or more plans that serve one capability:

````markdown
---
description: Plans for [capability], [the design they build, and why they are in this order]
tags: [plan, series, ...]
---

# [Capability]: Plans

[One line: the design this set builds, and why the plans are in this order.]

| # | Plan | Status |
|---|------|--------|
| 01 | Foundation | **landed**, plan deleted |
| 02 | [Second](02-second.md) | ready |
| 03 | [Third](03-third.md) | gated on [the gate] |
| 04 | [Fourth](04-fourth.md) | waits on [an open question]([path to the project's docs/open-questions.md]#product) |

```mermaid
flowchart LR
    P1["01 foundation"]:::landed --> P2["02 second"]:::ready
    P1 --> P3["03 third"]:::gated
    P2 --> P4["04 fourth"]:::gated
    classDef landed fill:#90EE90,stroke:#2E7D32,color:#000
    classDef ready fill:#81D4FA,stroke:#0277BD,color:#000
    classDef gated fill:#FFE082,stroke:#F57C00,color:#000
    %% MEANING: each plan, with arrows to the plans that depend on it
    %% COLOR: green = landed, blue = ready to hand over, amber = gated or waiting on a person
```
*Green = landed. Blue = ready. Amber = gated, or waiting on a person.*

## Conventions (every plan in this set)

[Rules the whole set follows, stated once here rather than in every plan.]

## Delivered so far

[One line per landed plan, so the record survives after its plan is deleted.]
````

| Element | Include when… |
|---------|---------------|
| Evidence | The plan fixes a defect someone observed. Cite what was seen |
| Enables | Other work is waiting on this, or its priority needs arguing |
| Approach | The path isn't obvious from the design, or the implementer will face a decision |
| Error Policy | Failure behavior isn't already settled by the design and the criteria |
| Series README | Three or more plans serve one capability. Read `../../mermaid-diagrams/SKILL.md` first |
| Open question | Planning turns up a decision only a person can make. Add it to the owning project's `docs/open-questions.md`, list it under the waiting plan's Prerequisites, and mark the plan as waiting on the board |
| verified | The plan cites code, which a real plan nearly always does |

## Questions to ask

Before writing:
- Will this honestly land in one commit, or is it a series that hasn't been split?
- Which design names this piece of work? If none does, the gap is further up the chain
- Can every criterion be proven on a running system? Which gate could stop the work entirely?
- What will the implementer run into that isn't written down?

After drafting:
- Could a reviewer approve it in five minutes?
- Could an agent build it without stopping to ask?
- Will any sentence still be true after the work lands? Move it to the design
- Did it grow beyond one commit while you wrote it? Split it

## What to avoid

| Pattern | Problem |
|---------|---------|
| One plan holding five pieces of work | That is an epic, not a ticket. Split it into a series, one landing commit per plan |
| Passing tests as the definition of done | Done means a running system showing its numbers |
| "Works correctly" | It can't be proven. Write the behavior the system shall show |
| Dictating internals | Name the surfaces: files, types, registrations. How the methods work is up to the implementer |
| Vague references | "See the docs" helps nobody. Give a file and line, and what to take from it |
| No limits on the implementer | They wander into unrelated work or run destructive tools. Fence off what they must not touch |
| Formal prerequisites, such as "design agreed" or "stakeholders aligned" | The implementer can't check them, and handing over the plan already implies them. Prerequisites are things that can be checked |
| Long "does not cover" lists | List an exclusion only when a reader might really assume it was included |
| Sentences that stay true after the work lands | Lasting facts belong in the design. The plan describes only the change |
| Glossing over a failed gate | Record the miss and why it happened. The measurement wins over what the plan said |
| Numbers deleted along with the plan | Move measured results into the design or README in the landing commit |
| Deleting the plan "later" | Delete it in the landing commit. A leftover plan says work is open when it isn't |
| A plan with no Implements line | Nobody can check it against a design, and its criteria trace back to nothing |

## Checklist

- [ ] One piece of work, honestly landing in one commit
- [ ] The Implements line points to the design that names this piece of work
- [ ] Written as shall-statements throughout; no sentence will still be true after the landing
- [ ] Criteria are grouped, live gates have numbers, and stop-go gates come first
- [ ] Constraints fence the work and say where each rule comes from
- [ ] References point to code to copy, with file, line, and what to take
- [ ] Three or more plans have a README with a status board and dependency diagram
- [ ] Decisions only a person can make are in `docs/open-questions.md`, linked from the plans that wait on them
- [ ] The landing commit moves the numbers forward and deletes the plan
- [ ] A person can approve it in five minutes, and an agent can build it without asking

## Exemplar

`exemplar.md` is the plan that builds the design exemplar's ANN-acceleration increment.
