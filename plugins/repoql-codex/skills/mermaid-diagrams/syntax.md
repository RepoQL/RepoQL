---
description: Cross-cutting Mermaid syntax rules for quoting, escaping, comments, layout engines, styling, and accessibility.
tags: [skill, mermaid-diagrams, syntax]
---
# Mermaid Syntax Reference

Cross-cutting syntax rules that apply to all diagram types.

---

## Quoting Labels

**Rule**: Labels with spaces or special characters MUST be quoted.

```mermaid
graph LR
    A["User Request"] --> B["Validate Input"]
    C["Size > 1MB"] --> D["Process (async)"]

    %% CRITICAL: Quotes prevent render failures
```

**Requires quotes**:
| Character | Example |
|-----------|---------|
| Spaces | `"User Request"` |
| Parentheses | `"Process (async)"` |
| Brackets | `"Array[0]"` |
| Colons | `"Key: Value"` |
| Commas | `"Name, Inc"` |
| Greater than | `"Size > 1MB"` |
| Less than | `"Count < 10"` |

---

## Escaping Markdown

**Rule**: Markdown syntax inside labels must be escaped.

```mermaid
graph LR
    Input --> Check{Size?}
    Check -->|"\> 1MB"| Large["Step 1\. Compress"]
    Check -->|"\< 1MB"| Small["Step 2\. Process"]

    %% ESCAPED: > < and 1. 2. would break without backslash
```

| Character | Problem | Solution |
|-----------|---------|----------|
| `>` | Arrow syntax | `\>` or quote |
| `<` | Arrow syntax | `\<` or quote |
| `-` at start | List syntax | `\-` |
| `1.` at start | Numbered list | `1\.` |

**Never use list numbering in labels**:
```
A -->|1. Do thing| B     WRONG
A -->|Do thing| B        RIGHT
```

**Line breaks in labels**: `\n` renders literally. Use `<br/>` instead:
```
A["Line one<br/>Line two"]
```

---

## Comments

Use `%%` for comments (invisible in output):

```mermaid
graph TD
    A --> B
    %% MEANING: What this diagram represents
    %% COLOR: What colors signify
    %% GOTCHA: What was omitted
    %% TIMING: Sync vs async behavior
```

**Standard comment types**:
| Comment | Purpose |
|---------|---------|
| `MEANING` | What the diagram represents |
| `COLOR` | What colors signify (required if colors used) |
| `GOTCHA` | Edge cases omitted for clarity |
| `TIMING` | Sync/async/sequential behavior |
| `NAVIGATION` | Orientation cues for complex diagrams |

---

## Layout Engines

Default is `dagre`. Use `elk` for complex routing:

```yaml
---
config:
  layout: elk
---
flowchart TD
    A --> B
    A --> C
    B --> D
    C --> D
```

| Engine | Use when |
|--------|----------|
| dagre (default) | Simple graphs, up to 10 nodes |
| elk | Complex routing, many edges |

**ELK won't fix structural issues** (complete bipartite patterns).

---

## Direction Options

| Syntax | Direction |
|--------|-----------|
| `TD` / `TB` | Top to bottom |
| `LR` | Left to right |
| `BT` | Bottom to top |
| `RL` | Right to left |

**Tips**:
- `LR` works better for cascading decisions
- `TD` works better for process flows with shared sinks

---

## Node Declaration Order

Nodes are laid out roughly in declaration order.

```mermaid
flowchart LR
    %% Declare in visual order: A left of B, B left of C
    A --> B
    B --> C
    A --> C
```

To fix layout issues, try:
1. Change declaration order
2. Try different direction
3. Switch to ELK layout
4. Add intermediate nodes
5. Split into multiple diagrams

---

## Styling Classes

```mermaid
flowchart TD
    Input --> Check{Valid?}
    Check -->|Yes| A:::success
    Check -->|No| B:::error

    classDef success fill:#90EE90,stroke:#2E7D32,color:#000
    classDef error fill:#FFB6C1,stroke:#C62828,color:#000
```
*Colors: Green = success, Red = error*

**Flowchart**: Use `:::className` inline

```mermaid
stateDiagram-v2
    [*] --> Done
    class Done success
    classDef success fill:#90EE90,stroke:#2E7D32,color:#000
```

**State diagram**: Use `class StateName className` (not `:::`)

---

## Accessibility Requirements

**Non-negotiable**:
- Black text on light backgrounds (`color:#000`)
- 3:1 contrast minimum (WCAG AA)
- Never rely on color alone
- Always explain colors in comments

**Suggested palette**:
```css
--success: fill:#90EE90,stroke:#2E7D32,color:#000
--error: fill:#FFB6C1,stroke:#C62828,color:#000
--warning: fill:#FFE082,stroke:#F57C00,color:#000
--info: fill:#81D4FA,stroke:#0277BD,color:#000
```

---

## Configuration Block

```yaml
---
config:
  layout: elk
  theme: base
  xyChart:
    showValues: false
  sankey:
    showValues: false
---
```

Place at top of diagram, before diagram type declaration.

---

## Subgraphs

```mermaid
flowchart TD
    subgraph Services["Microservices"]
        A[Auth]
        B[Payment]
    end

    Client --> Services
    Services --> Database
```

- Named with `subgraph id["Display Name"]`
- Can connect to entire subgraph
- End with `end`

---

## Edge Crossing Patterns

**Will cross** (structurally unavoidable):
- Notes on diverging branches
- Complete bipartite (N sources to M targets)
- Many-to-many connections

**Won't cross** (safe patterns):
- Simple diamonds (fan-out then rejoin)
- Decision trees (cascading if/else)
- Single back-edge cycles

**Fix attempts** (in order):
1. Change declaration order
2. Change direction (LR vs TD)
3. Use ELK layout
4. Add intermediate layer
5. Remove redundant sinks
6. Split into multiple diagrams

---

## Experimental Features

**Rule**: A diagram keyword ending in `-beta` is experimental — its syntax can change between Mermaid releases, and older renderers will not know it at all.

The types this skill documents in that state are `architecture-beta`, `sankey-beta`, `treemap-beta`, and `xychart-beta` — see `architecture.md`, `sankey.md`, `treemap.md`, and `xy-chart.md`.

Each needs a recent Mermaid. Rather than trusting a version number written down here, confirm against the renderer that will actually draw it — the GitHub or GitLab preview, the docs site, or whatever bundles Mermaid in your pipeline. A beta type that silently fails to render is telling you the renderer is older than the feature.

Prefer a stable diagram type where one expresses the same relationship. Reach for a beta type when nothing stable does, and expect to revisit it.

---

*Syntax rules apply across all diagram types. Master these once.*
