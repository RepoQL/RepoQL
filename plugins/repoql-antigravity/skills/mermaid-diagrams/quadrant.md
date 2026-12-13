---
description: Reference for Mermaid quadrant charts covering two-dimensional prioritization, effort/impact matrices, and risk assessment.
tags: [skill, mermaid-diagrams, quadrant-chart]
---
# Quadrant Chart Reference

**Use for**: Prioritization (2 dimensions), risk assessment, effort/impact matrices

**Don't use for**: >2 dimensions, precise data

---

## Basic Syntax

```mermaid
quadrantChart
    title Feature Prioritization
    x-axis Low Effort --> High Effort
    y-axis Low Impact --> High Impact

    quadrant-1 Major Projects
    quadrant-2 Quick Wins
    quadrant-3 Fill Ins
    quadrant-4 Time Sinks

    Feature A: [0.15, 0.85]
    Feature B: [0.65, 0.75]
    Feature C: [0.25, 0.55]
    Feature D: [0.82, 0.45]

    %% MEANING: Feature prioritization by effort vs impact
```
*Quick Wins (top-left, low effort + high impact) = do first*

---

## Quadrant Numbering

Numbers run counter-clockwise from the top-right. With a `Low --> High` x-axis and `Low --> High` y-axis, the positions map to:

| Quadrant | Position | x, y | Effort/impact meaning |
|----------|----------|------|-----------------------|
| quadrant-1 | Top-right | high, high | Major projects |
| quadrant-2 | Top-left | low, high | Quick wins |
| quadrant-3 | Bottom-left | low, low | Fill-ins |
| quadrant-4 | Bottom-right | high, low | Time sinks |

A point at `[0.15, 0.85]` (low x, high y) lands in the top-left — quadrant-2.

---

## Rules

- **Values: 0.01 < x,y < 0.99** (extremes unreadable)
- Keep quadrant and point labels short
- No duplicate coordinates
- Max 10-12 items
- Label every quadrant meaningfully
- Top-left = highest priority (low effort, high impact)

---

## Best Practices

- Always label both axes with direction (Low --> High)
- Name quadrants for your context
- Keep items away from edges
- Use for relative positioning, not precise values

---

## Common Mistakes

- Values at 0 or 1 (invisible/edge)
- Too many items (>12)
- Unlabeled quadrants
- Missing axis direction labels
- Assuming quadrant-1 is top-left — it is top-right

---

*Quadrant charts show 2D PRIORITIZATION. Use for effort/impact, risk/reward, urgency/importance.*
