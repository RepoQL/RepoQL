---
description: Help agents find the right document by its headline, choose a section from its structure and check a claim against its source.
tags: [skill, effective-markdown, audiences, agent, retrieval, transclusion]
---

# Writing for agents

“I can still open reports, but my colleague can't sign in.”

Imagine you're the agent taking over that support request. You have the customer's words. The previous shift's conversation is missing. The customer is about to try signing out and back in. What would you want to know before you reply?

Now imagine you're the agent reviewing a change to token expiry. You have the code open. What might you learn from that same customer's experience that you couldn't learn from the code?

Either agent might first see a list of filenames and descriptions. Which of these would you open?

- `identity.md | Overview of the Identity service`
- `identity.md | How Identity issues tokens and why existing sessions can survive a sign-in outage.`

The second gives the reader a reason to choose this page before they know which component matters. The same reader might arrive directly at a section from a search result. Write for both routes.

## What shows up in headlines, structure and content?

| In RepoQL | What the writer controls | Try it |
|---|---|---|
| `=> tree: headlines` | In Markdown, the frontmatter `description`. In an RQL object, the document's `headline`. | Can you distinguish this page from its neighbours? If you document a macro, could the reader recognise the call from its signature? |
| `=> structure` | In Markdown, the headings and any capsules help form the outline. In an RQL object, you write the `structure`. | Can you tell where to look for the failing case? |
| `=> content` | The explanation, including any references that `read` expands. | Can you tell what happened, why, and when the answer would change? |

For Markdown, try a heading like “Which requests still work when Identity is down?” in place of “Failure modes”. For an object, include the useful distinction in the structure itself and name the node that explains it. An agent may have enough to answer at that depth.

Imagine a folder containing one object per operation. With just the headlines a reader should be able to see which operations exist. A structure that repeats “Export a PDF” wastes the next read. “Export needs Renderer to finish. If Analytics fails, the download still works. See `counts` for missing downloads” lets the agent decide whether it needs to read further.

Try the route in reverse. Suppose `explore` finds “Why a download may be missing from Analytics” in the [service catalog](../reference/exemplar.md). Does the passage tell the reader whether a missing count also means a missing PDF? Could they ask the same question of the other operations without reading every page?

## Capsule: DocumentChunking

**Invariant**
Give each independently readable passage the context needed to use it safely.

**Why**
The author controls the order of the page. A search result, a link to a section or a direct read of a node can take the reader straight past the premise.

**Example**
“Reports can accept an unexpired Harbour token for a Harbour report during an Identity outage because it already has the verification key.” The reader can see what needs to match, what can expire and what Reports already has.
//BOUNDARY: If someone needs to follow a whole sequence, direct them to the starting point before giving them a step that would be risky on its own.

**Depth**

- Split where the reader's question changes. Keep a correction with the claim it corrects and an exception with the rule it limits.
- Link to the heading a reader can open, like [the start of this capsule](#capsule-documentchunking). For a page indexed by RepoQL, pass the address from `markdown_headings.heading_uri` to `read`. Check that you get just the section you meant.
- When the details live elsewhere, state the consequence here and link to the place that owns the details. If changing the details would change the consequence, check both together.

## Which relationships can the reader safely infer?

“Export calls Analytics” and “Export calls Renderer” are both true. A reader investigating an outage still has to know which failure stops the export. Name the direction, purpose and consequence of the call. If your page has a diagram, label the arrows with the distinction that matters.

Use the names readers will see in the product and code. If support calls it “signed out” and the log says `TokenExpired`, put both where you explain the connection. Preserve exact spelling for anything the reader might search for or copy.

## Capsule: ProductiveUncertainty

**Invariant**
When the evidence allows several explanations, show what would distinguish them.

**Why**
An agent can take a plausible inference from one page and use it as a fact in the next. A precise gap gives the next reader a useful investigation.

**Example**
“The trace shows a PDF returned while the count was missing. Did Analytics reject the write or was the count delayed?” An acknowledgement from Analytics and a later read of the count would help distinguish the cases.
//BOUNDARY: Only offer explanations with a basis in the evidence. A missing observation by itself doesn't establish a cause.

**Depth**

- For behaviour, point to the relevant path through the code, a test or an observation. For intent, point to the decision where someone explained it.
- If an exchange changed the decision, keep what made the first answer reasonable and the evidence that displaced it. Link to the exchange when the reader can follow it.
- Preserve the scope of the claim when you repeat it in a headline, table or summary.

## When to link, transclude or cite a revision

Link to the original when readers need it occasionally. If they need it every time, RepoQL can show the relevant part where you discuss it. For example, if `identity.md` sits beside `Reports.cs`, put this on a line of its own outside a code fence.

```text
@./Reports.cs#symbol=Reports.VerifyToken
```

A relative reference follows the containing document's directory. Use `=> structure` on a class to show its members or `=> tree: headlines` on a folder to show its contents. Choose the smallest view that backs the claim. A method signature alone can't prove what the method does.

For example, the structure of `Analytics.cs` can tell you which methods are available. To learn whether Export still returns the file on a failed call, look in the caller. If the caller hands failures off to a shared policy, follow that link too. A reference can expand perfectly and show the wrong evidence.

Transclusion shows what the indexed source says when someone reads the document. For a historical claim, cite the revision that establishes it. Ordinary Markdown viewers show the reference as text, so keep the explanation understandable there too. See [the transclusion guide](help:///tools/read-transclusion.md) for address forms and limits.

## Try the routes your reader might take

- Scan the parent folder with `=> tree: headlines`. Search with `explore` using the symptom, without naming the solution.
- Read `=> structure`, then open just the relevant section. Would a reader starting there make a different decision from one who read the whole page?
- For a document with transclusions, check `=> content: preview` and then `=> content`. Confirm the expected source appears and still supports the explanation. A moved file can leave an unexpanded reference in an otherwise readable page.
- If readers will query the facts, check which rows the query returns. Be explicit about what you could verify. The [reference guide](../reference/reference.md) covers choosing a representation and checking the answer.
