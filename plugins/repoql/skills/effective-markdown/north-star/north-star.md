---
description: Guide for writing north star documents as evaluable declarations.
tags: [skill, effective-markdown, north-star]
---

# Writing North Star Documents

A north star is a list of things that should be possible. Each one is a declaration that can be checked with a yes or no: can we do this? The document opens with a short scene showing the experience when everything works. It closes by describing what working with the system is like once every declaration is true, and, where real ones exist, the ways it could still fail.

---

## Capsule: PaintTheDream

**Invariant**
Open with one paragraph that shows the whole experience as a scene, before the declarations break it into parts.

**Example**
"An agent points at a codebase and asks for all the repository interfaces, except the ones in generated code. It writes one pattern and makes one call. It doesn't need to know where the files are or what the symbols are called. It says what it wants, and the system finds exactly that."
//BOUNDARY: The paragraph shows the vision. The declarations are the parts that can be checked.

**Depth**
- It sets the scene before the structure
- It shows what the experience is like for the person or agent using it
- It explains why the declarations matter
- Readers see the whole before the parts

## Capsule: DeclarationsNotDescriptions

**Invariant**
After the opening, a north star states what should be possible, not what a system is.

**Example**
Description: "Globbing is a pattern language for selecting content."
Declaration: "An agent should be able to select any combination of files and symbols with a single pattern."
//BOUNDARY: If you can't check whether it has been achieved, it isn't a declaration.

**Depth**
- Each declaration is a test: can we do this?
- A description explains; a declaration commits
- Putting "I have a dream:" in front of a sentence tests whether it is really a declaration
- The actor is whoever the capability serves: an agent, a maintainer, a reviewer, a team. The examples here use "an agent" because that is one product's user, not because the format requires it

## Capsule: TheDreamTest

**Invariant**
Put "I have a dream:" in front of a statement. If it reads naturally, it is a declaration. If it sounds awkward, rewrite it.

**Example**
✓ "I have a dream: an agent should be able to select symbols without knowing which files they are in"
✗ "I have a dream: pattern matching works against indexed symbols". Rewrite it as "An agent should be able to trust that results reflect what has been indexed"
//BOUNDARY: System behaviors and constraints fail the test. Capabilities the actor has pass it.

**Depth**
- How something works fails: "exclusions are applied last"
- A constraint fails: "no context-specific escaping"
- What something returns fails: "readiness returns file counts"
- What the actor can do passes: "an agent can check whether the index is ready"

## Capsule: EvaluableStatements

**Invariant**
Every declaration can be checked against an implementation, with a yes or a no.

**Example**
"A pattern that works as a search scope works the same way in read, query, and glob_files."
To check it, try the same pattern in each place and see whether it behaves the same.
//BOUNDARY: A vague declaration like "patterns are flexible" can't be checked.

**Depth**
- Each declaration passes or fails
- Being specific is what makes it checkable
- If it is ambiguous, nobody can be held to it

## Capsule: VisionNotImplementation

**Invariant**
Declarations say what the user can do, never how the system is built.

**Example**
Right: "An agent should be able to filter symbols by where they are defined, without knowing their names."
Wrong: "UriRegistry tracks symbol locations for filtering."
//BOUNDARY: If swapping the implementation would change the declaration, it describes implementation, not vision.

**Depth**
- Capabilities, not components
- Outcomes, not mechanisms
- The declaration stays true whatever the implementation

## Capsule: AncestorToDesigns

**Invariant**
One north star guides many designs, and each design achieves some of its declarations.

**Example**
The north star declares: "Whether a scope is ready is always known before a search runs."
One design achieves it with UriRegistry. Another might achieve it with a database query. The declaration doesn't care which.
//BOUNDARY: If a declaration only makes sense for one design, it may be too narrow.

**Depth**
- Declarations stay stable while implementations change
- Several designs can satisfy the same declaration
- The north star outlasts any single design

## Capsule: TimelessDeclarations

**Invariant**
Declarations have no time markers. They say what should be possible, not what is missing today.

**Example**
Right: "An agent should be able to exclude symbols by line range."
Wrong: "Gap: constraints across fragments still need implementing."
//BOUNDARY: Gap analysis belongs in the design or the plan, not the north star.

**Depth**
- No "currently", "planned", or "gap"
- The same declarations should still read correctly in five years
- Progress is tracked elsewhere

## Capsule: TheAggregateExperience

**Invariant**
The "What Great Looks Like" section describes what working with the system is like once every declaration is true and built with skill. It describes the combined effect, never a summary of the declarations.

**Example**
Summary (wrong): "An agent can select files and symbols with one pattern, without manual filtering."
Combined effect (right): "Agents stop thinking about how to find code. They describe what they want in a single pattern and get exactly that back, so finding code is no longer a separate step in their work."
//BOUNDARY: If an entry maps one-to-one onto a declaration above, it is a summary. Cut it.

**Depth**
- Declarations are the individual parts, each checked on its own. This section is the whole, checked by reading it against the built system
- This is the only place a north star can ask for quality of execution, because "done with skill" describes the whole experience, not any single capability
- The opening paragraph is a scene, one moment. This section describes the lasting condition: what everyday work is like once it is all true
- Use bullet points, one effect each. Use a table only when the effects share a second dimension worth comparing. Never write paragraphs the reader has to dig through

## Capsule: WeHaveFailedIf

**Invariant**
A failure condition describes a way to fail that could happen even when every declaration is true. It is never just a declaration turned negative.

**Example**
✗ "We have failed if an agent cannot combine patterns." That is a declaration in the negative, and it is already covered by the declaration being false.
✓ "We have failed if an agent needs a tutorial to write its first pattern." Every declaration could be true and this could still happen.
//BOUNDARY: For each entry, ask: could every declaration above be true while this happens? If not, delete it.

**Depth**
- The section title is the start of a sentence: "We have failed if:". Each entry finishes it, so don't repeat "we have failed if" in the entries
- It catches what declarations can't: whether people adopt it, trust it, and can recover from mistakes, and how the capabilities are delivered
- The strongest entries pull against the declarations: failures that satisfying them could cause, such as evidence so thorough that nobody reads it
- Together, the declarations and failure conditions let you check the north star from both sides: every declaration true, every failure condition false
- Include this section only when you have real entries. A north star with no failure conditions is complete. A padded list is worse than none

---

## Questions to ask

Before writing:
- What should the actor be able to achieve with this capability?
- Can each declaration be checked with a yes or no?
- Would these declarations survive a complete reimplementation?

On wording:
- Does each statement pass the "I have a dream:" test?
- Is it a capability the actor has, rather than a system behavior or constraint?
- Could someone point to it and ask "can we do this?"

On scope:
- Are the declarations broad enough to guide more than one design?
- Are they specific enough to check?

On the whole:
- What is the experience when every declaration is true and the work is done with skill?
- How could someone satisfy every declaration and still miss the point?

On what discovery handed over:
- Which open questions came with the findings? Decide each one here, where the outcomes are chosen, unless it fails the open-questions admission test. Complete the sentence "this has to wait because only ___ can say". If the blank is a person (someone with the authority, the taste, or knowledge the repository doesn't have), add it to the owning project's `docs/open-questions.md` instead. An agent must never settle a policy question by writing it into a declaration

---

## Structure

```markdown
---
description: North star for [capability], [what it makes possible, in one clause]
tags: [north-star, ...]
---

# [Capability]: What Great Looks Like

> [One line: the essence of the capability]

[The scene: one paragraph showing what the experience is like when this
capability is fully built. An agent does X, and Y happens. No jargon and no
internals.]

---

## [A group of declarations]

- An agent should be able to [something specific that can be checked]
- [Another declaration]
- [Another declaration]

---

## [Another group]

- [A declaration, with a concrete example]
  ```
  [Example showing the declaration in use]
  ```

---

## What Great Looks Like

[The combined effect: what working with the system is like when every
declaration above is true and built with skill. Bullet points, one effect
each: what work is like, what disappears, what becomes possible. Use a table
only when the effects share a second dimension worth comparing. Never restate
individual declarations.]

---

## We have failed if:

- [A failure that could happen even with every declaration satisfied]
- [Another, only if it passes the same test; leave the section out rather than pad it]
```

---

## What to avoid

| Pattern | Problem | Rewrite as |
|---------|---------|------------|
| System behaviors | "Pattern matching works against indexed symbols" | "An agent should be able to trust that results reflect what has been indexed" |
| Constraints | "No context-specific escaping" | "An agent should be able to use one syntax everywhere" |
| What something returns | "Readiness returns file counts" | "An agent should be able to see how many files are still pending" |
| How something works | "Exclusions are applied last" | "An agent should be able to write exclusions in any order" |
| Implementation details | "UriRegistry tracks locations" | Leave it out |
| Vague hopes | "Patterns are flexible" | "An agent should be able to combine patterns into one selection" |
| Time markers | "Gap: cross-fragment support needs work" | Leave it out; it belongs in the design |
| Summarizing the declarations in What Great Looks Like | The whole is more than the parts restated | Describe the combined experience: what only emerges when all of it is true |
| Failure conditions that are negated declarations | Already covered by the declaration being false | Only failures that could happen with every declaration true |
| "Should be able to trust that…" wrapped around anything | Any system behavior passes the dream test if you phrase it this way | Use "trust" only for things the actor can check. Otherwise, name the capability the behavior serves |

---

## Checklist

- [ ] Opens with a paragraph that shows the whole experience
- [ ] Each statement passes the "I have a dream:" test
- [ ] Each declaration can be checked with a yes or no against an implementation
- [ ] No implementation details; the declarations would survive any rebuild
- [ ] No time markers or gap analysis
- [ ] No system behaviors or constraints, only capabilities of the actor
- [ ] Broad enough to guide several designs
- [ ] Specific enough to check
- [ ] What Great Looks Like describes the combined experience; no entry restates a single declaration
- [ ] Every failure condition could happen with all declarations true
- [ ] No `verified` key, because a vision has nothing to check yet

---

## Exemplar

`exemplar.md` states declarations for a pattern-matching capability.
