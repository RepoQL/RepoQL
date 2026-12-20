---
description: Choose an existing source, CSV or linked .rqlobject records for lookup, then check what the published query actually returns.
tags: [skill, effective-markdown, reference, csv, rqlobject, relationships, sql]
---

# Writing a reference

Start with a question someone will ask more than once. “Which services does export call?” and “Which services have to be up for export to succeed?” can have different answers. What would a reader have to know to tell them apart?

## Where should the facts live?

If an existing source already answers the question, teach readers how to query it. A second inventory gives someone two places to update. When you own the data, choose the simplest format that lets the reader get the answer.

| What the reader needs | A good fit |
|---|---|
| A few stable values beside an explanation | A Markdown table |
| A list that changes with the code | A query, a link or a [transclusion](help:///tools/read-transclusion.md) of the relevant source |
| Rows with the same fields, such as service names and owners | CSV with a header and stable keys. A separate table of pairs works well for a simple relation. |
| Records people search for by meaning, with parts they can read separately and relationships they can query with reasons | One `.rqlobject` per record, with Markdown content and explicit edges |

A Markdown link already lets readers follow a connection. Use an explicit edge when the *meaning* of that connection affects the answer. In the [service catalog](exemplar.md), two services appear in the same operation. Only one can prevent it from finishing.

Consider the same two services in a different catalog. Suppose all anyone needs is a list of caller and callee pairs. A CSV with two columns can answer that. Adding a role column can distinguish optional calls, too. The [example](exemplar.md) uses an RQL object because the same catalog also needs to explain the operation. Support can open the explanation of one step directly. An engineer can query dependencies from that step or from the whole operation across the catalog.

## Capsule: DataGuidanceSplit

**Invariant**
Keep each fact where someone can maintain it, and explain what a reader may conclude from it.

**Why**
The same pair of names can describe several relationships. A query can return exactly the rows the author intended and still lead the reader to a wrong conclusion.

**Example**
Analytics is required for counting a download. Export uses Analytics but can deliver the file without it. A reader asking what can stop delivery needs both the role of the service and the scope of the claim.
//BOUNDARY: A missing edge means the catalog makes no claim unless you have established that it covers every case.

**Depth**

- Define the unit. Is one row a service, an operation, a call attempt or a distinct caller and callee pair?
- Identify it with a stable key. Say which names can change or repeat and which fields are safe to join on.
- Explain what an empty field means. If “unknown” and “none” would lead to different decisions, give the reader a way to tell them apart.

## How will someone find new records?

For a fixed vocabulary you own, list every value and its meaning. For a growing collection, give the query that finds its members, one known result and the rule for including it. Someone adding the next record should know where it belongs, how to verify it and what will pick it up automatically.

For CSV, use a header and consistent columns. In RepoQL, semantic search can find a table by its headline and columns. Use [CSV queries](help:///formats/csv.md) to find individual rows. If someone searches for “who owns Analytics”, give them that language in the accompanying Markdown and a query they can adapt to another service.

For an RQL object, write the headline for someone choosing between records. Put the terms someone would search for and the facts they need to recognise a match in `structure`. Use `content` to explain the record. Give a part a stable node key if someone will want its own address. Put values used for filtering in `properties` and connect records with edges. A word that appears only in a property can be missing from the readable text. Give readers the vocabulary they need in the explanation, too. The [format guide](help:///formats/rqlobject.md) defines the schema and views.

## Check the answer against the source

Run the published query. Check one row you expect and one plausible result it should leave out. Drop a filter you think matters. Would the example catch the mistake? In the service catalog, removing the scope filter admits a different part of the operation. Removing the role filter admits an optional service.

If you have the schema but can't access the records, try a small fictional dataset. Include a case where two mistakes would cancel out in the total. For instance, one service has two owners and another has none. A count of two owners for two services can hide both exceptions. Check which names come back. Say what you tested with invented rows and what still needs checking against real data. Label a query you couldn't run as untested.

Also check the result through the views readers use to find it. The CSV indexer and the `csv` query can disagree about an all-text header. A working owner lookup can coexist with a headline that counts the header as a service.

Can you trace each distinction to evidence? If a query returns nothing, check the scope, the indexed data and the way the relationship was recorded before concluding it's absent.

When a fact changes, update the explanation, the properties or edges that express it, and any affected examples together. Read the result as a document and run the query again. Both readers should get the same answer.
