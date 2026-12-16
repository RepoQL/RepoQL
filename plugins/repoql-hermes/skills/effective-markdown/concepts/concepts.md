---
description: Guide for writing concept documents as capsules.
tags: [skill, effective-markdown, concepts]
---

# Writing Concept Documents

Concepts are capsules. Read `capsules.md` in full before writing.

## Worth Exploring

- What truth did you learn that would change how someone thinks?
- Can you say it in one line?
- Why is it true — and what does getting it wrong cost?
- What concrete example makes it click?
- Where does this NOT apply?

On what you've drafted:
- Would someone quote your invariant?
- Does the why give the mechanism, or just restate the rule?
- Does the example carry the weight, or does it need the invariant explained?
- Have you stated the boundary, or left it to be misapplied?

## When to Write a Capsule

| Capsule | Not capsule |
|---------|-------------|
| Changes how someone thinks | Changes what someone knows |
| "Wrong info is worse than missing" | API parameter reference |
| "Primacy frames interpretation" | How to configure logging |

## The Metadata Is Not Optional

A capsule is captured through `capture_concept`, which writes the frontmatter as well as the prose. That frontmatter decides whether the capsule is ever seen again — a perfect invariant with the wrong relevance glob is a capsule nobody retrieves. Capture validates these and refuses the write rather than storing something unfindable.

| Field | Required | What it decides |
|-------|----------|-----------------|
| `name` | Always | The retrieval anchor. CamelCase, letters and digits only — no spaces, hyphens, or underscores. |
| `invariant` | Always | The one-line idea. Capture rejects one long enough to read as more than a single idea; mechanism and stakes belong in the why. |
| `category` | Always | `principle`, `wisdom`, `rule`, `shape`, or `knowledge` — and with it, whether evidence is demanded and where the capsule is placed. |
| `tags` | Always | The search surface. |
| `relevance` | Always, except `principle` | Semicolon-delimited URI globs. The capsule surfaces when an agent touches a matching file. A principle applies everywhere and takes none. |
| `isUniversal` | Always | Whether it also loads into the always-on index every agent carries. Earn that only if the idea can be violated without opening a file the relevance globs match. A `principle` is always universal. Written to the capsule either way. |
| `verification` | For `knowledge` | URI globs or http(s) URLs that fact-check the claim. Knowledge is a factual map and fails closed without proof; for `rule` and `shape` it is optional but encouraged; `principle` and `wisdom` are never fact-checked, and supplying evidence for one is rejected. |
| `ttlDays` | Whenever verification is given | How long the evidence stays trusted before re-checking. |

The contract field by field, with worked examples and relevance-glob patterns: `help:///tools/capture-concept.md`.

## The Work

Read `capsules.md`. Apply it. Capture through `capture_concept` rather than hand-writing the file, so the frontmatter is correct and the capsule lands where the corpus can find it.
