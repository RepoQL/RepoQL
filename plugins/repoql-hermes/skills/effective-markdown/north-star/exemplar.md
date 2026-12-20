---
description: North star for globbing — select anything with one pattern: files, symbols, line ranges, or any combination.
tags: [north-star, globbing, patterns]
---

# Globbing: What Great Looks Like

> Select anything with one pattern: files, symbols, line ranges, or any combination.

An agent points at a codebase and asks for all the repository interfaces, except the ones in generated code, and whether they are ready to search. It writes one pattern and makes one call. It doesn't need to know where the files are, what the symbols are called, or how the index works. It says what it wants, and the system returns exactly what matches, with no false positives to filter out by hand. The same pattern syntax works everywhere, so the agent learns it once and uses it to select anything in the graph.

---

## Pattern Syntax

- An agent should be able to select files using standard glob syntax (`*`, `**`, `?`, `[abc]`)
- An agent should be able to combine multiple patterns into a single selection
- An agent should be able to exclude unwanted matches without separate filtering
- An agent should be able to write exclusions in any order and get the same result

```
src/**/*.cs;tests/**/*.cs;!**/Generated/**
→ All C# in src/ and tests/, excluding Generated/
```

---

## Symbol Selection

- An agent should be able to select symbols by name pattern without knowing file locations
- An agent should be able to use wildcards at any position in symbol names
- An agent should be able to select all children or descendants of a symbol
- An agent should be able to trust that results reflect actual indexed symbols

```
**/*.cs#symbol=I*Repository
→ All IXxxRepository interfaces, wherever they live
```

---

## Cross-Fragment Constraints

- An agent should be able to filter symbols by their source location without knowing symbol names
- An agent should be able to exclude symbols in specific line ranges
- An agent should be able to skip file headers, license blocks, or generated regions with one pattern

```
src/Auth.cs#symbol=*;!#line=1,30
→ All symbols in Auth.cs except those in the file header
```

---

## Mixed Granularity

- An agent should be able to get both containers and contents from a single pattern
- An agent should be able to navigate from file to symbol or symbol to file seamlessly
- An agent should be able to choose the right granularity without requerying

```
src/**/*.cs#symbol=*Repository
→ Returns:
  file:///src/Data/UserRepository.cs           (container)
  file:///src/Data/UserRepository.cs#symbol=UserRepository
  file:///src/Data/UserRepository.cs#symbol=IUserRepository
```

---

## Unified Syntax

- An agent should be able to use the same pattern in search, read, query, and scope checks
- An agent should be able to learn one syntax and apply it everywhere
- An agent should be able to move patterns between contexts without modification

---

## Scope Readiness

- An agent should be able to verify a scope is ready before semantic search
- An agent should be able to see exactly how many files are pending or failed
- An agent should be able to decide to wait, narrow scope, or proceed with known gaps
- An agent should be able to distinguish "nothing matches" from "not ready yet"

```sql
SELECT COUNT(*) = COUNT(CASE WHEN structure IS NOT NULL THEN 1 END) AS is_ready,
       COUNT(*) AS total,
       COUNT(CASE WHEN structure IS NOT NULL THEN 1 END) AS embedded
FROM Files
WHERE matches_glob(uri, 'file:///src/**/*.cs');
→ is_ready: true, total: 142, embedded: 142
```

---

## What Great Looks Like

- Agents stop treating selection as a separate search task. The thought "every repository interface outside generated code" is already almost the pattern.
- An agent narrows a selection from the whole codebase to a file, a symbol, or a line range by adding a few characters to the same pattern, without switching tools.
- What an agent learns about patterns in one tool carries over to every other tool, so each pattern it writes makes the next one easier.
- Agents spend their effort on what they want to see, not on how to ask for it. The time between wanting part of the codebase and having it in hand becomes negligible.

---

## We have failed if:

- an agent's first pattern, written on instinct, doesn't work
- a mistyped pattern returns an empty result instead of a signpost
- an agent reaches for grep because a pattern felt like the riskier bet
- patterns become easier to write than to read back, as regular expressions did

---

## Why This Works as an Exemplar

**It opens with a scene.** The first paragraph shows one moment: an agent asks for something with one pattern and gets exactly what matches. It uses no jargon and mentions no internals.

**Then it lists declarations that can be checked.** Every statement passes the "I have a dream:" test:

- "I have a dream: an agent should be able to select symbols by name pattern without knowing which files they are in" ✓
- "I have a dream: an agent should be able to check whether a scope is ready before running a semantic search" ✓
- "I have a dream: an agent should be able to use the same pattern in search, read, query, and scope checks" ✓

Statements that described system behavior ("pattern matching works against…") or constraints ("no context-specific escaping") were rewritten as capabilities the agent has.

**It ends with the combined effect, not a summary.** What Great Looks Like describes what working with patterns is like once every declaration is true and well built: selection stops being a separate task, learning carries across tools, and effort goes into what to see rather than how to ask. No entry matches a single declaration. Each describes something that only happens when they are all true, and each can be checked against the built system on its own.

**Every failure condition passes the test.** Each one could happen with every declaration true: a first attempt that fails, an empty result that gives no hint, an agent that quietly prefers grep. "We have failed if an agent cannot combine patterns" is deliberately absent, because it is a declaration turned negative, and the north star already fails if that declaration is false.

**The last failure condition is the strongest kind.** It pulls against the declarations. Delivering every combining and excluding capability above is exactly what could make patterns hard to read back, so satisfying the declarations could itself cause this failure.
