---
description: Format specification for token-efficient concept capsules.
tags: [skill, effective-markdown, concepts, capsules]
---

# Token efficient concept capsules

Use capsules as 'AI flash cards' to capture understanding in as few tokens as possible. A capsule states one timeless idea, says why it is true, shows it once, and clarifies only as needed.

## Capsule: CapsuleForm

**Invariant**
A capsule runs Invariant → Why → Example → Depth in that order; a section the author did not write is omitted, never stubbed.

**Why**
The fixed order is a retrieval-and-trust contract. The invariant is the anchor a reader recalls by; the why is what lets them trust and correctly apply it; the example binds it to practice; the depth covers the edges. `capture_concept` is the authority on the emitted shape: it always writes the Invariant and writes Why, Example, and Depth only when they were supplied. A placeholder would read as content to the next agent; an absent section is an honest gap. So a capsule that deserves a reason, an example, or its edges gets them only because its author chose to give them; nothing in the format will notice their absence.

**Example**
Name: `CircuitBreaker`
Invariant: "Stop calls to an unhealthy dependency until recovery is shown."
Why: a failing dependency turns every call into latency and cascading failure; failing fast preserves the caller.
Example: fast local errors returned while probing for recovery.
Depth: differences vs backoff; trade-offs; near-miss clarifications.
//BOUNDARY: Dropping the Why is allowed; reordering the four sections is not.

**Depth**
- Distinction: only the Invariant is structurally mandatory — Why, Example, and Depth simply do not appear when not supplied.
- Optional in the format is not optional in practice: a rule wants its Why, and almost every capsule wants an Example; a bare knowledge fact is the case where omitting the Why is defensible.
- One idea per capsule; split if you need "and."
- No history, release notes, dates, or vendors in the invariant — those belong in git, not the anchor.
- Titles are short `CamelCase` nouns.
- SeeAlso: `help:///tools/capture-concept.md` for the field-by-field capture contract.

---

## Capsule: InvariantWriting

**Invariant**
Write the idea so it remains true across time, stacks, and vendors.

**Why**
The invariant is the retrieval key and the part that must survive for years. Embed a number, a policy, or a vendor and it rots the first time any of those change — and a rotted anchor scatters recall, because agents match against it.

**Example**
Bad: "Open the breaker for 30 seconds after 5 errors."
Good: "Stop calls to an unhealthy dependency until recovery is shown."

**Depth**
- Prefer general verbs and nouns; avoid numeric thresholds.
- Use plain words; do not embed policy, config, or telemetry.
- Keep ≤ ~30 tokens (≈ ≤ 25 short words). Shorter is better.
- Do not include the reason, examples, or caveats inside the invariant — the why and example carry those.

---

## Capsule: WhyWriting

**Invariant**
State why the invariant is true and what violating it costs — the rationale, never the rule restated.

**Why**
A rule without its reason is memorized, not understood. An agent that knows the causal mechanism applies the invariant correctly in cases the example never showed, and trusts it enough to follow under pressure instead of rationalizing an exception. Rules followed blindly are followed wrongly at the edges — the why is what makes a rule *true* rather than merely *given*.

**Example**
`SourceGenJsonNeedsNamingOptions` states "declare camelCase + case-insensitive naming options." Its why — "a bare context binds case-sensitive PascalCase, so lowercase payloads bind null, and an endpoint that ACKs bad input turns that into a silent outage" — is what lets a reader recognize the same trap in a serializer they have never seen.

**Depth**
- Lead with the causal mechanism, which is timeless; then name the cost of getting it wrong, so the rule earns its authority.
- One tight paragraph of prose, not bullets — the mechanism is the point; a concrete consequence may ground it.
- The scar that earned the rule appears here as *cost*, not as a dated chronicle — the incident lives in git ([[ExamplesAnchorPrinciplesTravel]]).
- For a bare fact (a knowledge capsule), the why answers "what this unblocks." If you cannot say why it matters, it may not deserve a capsule.

---

## Capsule: ExampleWriting

**Invariant**
A small, concrete example binds the invariant to practice without introducing time.

**Why**
An example shows shape that prose cannot, but a reader treats it as the boundary of intended use, not one point inside it. So an example teaches syntax and technique — never meaning the invariant and why already carry — or it silently narrows the idea to its own domain.

**Example**
Client retries a lost response by sending the same request with an `IdempotencyKey`; the server returns the original effect, not a duplicate.
//BOUNDARY: A new effect field requires a new key.

**Depth**
- Prefer the typical case; add exactly one boundary if misuse is common.
- Use neutral pseudocode or plain steps; no product names.
- Keep the example readable in ≤ 5 lines.

---

## Capsule: DepthWriting

**Invariant**
Depth clarifies terms, trade-offs, and distinctions without changing the idea.

**Why**
Depth serves the reader who has already accepted the invariant and now needs the edges — distinctions from neighbors, trade-offs, what this is *not*. Fold that into the invariant or why and you dilute both the anchor and the reason; keep it last so the load-bearing parts stay sharp.

**Example**
- Distinction: backoff reduces pressure; a breaker preserves availability.
- Trade-off: faster detection reduces exposure but risks flapping.
- NotThis: retries without a key are not idempotent.
- SeeAlso: [[RetryPolicy]], [[Backpressure]]

**Depth**
- Use bulleted lines; each line is self-contained.
- No expanding history or changelogs; keep it evergreen.
- Link related capsules as `[[CapsuleName]]`; no external refs required.

---

## Capsule: Boundary

**Invariant**
A boundary example marks the safe edge so models avoid unsafe extrapolation.

**Why**
Models extrapolate from an example outward. An unmarked safe edge invites confident misuse just past it — the boundary draws the line exactly where the reader would otherwise have guessed wrong.

**Example**
Limiter admits requests per actor up to the actor's share; once the share is spent, further requests from that actor wait or drop.
//BOUNDARY: A global overload policy can still shed all actors.

**Depth**
- The boundary is conceptual, not a numeric constant.
- Include only when the edge is a common failure mode.
- Keep one boundary per capsule to avoid over-anchoring.

---

## Capsule: Composition

**Invariant**
Compose answers by selecting compatible invariants; never average conflicting ideas.

**Why**
Capsules are chosen and combined, not blended. Averaging two conflicting invariants produces guidance that honors neither and reads as confident incoherence — the reader cannot tell which idea is load-bearing.

**Example**
For "payment retry," select [[IdempotencyKey]] and [[RetryPolicy]]; reject [[ExactlyOnceDelivery]] if it conflicts with transport behavior; explain the choice.

**Depth**
- Prefer the more specific invariant when two apply.
- If two invariants genuinely conflict, pick one and state why.
- Cite capsule names so composition is explicit.

---

## Capsule: Maintenance

**Invariant**
Invariants are immutable; why, examples, and depth evolve; new understanding becomes a new capsule.

**Why**
The invariant is the retrieval anchor every reference and memory is built on. Mutate it and you silently break all of them — stability is what makes the anchor trustworthy. New understanding is additive: a new capsule, not a retcon of the old one.

**Example**
If idempotency semantics change, write `IdempotencyKeyV2` with a new invariant; keep the old capsule intact; cross-link in SeeAlso.

**Depth**
- Do not retcon invariants; stability is the retrieval anchor.
- Refresh the why and example as understanding deepens — those are allowed to move.
- Cull duplicates by merging examples under the clearer invariant.

---

## Capsule: TokenHygiene

**Invariant**
Choose strings that minimize sub-tokens while keeping meaning clear.

**Why**
Capsules live in context windows and are recalled by name. Bloated or punctuated names cost tokens on every load and tokenize into fragments that scatter recall; synonyms split one idea across two anchors.

**Example**
Good names: `CircuitBreaker`, `RetryBudget`, `IdempotencyKey`, `FairLimiter`.
Avoid: `flow-control-circuit-breaker`, `retry_budget`, `Idempotency Key`.

**Depth**
- Prefer `CamelCase` for names; avoid hyphens and underscores.
- Use short, common words in invariants; avoid rare jargon if a common term exists.
- Keep ASCII; avoid emoji and decorative punctuation.
- Favor singular nouns for names: `RateLimiter` not `RateLimiters`.
- Trim function words that add no meaning: "that," "very," "really."
- If two phrasings are equally clear, pick the one with fewer tokens.

---

## Capsule: PrimacyRecency

**Invariant**
Readers weight the first and last things most — open with the invariant and its why, and end on what should linger.

**Why**
Attention is front- and back-loaded: a reader who skims keeps the opening, and a reader who finishes keeps the ending. Spend both deliberately. The invariant earns primacy; the closing line should be the takeaway or the edge that prevents misuse — never restated setup, filler, or an authoring checklist.

**Example**
A capsule opens on its invariant line and closes on a sharp Depth bullet — a distinction or a boundary — so the last thing read is substance, not a recap.

**Depth**
- Primacy: the invariant is the first line; the why immediately follows.
- Recency: make the final line earn its place — a boundary, a NotThis, or the sharpest distinction.
- Do not bury the idea behind setup, and do not waste the ending on a generic summary.

---

## Capsule: Template

**Invariant**
A minimal template keeps capsules uniform and easy to scan.

**Why**
Uniform shape is what lets a reader skim a hundred capsules and a writer add one without re-deciding the form. The template is the shape every capsule snaps to.

**Example**

```markdown
## Capsule: <Name>

**Invariant**
<One timeless sentence. No vendors. No history. ≤ ~30 tokens.>

**Why**
<Optional. Why the invariant is true and what violating it costs. Mechanism first; one tight paragraph. Omit only for a bare fact.>

**Example**
<Typical use in ≤ 5 lines.>
<Optional> //BOUNDARY: <Edge that marks the safe limit.>

**Depth**
- <Distinction>
- <Trade-off>
- <NotThis>
- <SeeAlso: [[Name]], [[Name]]>
```

**Depth**
- Keep visible text compact; avoid long paragraphs outside the why.
- Prefer line-broken bullets over prose walls in Depth.
- Keep names stable; reuse them exactly when referenced.

---

## Example Capsules (as models)

### Capsule: CircuitBreaker

**Invariant**
Stop calls to an unhealthy dependency until recovery is shown.

**Why**
Calling a failing dependency converts each request into latency and a thread held waiting; under load that cascades into the caller's own exhaustion. Failing fast and probing for recovery keeps the caller alive while the dependency heals.

**Example**
Service marks the dependency unhealthy after repeated failures and returns fast local errors while probing for recovery.
//BOUNDARY: Do not retry through the breaker; retry only after recovery is shown.

**Depth**
- Distinction: a breaker protects availability; backoff reduces pressure.
- Trade-off: faster trip shortens risk but may flap; slower trip stabilizes but extends exposure.
- SeeAlso: [[RetryPolicy]], [[Backpressure]]

---

### Capsule: IdempotencyKey

**Invariant**
A stable request key makes repeating an operation produce the same effect as doing it once.

**Why**
Networks lose responses, so clients retry; without a key the server cannot tell a retry from a new request and duplicates the effect. The key is the identity that lets the server recognize "I already did this" and return the original result.

**Example**
Client repeats a create request with the same key after a lost response; server returns the original result without duplicating work.
//BOUNDARY: Changing any effect-determining field requires a new key.

**Depth**
- NotThis: retries without a key are not idempotent.
- Trade-off: broader key binding avoids duplicates but may reject benign changes.
- SeeAlso: [[RetryPolicy]], [[ExactlyOnceDelivery]] (distinction).
