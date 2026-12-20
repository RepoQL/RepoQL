---
description: Structural template for low-agency process documents.
tags: [skill, effective-markdown, low-agency-process, template]
---

# Low-Agency Process Template

This template is a compass, not a form. Order is load-bearing here—detail where harm lives, trust elsewhere. Keep what the sequence needs; missing recovery paths is the dangerous gap.

> First test: if a reader skips or reorders a step, does *harm* occur (process), *incompleteness* (checklist), or merely a *suboptimal outcome* (guidance)? Only write this shape if the answer is harm.

---

```markdown
---
description: [The task this sequence performs, and why its order matters]
tags: [process, ...]
verified: { "commit": "[the commit the commands and paths were checked at]" }
---

# [Task]

[One line: what this runs, and why order matters.]

## Prerequisites

- [What must be true before step 1—credentials, backups, no concurrent work]

## Steps

### 1. [Action]

[Exact command where a wrong move is costly; general direction where it isn't.]

→ Verify: [The deterministic signal that this step succeeded]
→ If failed: [The recovery move—or "DO NOT PROCEED" and where to look]

### 2. [Action]

→ Verify: [...]
→ If failed: [...]

## Completion

- [The observable conditions that mean you are done]

## Recovery

If [step] fails partway:

1. [What NOT to do—the tempting-but-destructive retry]
2. [The safe restoration path]
3. [Who to escalate to, with what state]
```

---

## Deciding What to Include

| Element | Include when... |
|---------|-----------------|
| Prerequisites | Starting without them causes harm |
| Per-step verification | Always—a step you can't verify, you can't trust |
| Exact commands | The step is unforgiving and a typo is costly |
| Failure branch | Always on harm-bearing steps—"If failed" is the wisdom |
| Recovery section | Always—the omission is the most common dangerous gap |
| Completion | "Done" is not self-evident from the last step |

---

## Self-Check

- Is the order genuinely load-bearing, or is this a checklist wearing a process costume?
- Does every step have a verification a reader could check without guessing?
- Does every harm-bearing step have a failure branch?
- Is there a recovery path for partial failure, not just the happy path?
- Are prerequisites explicit, not assumed?
- Where order doesn't matter, did you say so—leaving flexibility intact?
