---
description: A fictional team wants to report how often search fails to uncover existing code. The study records activity but leaves the failure rate unknown.
tags: [findings, discovery, code-search, measurement]
---

# Can we report how often search fails?

The team wants to know how often developers miss code they could have reused. **We can't put a percentage on that.** Two developers described doing the work twice. We have no way to count how many searches ended that way, or even how many were attempts to find existing code.

## What the study can tell us

| Topic | Sources | What we can count |
|-------|---------|-------------------|
| [Finding existing code](finding-code.md) | Interviews and session logs | People who described duplicate work and sessions with reworded queries |
| [Inspecting results](inspecting-results.md) | Tool, logs and interviews | How far down the list people clicked |

It's tempting to report the 41% of sessions with reworded queries as failures. A developer who tries a second name and finds the original implementation would count as a failure. Someone who opens the first result, misses the original and starts writing could count as a success.

> [Query changes](finding-code.md#how-often-did-a-query-change) and [what a click tells us](inspecting-results.md#gaps) explain how both mistakes could happen.

## What we couldn't check

Nobody asked the developers what they were trying to find and whether they found it at the end of each search. A sample connecting those answers to the sessions could tell us how often rewording or clicking misleads us. Searches in the editor would still be outside the estimate.

> [Study population and interview limits](finding-code.md) explain whose experience the estimate could cover.
