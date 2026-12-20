---
description: Reference for the service catalog — how to query the service registry and its call graph in services.csv and service-calls.csv.
tags: [reference, services, catalog]
---

# Service Catalog

How to query the service registry. The facts live in `services.csv`; this document explains how to use them.

The split: a row of facts belongs in CSV, where it can be filtered, sorted, and fed to other tools. The prose that explains *how to read those rows* belongs here. When the registry grows to hundreds of services, the markdown does not grow with it—only the CSV does.

## The Companion Data

`services.csv` — one row per service, uniform columns, no nulls-by-convention:

```csv
name,team,tier,runtime,health_url,notes
auth,identity,1,go,/healthz,Issues and validates JWTs
billing,payments,1,dotnet,/health,Stripe webhooks land here
search,discovery,2,rust,/ready,Backed by the index; degrades to lexical
notifier,growth,3,node,/health,Fan-out email and push; best-effort
```

Relationships live in their own files, not as wide columns with blanks:

```csv
# service-calls.csv — caller,callee
auth,billing
search,auth
notifier,auth
```

## Column Meanings

| Column | Meaning |
|--------|---------|
| `tier` | Blast radius: 1 = platform down if this is down; 2 = degraded experience; 3 = best-effort |
| `health_url` | Path the load balancer probes; 200 = healthy |
| `notes` | One sentence of operational context — searchable, not structured |

## Quick Reference

| Need | Query |
|------|-------|
| All tier-1 services | `tier == 1` |
| Everything one team owns | `team == 'payments'` |
| Who calls `auth` | `service-calls.csv` where `callee == 'auth'` |
| Services that can degrade | grep `notes` for "degrades" |

## Why Two Formats

| Content | Lives in | Why |
|---------|----------|-----|
| Facts, tiers, health URLs, notes | `services.csv` | Filterable, sortable, machine-fed |
| Caller/callee edges | `service-calls.csv` | A relation is its own table, not a column |
| What tiers mean, how to query | this markdown | Explains the rows; doesn't scale with them |

This is the same shape as the glob-pattern reference shipped at `tools/glob-patterns.csv`—rows of patterns in CSV, the guidance for reading them in markdown beside it.

## Common Queries

```sql
-- Tier-1 services and their owning teams
SELECT name, team FROM 'services.csv' WHERE tier = 1;

-- Inbound callers of a service
SELECT caller FROM 'service-calls.csv' WHERE callee = 'auth';
```

## Gotchas

| Wrong | Right | Why |
|-------|-------|-----|
| One wide CSV with null `caller` columns | Separate `service-calls.csv` | Relations are tables, not sparse columns |
| Tier meanings only in someone's head | Column Meanings above | The CSV holds the value, not its meaning |
| Pasting all 200 rows into the doc | Link the CSV, query it | Enumerate finite sets; for large ones, teach the query |

## Maintenance

- New service → one row in `services.csv`, its edges in `service-calls.csv`, same change
- Retired service → delete the row and every edge that names it, same change
- Doubting a `notes` claim → verify against the service before trusting it

## Defaults

- Flat facts go in CSV; prose that explains them stays in markdown.
- Each relationship gets its own CSV—never a wide table padded with nulls.
- Enumerate while the set is small and stable; teach discovery once it isn't.
