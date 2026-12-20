---
description: Look up service owners in CSV and use rqlobject_edges to find which services an export needs to finish.
tags: [reference, services, ownership, dependencies, csv, rqlobject]
---

# Service catalog

In this fictional workspace, Support wants to know who owns Analytics. The on-call engineer wants to know whether an Analytics outage stops report exports.

## Who owns a service?

`docs/services.csv` has one row per service. The name matches the service name in the code. The team handles incidents for that service.

```csv
name,team
Renderer,report-team
Analytics,insights
```

```sql
SELECT team FROM csv('file:///docs/services.csv')
WHERE name = 'Analytics';
```

The answer is `insights`. Browse `file:///docs/services.csv => structure` and check that the index also shows two services under the columns `name` and `team`.

## What has to work for an export to finish?

Export needs Renderer to produce the file. It also records a download in Analytics, but it can return the file if that call fails.

The catalog gives each operation a page. Here is `docs/export.rqlobject`. The service implementations live in `src/Renderer.cs` and `src/Analytics.cs`.

```json
{
  "schemaVersion": 2,
  "document": {
    "kind": "catalog.operation",
    "headline": "Export a report as a PDF",
    "structure": "Download fails if Renderer is unavailable. An Analytics outage only affects download counts.\ncounts — why a successful export can be missing",
    "content": "Export returns the PDF that Renderer produces. If rendering fails, there is no file to return."
  },
  "nodes": [
    {
      "key": "counts",
      "kind": "catalog.detail",
      "headline": "Why a download may be missing from Analytics",
      "structure": "A failed count leaves the PDF available.",
      "content": "Export still returns the file if Analytics fails to record the download.\n\n@file:///src/Analytics.cs => structure"
    }
  ],
  "edges": [
    {
      "from": "$document",
      "kind": "REFERS_TO",
      "to": { "uri": "file:///src/Renderer.cs" },
      "properties": { "role": "requires", "why": "Produces the PDF" }
    },
    {
      "from": "$document",
      "kind": "REFERS_TO",
      "to": { "uri": "file:///src/Analytics.cs" },
      "properties": { "role": "uses", "why": "Counts downloads" }
    },
    {
      "from": "counts",
      "kind": "REFERS_TO",
      "to": { "uri": "file:///src/Analytics.cs" },
      "properties": { "role": "requires", "why": "Stores the download count" }
    }
  ]
}
```

Read `file:///docs/export.rqlobject#symbol=counts` to see the explanation alongside the structure of `Analytics.cs`. To find the required services, query the edges from the operation as a whole.

```sql
SELECT target_uri, properties->>'why' AS reason
FROM rqlobject_edges
WHERE document_uri = 'file:///docs/export.rqlobject'
  AND source_key = '$document'
  AND (properties->>'role') = 'requires';
```

Expect one row for `file:///src/Renderer.cs`. Try leaving out each filter in turn while keeping the document fixed.

| Which question did you ask? | Why does Analytics appear? |
|---|---|
| Drop `source_key`. What does any part of the operation require? | Counting the download requires Analytics. |
| Restore `source_key` and drop `role`. Which services does the operation mention directly? | Export calls Analytics even though it can deliver the file without it. |

The structure of `Analytics.cs` helps you locate the counting API. To verify that a failed count leaves the PDF available, check how Export handles the failure.

`role` and `why` are conventions of this catalog. Here `requires` means a failure prevents the operation from completing, and `uses` means it can still complete. A missing edge means the catalog makes no claim.

If export ever has to record every download before releasing the file, check the failure path. Update the `counts` node, the operation's structure and the Analytics edge together. The query should then return both services.
