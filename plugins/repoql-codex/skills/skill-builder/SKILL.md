---
name: skill-builder
description: This skill guides intentional skill design. Use when creating, improving, or reviewing skills for ChatGPT and Codex. Requires a zone assessment to clarify what kind of skill is being built before writing content.
---

# Skill Builder

A skill exists to imbue or enhance a capability in the reader — writing a persona, making a pull request, summarizing an interview, communicating through visuals. The outcome you work back from is what changes **in the world** when that something works, not the artifact itself. *The skill exists*, *the code compiles*, *the document is structured* are not outcomes; they are scaffolding. The outcome is downstream of the scaffolding.

After the outcome, the agent needs two ingredients: **context** that invokes its latent knowledge (telling it only what it cannot know), and **verifiability** that asks judgment questions about whether the outcomes were delivered (with scripts where the answer is unambiguous).

The trap: confidently writing a skill on a subject you do not actually understand. The skill becomes a plausible essay rather than a useful artifact. Discovery is the gate against this — guard your own competence before encoding it for others.

**Required reading before writing:** the [`effective-markdown`](../effective-markdown/SKILL.md) skill, especially its [agent audience guide](../effective-markdown/audiences/agent.md). Skills are documents; the discipline that makes them effective for an agent reader lives there. Read both before you draft.

---

## The workflow

Each step is a question. The capsules below answer them. The questions are sequenced; the capsules are the depth.

### 1. What changes in the world when this succeeds?

→ *OutcomesInTheWorld*

Define success at the activity, not at the skill.

- What does the activity produce? Where can you observe its success?
- What changes in the world when it works?
- What separates excellent from adequate?
- What is the silent failure mode — wrongness that does not announce itself?

If any answer points back at the artifact (the skill, the code, the document), push further. Every downstream decision inherits this step's sharpness.

### 2. Do you deeply understand what you're skilling?

→ *Discovery*, *IterateThenCrystallize*

You cannot work backward from an outcome you have not seen. Read the documentation. Try the task yourself. Watch what produces great vs failure. Solve the task in conversation until the agent succeeds — *then* crystallize what worked into a skill. A skill written before the task has succeeded encodes an imagined process.

Be careful not to create a situation where the blind lead the blind.

### 3. What context does the agent need to succeed?

→ *Breadcrumbs*

Meet the agent where it is. The model already holds a great deal — invoke latent knowledge by pointing; only spell out what it cannot have from its training data.

- What facts does it lack? → [*Knowledge*](knowledge.md) — and is any of it specialized enough to load on demand?
- How should it think about this? → [*Wisdom*](wisdom.md)
- When does order matter? → [*Process*](process.md)
- What rules cannot be broken? → [*Constraint*](constraint.md)
- How will the skill enter context? → *DescriptionTriggers*, *ActivationDominates*
- How does the body persist across the session? → *StandingInstructions*
- What is spine, what is depth? What body shape fits the content? → *ProgressiveDisclosure*, *PolymorphicSkill*, *ProductiveAbsence*, *BodyShape*

The skill is the answer to *"what guidance produces great consistently here, given everything the agent already knows?"*

### 4. What questions tell you the outcomes were delivered?

→ *Verification*

Trace back from step 1. Each verification criterion is a question that demands judgment about whether the world changed as step 1 promised.

Deterministic yes/no criteria become scripts; questions that need interpretation stay in prose. If your only verification is construction-level, step 1 was vague — push back through the chain.

### 5. Calibrate.

Which zone dominates? *Knowledge*, *Wisdom*, *Process*, or *Constraint*? Name the primary, optionally a secondary.

The dominant zone shapes how the skill reads — a process skill is sequenced, a wisdom skill is philosophy, a constraint skill is rules. Read the zone's authoring guide before drafting.

**The calibration lives in your head or in `meta/DISCOVERY.md` — never in frontmatter.** There is no numeric zone score and no `zones:` field; both were retired. If the training data pulls you toward one, that pull is what this rule exists to resist.

---

## Capsules

### Capsule: OutcomesInTheWorld

**Invariant**
Outcomes live in the world, downstream of the artifact. The artifact existing is never the outcome.

**Example**
*"The persona skill exists"* — not an outcome.
*"Agents writing personas with this skill produce voices that pass blind comparison against the target writer"* — outcome.
*"The format handler is written"* — not an outcome.
*"Files of this format appear in the index, surface in search, expose symbols, and survive malformed input without stalling the pipeline"* — outcome.
//BOUNDARY: An outcome that points back at the artifact ("this skill is well-structured", "the code is correct") is scaffolding. Push until the answer points outside the work.

**Depth**
- The chain inherits this step's sharpness. A vague outcome guarantees construction-level verification because there is nothing else to point at.
- Test: does your verification question ask about something downstream of the artifact? *"Does it build?"* is upstream. *"Do users experience X?"* is downstream.
- SeeAlso: Verification, IterateThenCrystallize

### Capsule: Discovery

**Invariant**
You cannot write an effective skill without understanding the subject in excruciating detail first.

**Example**
Before writing a mermaid skill: read the documentation, create dozens of diagrams, discover what breaks, learn which features are experimental, understand why certain patterns fail.
//BOUNDARY: Calibration comes after discovery. You cannot assess what you do not understand.

**Depth**
- Sources: the user (ask questions), the internet (research), existing code (what actually works), your intuition (you have good instincts).
- Document findings in `meta/DISCOVERY.md` — your working memory.
- Discovery documents are messy and complete; skills are clean and selective.

### Capsule: IterateThenCrystallize

**Invariant**
Crystallize a skill from a solved task — never design one cold.

**Example**
First: have the agent do the task, iterating until the output is right. Second: extract the winning prompts and procedures into SKILL.md. Third: test that the skill alone produces the same quality without the iteration.
//BOUNDARY: A skill written before the task succeeds documents an imagined process and tends to overspecify.

**Depth**
- Skills are residues of success, not designs of intent.
- In-context learning gives faster signal than broad testing — earn the body by solving the task first.
- NotThis: drafting a SKILL.md from a use case before any session has produced the desired output.
- SeeAlso: Discovery

### Capsule: Breadcrumbs

**Invariant**
A skill activates latent knowledge — leave breadcrumbs, not schematics.

**Example**
A code-review skill does not say "review involves checking pull requests for defects." It says "review for missing error handling at boundaries; cite past PR feedback when patterns repeat." The first replaces what the model already holds; the second points it.
//BOUNDARY: When prior knowledge is genuinely absent — internal vocabulary, codebase conventions — write the full picture. Otherwise, breadcrumbs.

**Depth**
- Schematics replace; breadcrumbs activate. The model already holds the schematic for most things.
- Trade-off: breadcrumbs feel sparse, schematics feel thorough. The schematic's cost is paid on every activation.
- NotThis: restating general knowledge; defining widely-known terms; spelling out steps the model would derive. Test: would a smart engineer without your codebase context need this line?
- The next reader's training data is wider than the author's; trust that.

### Capsule: Knowledge

**Invariant**
Inject context that cannot be derived from first principles.

**Example**
API schemas defining valid request shapes. Internal naming conventions. Business rules for edge cases.
//BOUNDARY: If the agent could figure it out by reasoning, it belongs elsewhere.

**Depth**
- Knowledge is facts the agent lacks; explanation is facts the agent has but needs prompted.
- NotThis: generic best practices the agent already knows.
- SeeAlso: `knowledge.md`

### Capsule: Wisdom

**Invariant**
Introduce ways of thinking that generalize across contexts.

**Example**
"Write for intelligent agents who need structure, not scripts." This reshapes approach to documentation, skills, communication — everything.
//BOUNDARY: If it only applies to one domain, it is knowledge.

**Depth**
- Wisdom shapes thinking; knowledge provides facts.
- NotThis: templates, procedures, or domain-specific rules.
- SeeAlso: `wisdom.md`

### Capsule: Process

**Invariant**
Coordinate sequences where order matters and steps cannot be safely skipped.

**Example**
Deployment: build → test → stage → approve → deploy. Skipping "test" or reordering causes harm.
//BOUNDARY: If steps can be reordered freely, use a checklist instead.

**Depth**
- Process enforces order; checklists verify completion.
- Trade-off: more structure reduces errors but limits flexibility.
- SeeAlso: `process.md`

### Capsule: Constraint

**Invariant**
Enforce rules where deviation is the failure mode.

**Example**
Security policy: never log credentials. Never commit secrets. Always validate external input.
//BOUNDARY: If deviation is acceptable in some contexts, it is guidance.

**Depth**
- Constraints are non-negotiable; guidance permits judgment.
- Trade-off: stricter constraints reduce risk but may block valid approaches.
- SeeAlso: `constraint.md`

### Capsule: DescriptionTriggers

**Invariant**
A description triggers by matching the user's words — front-load them.

**Example**
description: Reviews a pull request for problems only — bugs, security issues, correctness errors at boundaries, convention violations. Use when asked to "review this PR" or "check this PR for issues."
//BOUNDARY: "Helps with code review" reads as documentation; "Use when asked to review a PR" reads as a trigger.

**Depth**
- Front-load the user's vocabulary; what would they actually say to ask for this?
- Trade-off: pushy descriptions over-trigger; vague ones under-trigger. The skilled range is narrow.
- NotThis: a "When to use" section in the body — the body is never read pre-activation.
- Format: third person, no `<>`, kebab-case dirname equals `name`, ≤1024 chars.
- SeeAlso: ActivationDominates

### Capsule: ActivationDominates

**Invariant**
Until the description triggers, the body might as well not exist.

**Example**
A community skill audit found 73% silently broken — descriptions never matched, bodies never read. The bodies might have been beautiful. Activation gates everything.
//BOUNDARY: Over-triggering is worse than under-triggering — the wrong skill firing costs more than no skill firing.

**Depth**
- The natural impulse is to polish the body; the leverage is in the trigger. Iterate on the description first, always.
- Test: ask the agent "when would you use this skill?" and watch what it quotes. If the description sounds like documentation, rewrite.
- SeeAlso: DescriptionTriggers

### Capsule: StandingInstructions

**Invariant**
A skill body persists for the session — write standing rules, not one-shot procedures.

**Example**
"When working on this codebase, prefer X over Y." — fires every turn after activation.
"First do X, then do Y, then do Z." — fires once at activation, then the agent is on its own.
//BOUNDARY: Sequential procedures fit one-shot tasks; standing rules fit ongoing work.

**Depth**
- Activation is a single moment; the session is many turns. Body content does both, but is stronger in the second register.
- Auto-compaction preserves earlier body content and drops later content during summarization — standing rules survive better than procedures buried late.
- NotThis: numbered procedures meant to be followed in order. They fire once; the rest goes unread.
- SeeAlso: ProgressiveDisclosure, ActivationDominates

### Capsule: ProgressiveDisclosure

**Invariant**
A skill discloses in three levels — trigger, body, references — so the reader pays only for what is needed.

**Example**
description fires the skill (always loaded).
SKILL.md body is read once on activation.
references/, scripts/, assets/ load only when the body points to them.
//BOUNDARY: A body that re-prints what a reference says collapses two levels into one.

**Depth**
- The first level decides whether the second is spent. Treat the description as load-bearing, not as documentation.
- Reference what the body needs by relative path; the reader fetches when the body says so.
- Trade-off: deeper hierarchies free body tokens but raise discovery cost. Keep references one level from SKILL.md.
- NotThis: nested chains (body → ref-A → ref-B → ref-C). Readers stop following at depth two.
- SeeAlso: PolymorphicSkill, ProductiveAbsence

### Capsule: BodyShape

**Invariant**
The body's shape follows its content. Multiple distinct invariants benefit from capsules; one unified frame benefits from flowing prose.

**Example**
This skill has many distinct invariants — *OutcomesInTheWorld*, *Discovery*, *Breadcrumbs*, *Verification* — and reads naturally as separate capsules. A skill about writing error messages where every section serves *"the next agent must self-recover from the message alone"* reads better as flowing sections that keep the frame visible throughout. Fragmenting it into capsules would lose the unifying thread.
//BOUNDARY: Capsule structure is one form, not the only form. Choose based on whether you have multiple invariants or one frame.

**Depth**
- Test: can you write a closing line that ties the whole skill together in one sentence? If yes, you probably have one frame — flowing prose serves it better. If you'd need three sentences for three threads, you probably have multiple invariants — capsules.
- The `### Capsule:` markers are visual separators. The invariant/example/boundary/depth structure can still live inline without them.
- Shape over template applies to the skill itself, not just what the skill teaches.
- SeeAlso: ProgressiveDisclosure

### Capsule: PolymorphicSkill

**Invariant**
Shared concepts upfront let variations inherit context without restating it.

**Example**
This skill: SKILL.md defines the workflow and capsules. Each zone has a reference file with specific guidance. The shared model loads once; variants are pulled only when needed.
//BOUNDARY: If variations share nothing, they are separate skills, not a polymorphic one.

**Depth**
- The agent reads only the branch it needs, not all branches.
- Zone inheritance: references inherit the parent's calibration as a starting point; adjust per reference based on what needs to be presented.
- SeeAlso: ProgressiveDisclosure, ProductiveAbsence

### Capsule: ProductiveAbsence

**Invariant**
Omit enough that the reader cannot succeed without engaging the referenced material.

**Example**
The zone capsules tell you what each zone IS, not how to write one well. You cannot write a good wisdom skill from this page alone — you must read `wisdom.md`.
//BOUNDARY: Absence is productive only when the path forward is clear. Missing information with no pointer is just incomplete.

**Depth**
- Productive absence drives engagement; incompleteness causes failure.
- The gap is a forcing function. Enough to orient, not enough to fake competence.
- Use deliberately to ensure vital references are read, not skimmed past.
- SeeAlso: PolymorphicSkill, Breadcrumbs

### Capsule: Verification

**Invariant**
Verification criteria are questions that demand judgment; deterministic checks become scripts.

**Example**
*Prose, asks judgment:* "Do agents read files of this format with the same fidelity as other formats? Does search find content using terms a user would naturally try?"
*Script, no judgment needed:* `scripts/check_index_categories.py` — passes or fails on whether `Files` shows the expected `content_category`.
//BOUNDARY: If a misread has silent harm and the answer is unambiguous, script it. If the criterion requires interpretation, prose is the right form.

**Depth**
- Questions force interpretation; statements get nodded past.
- Trace verification questions back from step 1's outcomes. Construction checks belong upstream (build, tests, types) and need not live in the skill body.
- Anthropic's office skills (`docx`, `pdf`, `xlsx`, `pptx`) lean heavily on scripts for the deterministic parts. See `scripts.md`.
- SeeAlso: OutcomesInTheWorld, Constraint

---

## Zone calibration

Naming the dominant zone focuses what the skill encodes. Worked examples:

| Skill | Primary | Secondary | Why |
|-------|---------|-----------|-----|
| API integration | Knowledge | — | Mostly injecting facts the agent does not have |
| Deployment workflow | Process | Constraint | Sequence matters; some rules block |
| Security review | Constraint | Wisdom | Rules dominate; mindset shapes interpretation |
| Writing for agency | Wisdom | — | Pure philosophy |
| Code review | Wisdom | Knowledge | Mindset, with codebase-specific context |

High constraint does not automatically mean low agency. *"These outcomes must be achieved"* (high agency) differs from *"Follow these exact steps"* (low agency). Both enforce constraints.

The calibration is a forcing function for *you*, the author — not a property of the artifact. The skill ships the shape that came from the thinking, not the thinking itself.

---

## Mechanical must-knows

Footguns that fail silently if missed:

- **Filename is exactly `SKILL.md`.** Case-sensitive.
- **Folder name is kebab-case.** Folder name equals frontmatter `name` (or `name` is omitted and the directory name is authoritative).
- **Frontmatter recognized fields:** `description` (required), and optional `name`, `tags`, `license`, `metadata`, `allowed-tools`. Other top-level fields are ignored at trigger time and add noise.
- **No top-level `zones:` field.** Track the calibration under `metadata` or in `meta/DISCOVERY.md` if you need it — it is a property of how you made the skill, not of the skill.
- **`description` is required, ≤1024 chars, no `<` or `>`.** Angle brackets break system-prompt interpolation.
- **No `README.md` inside the skill folder.** Documentation goes in `SKILL.md` or `references/`. A repo-level README for human visitors lives outside the skill folder.
- **Body cap: ~5,000 tokens.** Above that, move depth into `references/`.
- **References one level deep.** Readers stop following at depth two.
- **`allowed-tools` is experimental.** Treat as advisory, not portable.

---

## Reference files

By zone — consult based on your calibration.

| Zone | Authoring guide | Template |
|------|-----------------|----------|
| Knowledge | `knowledge.md` | `knowledge-template.md` |
| Process | `process.md` | `process-template.md` |
| Constraint | `constraint.md` | `constraint-template.md` |
| Wisdom | `wisdom.md` | `wisdom-template.md` |

Cross-cutting: `scripts.md` — when to use scripts, best practices, platform considerations.

---

## Testing

Launch a subagent — fresh, given only the goal, not the name of the skill.

- **Did it choose to invoke the skill?** If not, the description is wrong, not the body.
- **Did its output deliver the outcomes from step 1?** Not "is the output usable" — does what came out match what you said great looks like, in the world?
- **Did it follow the skill once invoked?** If steps were skipped, the body is procedural where it should be standing.
- **What did it find unclear, missing, or redundant?** Ask the subagent directly.

The subagent catches what the author would have unconsciously corrected for. The human catches what the subagent cannot see. The next iteration closes the loop.

---

*Outcomes in the world. Context invokes latent knowledge. Verification asks judgment. Trust the reader — they will be smarter than you when they read this.*
