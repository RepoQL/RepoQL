---
description: Which search problems a fictional team needs to solve so developers can reuse private code on their laptops.
tags: [findings, discovery, code-search]
---

# Finding code we can reuse

**Which problems should we tackle first if we want developers to reuse code the team has already written?**

1. **People miss existing implementations when they don't know the name.** Two developers described writing code they already had. All nine described asking a colleague to find where something was done.
2. **People have to dig for matches even when the right words are in the code.** Results come back in path order. Seven developers said they routinely scroll beyond the first screen.
3. **People can lose confidence in results they can't check.** Only two developers described this, but both abandoned the tool in question. This limits what we can gain on the first two problems. More useful matches help only if people trust them enough to use them.

All three problems have to be solved on developer laptops. The team can't send private code to a cloud service for indexing.

## The research

| Topic | Sources | What it establishes |
|-------|---------|---------------------|
| [Finding code without its name](../research/finding-code.md) | Interviews and session logs | What developers did when they lacked a name and how often they reworded queries |
| [Inspecting results](../research/inspecting-results.md) | Tool, logs and interviews | How matches are ordered, where people click and why two people stopped using another tool |
| [Where search can run](../research/local-search.md) | Policy, equipment register and interviews | Which machines and working conditions the team has to allow for |
| [Embedding models for laptops](../research/exemplar.md) | Existing research | Published memory requirements and CPU measurements |

## Missing the implementation costs more than scrolling

When you scroll to the second screen and recognise the function you need, you've lost some time. When you finish searching convinced it doesn't exist, you can spend the afternoon writing it again. That's why missed implementations come first, even though the evidence for scrolling is more widespread.

Two accounts establish that duplicate work happened. The logs can't tell us how often. A developer can reword a query and find exactly what they need.

> [The interviews and the limits of the rewording count](../research/finding-code.md) explain why we can identify the cost without estimating a failure rate.

## A relevant match can be a long way down the list

A file near the end of the alphabet has to wait its turn however closely it matches. The click records agree with what the developers said about scrolling. Among sessions that ended in a click, 63% ended with one below the first screen. We don't know how many of those clicks helped.

> [Result order and click depth](../research/inspecting-results.md#what-appeared-first) give the sort order, the interview sample and the query.

## People need to be able to check a match

Both developers who tried a cloud tool gave it up within a month. One said, “It found things, but I couldn't tell why, so I couldn't tell when it missed.” That is a reason to take trust seriously. Two people trying a different tool on public code give us little basis for predicting how the whole team would respond.

> [The cloud trial](../research/inspecting-results.md#could-people-check-why-something-matched) records both accounts and the limits of the trial.

## Where any solution has to work

The smallest laptop has 8 GB of shared memory. Search shares it with an editor and a browser. Published CPU measurements leave several options open, but none establishes acceptable performance on that machine under load.

> [Indexing policy and hardware](../research/local-search.md) set the constraints. The [model survey](../research/exemplar.md#resource-requirements) reports measurements on other hardware.

## Open questions for the north star

- How much coverage is worth trading for results people can check? The [two accounts of giving up the tool](../research/inspecting-results.md#could-people-check-why-something-matched) suggest a cost we haven't measured.
- Should finding an implementation work across checkouts? [Two interviewees raised it](../research/finding-code.md#what-happened-when-the-name-was-missing), but the log covers a single repository.

## What we couldn't check

- [Searches in the editor](../research/finding-code.md) weren't recorded. If developers already find most implementations there, scrolling could deserve first place.
- [The study covers one backend team](../research/finding-code.md). A team with different working habits could put more weight on checking a match. We would need evidence from them before extending this ranking to other teams.

---

## What changes with the question?

Compare the [answer for someone who needs a failure rate](../research/search-measurement.md). Two stories carry weight here because we care about the cost of a miss. They still tell us very little about its frequency. A reader can check both judgments against the same interviews.
