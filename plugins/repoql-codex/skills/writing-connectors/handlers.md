---
description: What each connector handler is given, what it may do and how to write it — the import database and full SQL, fetch with its cursor, passes, watermarks, removal and rate limits, analyze, render and a file written again when a record it shows changes, the model through this.llm, settings, mapEvent with streams, webhooks and folders, functions, and how a call fails.
tags: [connectors, authoring, fetch, analyze, render, mapEvent, functions, import database, this.db, collections, records, changes, query, full sql, cursor, pass, full pass, watermark, removal, removeUnseen, touch, recordsVersion, rate limit, RateLimited, staged files, this.llm, decide, complete, model answers, settings, events, webhook, data_base64, stream, folder, failure, backoff, stuck]
---

# Handlers

A connector is up to three pipeline handlers over one database per import, plus `mapEvent` and functions, which run outside the pipeline. This page says what each one is given, what it may do, and the patterns that keep an import true. Every member is declared and documented in `repoql-connector.d.ts`, which `rql connector types` writes beside a connector.

The host runs one call at a time for an import, each in a fresh sandbox, and keeps nothing a call computed except what it committed to the database. A handler may be `async`, but every member of the class answers at once, so a handler awaits only what it computes itself.

## The import database

The database holds records. A record is a row of `kv`: a collection, a key, a JSON value and the record's own time.

- **A collection** is 1 to 64 of `a-z`, `0-9`, `_` and `-`. It belongs to the handler that first writes it, and another handler's write to it fails the call. So `fetch`'s collections hold what the source said, and `analyze`'s hold what follows from it.
- **A key** is 1 to 1,024 characters, usually the source's own id, such as `PAY-123`.
- **A value** is JSON of at most 16 KiB, unless the manifest's `maxValueBytes` raises the bound, to at most 128 KiB, which costs the import memory. Stage a larger body instead, and put its identifier in the value. A key or value holding half a character, a lone UTF-16 surrogate, is refused at its put: source text can hold one, so make it whole first with `text.replace(/\p{Cs}/gu, '�')`.
- **The time** is the record's own, such as its updated time. Retention ages a record by it, and `render` can give it to the record's file.

### Reads

Every handler but `mapEvent` reads, and so does a function. A function has every read but `changes`, which only `fetch`, `analyze` and `render` have.

| Member | Answers |
|--------|---------|
| `this.db.get<T>(collection, key)` | The value, or `undefined` when the key has no record. A record that holds `null` reads as `null` |
| `this.db.getMany<T>(collection, keys)` | `{ [key]: value }` for the keys that exist, for up to 10,000 keys |
| `this.db.list<T>(collection, { prefix?, after?, limit? })` | `{ rows, next? }`: a page of at most 1,000 rows in key order. Pass `next` as `after` for the next page |
| `this.db.changes<T>(collection, { since, until, after?, limit? })` | `{ changed, removed, next? }`: the rows that changed and the keys removed between two generations, in key order. A key is never in both |
| `this.db.query(sql, params?)` | The rows of any one statement, with parameters `$1`, `$2` and so on. See [full SQL](#full-sql). At most 10,000 rows and 16 MiB: page a larger answer with `LIMIT` and `WHERE key > $1` |

A row in `rows` and `changed` is `{ key, value, time }`. Reads see the call's own writes, except `changes`: the call's writes commit after every window it can ask for. Read a page's records together with `getMany` rather than one `get` each.

### Full SQL

A query is any one statement, run inside the call's one transaction, so what it writes commits with the call's cursor or not at all. `kv` reads as a view of its four columns, `collection`, `key`, `value` and `time`. A connector may keep tables of its own for what a query computes across records. Create them with `CREATE TABLE IF NOT EXISTS`. `changes` reports the changes of `kv` alone, so a `render` whose files show what your own tables hold needs a full render when they change.

DuckDB's own settings bound a query, set and locked when the database opens. It reaches no file, extension or network. Its memory spills into the import's own directory, up to the workspace quota. No setting can be changed. The host's tables are in the schema `repoql`. Leave them alone: the host checks every row it reads back, and one it can't trust resets the import to a full pass.

What ends the call, rather than the query:

- **A refused statement.** One that would begin, commit or end a transaction, attach or detach a database, `SET`, `RESET` or `USE` anything but a variable, run a bare `PRAGMA`, `EXPLAIN`, or reach `enable_logging`, is refused before it runs. So is text that DuckDB's parser reads as more than one statement.
- **A failure that aborts the transaction**, such as a failed cast, a broken constraint or running out of memory. Every write the call made rolls back.

A call holds about as many bytes as it writes until it commits, in memory and then in the import's temporary files, which at the default bounds is about 200 MiB of new values, or half that of changed ones, so one that runs out of memory should write less: return a cursor, and the next call starts with its memory free. Reads and puts can alternate without limit. DuckDB does hold tens of kilobytes until the commit for each `INSERT OR REPLACE`, `ON CONFLICT` or `MERGE` statement in your own tables, whatever its rows, so a call that writes one row per statement this way runs out after about 1,800. Write many rows with one statement, or use `DELETE` and `INSERT`.

A statement DuckDB can't bind, such as a misspelled column, only throws, and the call goes on if you catch it. `render` and functions read in a read-only transaction.

Three rules of DuckDB's SQL catch connector authors:

- **Give every query whose rows you use in order an `ORDER BY`.** Without one, DuckDB promises no order.
- **Parenthesize a JSON arrow after `AND` or `OR`.** DuckDB reads `collection = 'issues' AND value->>'a' = $1` as `(collection = 'issues' AND value)->>'a' = $1`. Write `(value->>'a') = $1`.
- **Never name a column `at` or `by`.** DuckDB reads each as a keyword wherever it follows a value, as in `SELECT x, at` or `json_object('by', by)`, and refuses the statement. Name it for what it holds, such as `said_at`. The same holds in a view under `sql/`.

### Writes

`fetch` and `analyze` write, each to its own collections.

| Member | Does |
|--------|------|
| `this.db.put<T>(collection, key, value, { time? })` | Keeps a record. A put of the value and time already kept changes nothing |
| `this.db.remove(collection, key)` | Removes a record |
| `this.db.touch(collection, keys)` | `fetch` only: records that this pass saw these keys, without reading them |

Writes go into the call's one transaction, every read of the call but `changes` sees them, and they commit with the call's cursor when it returns. A call that throws commits none of them.

A value is at most `maxValueBytes` of JSON, 16 KiB unless the manifest raises it. `utf8Size(value)`, which `repoql:connector` exports, is the bytes a value takes as `put` stores it, so a record can be cut to fit before it is put:

```ts
while (utf8Size(issue) > 16_384 && issue.comments.length > 0) issue.comments.pop();
```

### Staged files

A body too large for a row, or not text, is a staged file. In `fetch`, `this.http.request({ url, stage: true })` and `this.source.stage(path)`, for a file of a granted folder, return its identifier, `blob:sha256:<hex>`. A staged response arrives whole within the call, as a bytes response does, so it is at most 16 MiB. One answered with a status outside 2xx stages nothing and carries its body as bytes. Put the identifier anywhere in a record's value, and the staged file lives as long as some record names it. `this.blobs.read(blob, 'text' | 'json' | 'bytes')` reads one, and `render` publishes one with `this.files.promote(blob, path, { origin, time })`.

## fetch

`fetch` copies what changed at the source into the import's database.

| It is given | Meaning |
|-------------|---------|
| `cursor`, its one argument | What its last call returned. Absent on the first call of a pass |
| `this.pass.full` | `true` on every call of a full pass. `this.pass` is absent on a call that fetches only the keys events named |
| `this.keys` | The keys of records pushed events named, relative to the import's root, when this call is for them |

| It returns | Meaning |
|------------|---------|
| `cursor` | Call again with it. At most 16,384 characters |
| `wait` | Beside `cursor`: call again no sooner than this many whole seconds, 1 through 86,400 |
| `removeUnseen` | `true` on the last call of a full pass whose listing was whole: remove every record this pass did not see |

### A pass

A pass is a run of `fetch` calls, from a call with no cursor to a call that returns none. A pass is due every `fetchIntervalSeconds`, 15 minutes by default. A full pass is due every `fullFetchIntervalSeconds`, a day by default, and also when the import is new and after `recordsVersion` changes. `rql import` of a root already imported asks for a pass at once.

A full pass lists everything the source holds. Any other pass may bring only what changed. Read `this.pass.full` and do whichever it asks.

The simplest call reads one page and returns the next page's position. When `this.signal.aborted` reads `true`, a fifth of the call's five minutes is left: return a cursor that reads the current page again. A call that returns the cursor it was given, with no `wait`, and wrote nothing made no progress. Reading, touching or putting a record unchanged writes nothing. The host commits nothing for such a call and counts it as failed.

### What the source offers decides the strategy

Read the source's documentation for two things before any code: how it reports that a record changed, and how it reports that a record is gone.

| The source offers | A pass that is not full |
|-------------------|-------------------------|
| A filter or a token for "changed since" | Asks only for what changed since [the watermark](#a-watermark-that-cannot-skip-a-change) |
| A change marker on each record of the listing, such as an updated time | Reads the listing, and fetches a record's detail only when its marker moved from the one it keeps |
| A listing newest first, of records the source only adds | Reads pages until one holds a record it already keeps, which it learns by reading the page's keys with `getMany`. An edit or a deletion of an older record waits for the full pass |
| Events it pushes | Fetches the keys `mapEvent` names. Passes still run, to repair what the events missed |
| One whole listing and nothing else | Does what a full pass does, but removes nothing: the host keeps `removeUnseen` for a full pass. Declare `fullFetchIntervalSeconds` equal to `fetchIntervalSeconds`, so every scheduled pass is full, and a record the listing drops leaves within one interval |

Most sources have several listings: records, the people they mention, the labels their codes stand for. A pass is then a run of steps. Carry the step and the page in the cursor, such as `issues:3`.

### A watermark that cannot skip a change

A watermark is the point the last pass read up to. Keep it in a row of a collection of `fetch`'s own, such as `state/since`. Four rules keep it from losing a record.

1. **Take it from the source, never from your clock.** Keep a "changed since" token as it is. With a listing oldest change first, keep the newest updated time you read.
2. **Ask from the watermark inclusively.** A record stamped with the watermark's instant may have been written after you read. Reading it again costs a row of the listing and no write.
3. **Put the new watermark in the last call of the pass.** Carry it in the cursor until then. A watermark put by the first call is committed even when a later call fails, and the records that call would have read are then behind it for good.
4. **A full pass ignores it and sets it again.**

Two instants compare as text only when both are ISO 8601 in UTC with the same precision: `12:00:00Z` sorts after `12:00:00.5Z`. Compare them with `compareInstants`, which `repoql:connector` exports. It reads 0 to 9 digits of a fraction, `Z` or an offset, and a Date, and throws for anything else.

```ts
const newest = page.data.map(entry => entry.updated_at).reduce((kept, at) => compareInstants(at, kept) > 0 ? at : kept, since);
```

### Skip what has not changed by reading it

Before fetching a record's detail, read what you keep of it with `getMany` and compare the change marker. Reading a key by `get` or `getMany` in a pass tells the host the pass saw it, so a record skipped this way is never removed by omission. Use `touch` only for a record you skip without reading it.

```ts
const kept = this.db.getMany<Issue>('issues', page.data.map(entry => entry.id));
for (const entry of page.data)
  if (kept[entry.id]?.updated !== entry.updated_at)
    this.db.put<Issue>('issues', entry.id, this.issue(entry), { time: entry.updated_at });
```

In `fetch`, a row put under an earlier `recordsVersion` reads as absent, so this check fetches it again.

### Remove on the source's word, and only on it

| The source says | Do |
|-----------------|----|
| The record is deleted: a flag on it, an endpoint that lists deletions, an event | `this.db.remove` it, in any pass, as soon as it says so |
| Nothing: a whole listing simply leaves it out | Return `removeUnseen: true` on the last call of a full pass. The host removes every record of `fetch`'s collections that the pass neither put, touched nor read by key |

**A doubtful answer removes nothing.** On a status outside 200 through 299, a body with no list where a list belongs, or a page token that repeats, throw, and the call commits nothing. A broken response read as an empty list makes a full pass that saw nothing, and `removeUnseen` then removes everything. Check the shape of every listing before you trust it. `this.http.get` already throws on a status outside 2xx.

**A request carries no credential the code wrote.** The host attaches every credential the manifest's entry lists for the URL, so `this.http` is called with the URL and the source's own headers alone. A request that sets one of the entry's headers or query parameters is refused, and a response that echoes an attached value reaches the module as an error. When two keys are needed, list both under the entry's `auth` (see `manifest.md`), never one in code.

The host ignores `removeUnseen` on any call that is not the last of a full pass. A record seen only through `list`, `changes` or a query counts as unseen.

### Records a pushed event names

When `mapEvent` names records, `fetch` is called with their keys in `this.keys`, and with no `this.pass`. Fetch exactly those records, put each, and remove each the source says is gone. This call is not a pass, and moves no watermark. A call that cannot fetch every key returns a cursor, such as how many keys it has fetched, and the next call is given the same keys with that cursor.

### A SQLite database in the granted folder

A program that keeps its records in a SQLite database is read with `this.source.query(path, sql, params)`, which returns the rows of one SELECT as objects. Page by the table's key. The database must be in write-ahead-log mode, which most programs that write while they run use: one in rollback-journal mode is refused, because no copy of it can be proved to hold only committed rows.

```ts
let after = 0;
for (;;) {
  const page = this.source.query('app.db', 'SELECT seq, body FROM message WHERE session = ? AND seq > ? ORDER BY seq LIMIT 500', [session, after]);
  for (const row of page) this.db.put('messages', `${session}/${row.seq}`, { body: row.body });
  if (page.length < 500) break;
  after = page[page.length - 1].seq as number;
}
```

The host queries a private copy of the database and its write-ahead log. So rows the program has only just committed are read, nothing in the folder is written or locked, and the program is never made to wait. Every query of one call reads the same point in time, and the next call reads what was committed since. The copy is taken once a call, however many statements read it.

A statement only reads: a write, a transaction, `ATTACH`, an extension and a pragma that changes anything are refused. It returns at most 10,000 rows and 16 MiB of JSON, as `this.db.query` does, and the refusal past either says how to page. A parameter is `?` in order, or `?1` or `$1` by position. A BLOB arrives as a `Uint8Array`. An integer past 2^53 and text that is not UTF-8 are refused with the cast that reads them, such as `CAST(id AS TEXT)`. Read an unfamiliar schema with `SELECT name, sql FROM sqlite_schema`.

### A rate limit

When the source answers 429, `this.http.request` throws `RateLimited`, and every request after it throws the same, unsent, until the source's `Retry-After` has passed. Catch it when the call has written something worth keeping, and return `{ cursor, wait: error.retryAfterSeconds }` with a cursor that resumes where it stopped. A wait needs a cursor beside it, and the first call of a pass is given none, so name the first page with a cursor of your own, as `at` does here. A `RateLimited` that escapes fails the call: nothing it wrote commits, the failure counts toward the five that mark an import stuck, and no call runs before the `Retry-After` ends.

```ts
const at = cursor ?? 'first';   // the page this call reads: the cursor it was given, or the first page
try { page = this.http.get<Listing>(at === 'first' ? listing : listing + '?page=' + encodeURIComponent(at)); }
catch (error) { if (error instanceof RateLimited) return { cursor: at, wait: error.retryAfterSeconds }; throw error; }
```

A source that signals its limit another way gets no `RateLimited`: GitHub, for one, answers 403 with the header `x-ratelimit-remaining: 0` and the instant the limit resets in `x-ratelimit-reset`. Read the status and the headers yourself, and return the same `{ cursor, wait }`. Catch nothing else you don't mean to handle. `network.requestsPerMinute` in the manifest paces every request, so a connector needs no throttle of its own.

### When fetch keeps records differently

Raise `recordsVersion` in the manifest whenever a version keeps a record differently: a new field, a field read another way, a key in another form. The next pass is full, and in `fetch` a record kept under an older version reads as absent, so the change-marker check fetches it again. `analyze` and `render` read every row whatever its version, so the host holds `render` until the pass and a full `analyze` have finished. No render reads a record of the old shape, and `render` needs no defensive reads for one. Files keep showing the older records until that render.

A change to how a file reads needs no new `recordsVersion`. A new module owes a full render, and the host renders every file again from what the database holds. The same is true of a change to what `analyze` keeps: a new module owes a full `analyze`, and the full render waits for it.

### Count what a first pass costs

A suite has ten records and the source has forty thousand. Count the requests of a first full pass: the listing pages, plus one for each record when the listing does not carry the body. Ten thousand records at one request each, at 60 requests a minute, is nearly three hours. Files appear while the pass reads, because `render` follows each `fetch` call that changed something. When the time is too long, read less: an endpoint that returns bodies in the listing, or a scope bounded to what the questions need. State the scope in the readme.

## analyze

`analyze` decides what can only be decided once all the data is present: a total across records, a ranking, a duplicate, a model's judgment of a record. It never calls the source, and runs only once fetching has settled, so it sees the whole corpus. It is given `changes`, `{ full, since, until }`, and its `cursor`, and returns `cursor` and `wait` as `fetch` does.

Walk what changed with `changes`, put what you decide in a collection of `analyze`'s own, keyed as the record it is about, and remove it when its record goes. A total, a ranking or a duplicate needs no model: one `query` reads it across every record. A model's judgment is asked one record at a time:

```ts
async analyze(changes: Changes, cursor?: string): Promise<AnalyzeResult> {
  const page = this.db.changes<Issue>('issues', { since: changes.since, until: changes.until, after: cursor });
  for (const row of page.changed) {
    const decision = this.llm.decide({ state: { title: row.value.title }, questions: QUESTIONS });
    const answer = decision?.answers.customer_facing;
    if (answer?.type === 'noul') this.db.put('facts', row.key, { customer_facing: answer.noul });
  }
  for (const key of page.removed) this.db.remove('facts', key);
  return page.next ? { cursor: page.next } : {};
}
```

A new version or a settings change owes a full analyze, which is given `full: true` and `since` 0. `render` follows whatever `analyze` changed, so a record's file is written again with its answers.

### A parent's summary

`analyze` stores each parent's bounded summary, computed with SQL over the children: `GROUP BY` counts, sums and the latest time. It stores no list of keys that grows with the data, because a value has a fixed limit and every child's change would rewrite the list. Each child's record names its parent, and a view answers the full list. [representation.md](representation.md#where-each-fact-lives) says where each fact lives.

```ts
const parents = this.db.query(
  `SELECT value->>'reporter' AS reporter, count(*) AS issues_total, max(value->>'updated') AS latest
   FROM kv WHERE collection = 'issues' AND (value->>'reporter') IS NOT NULL GROUP BY 1 ORDER BY 1`);
for (const parent of parents)
  this.db.put('reporters', String(parent.reporter), { issues_total: parent.issues_total, latest: parent.latest });
const emptied = this.db.query(
  `SELECT key FROM kv WHERE collection = 'reporters' AND key NOT IN
     (SELECT value->>'reporter' FROM kv WHERE collection = 'issues' AND (value->>'reporter') IS NOT NULL)`);
for (const parent of emptied) this.db.remove('reporters', String(parent.key));
```

Recompute every parent, not only the parents of what changed: a child that moved has left a parent no changed row names. A `put` of what is already kept changes nothing, so `render` rewrites only the parents whose summary moved, and each of those writes has a fixed size. Page past 10,000 parents with `LIMIT` and a `HAVING` on the last parent read.

## The model: this.llm

`this.llm.decide(request)` and `this.llm.complete(request)` ask the model from `fetch`, `analyze` and `render`. The manifest declares `inference: true`, and the operator grants it with `--allow-inference`.

- **The host keeps every answer.** It records each one by its request, the moment it arrives: the questions and the state they were asked about, or the whole prompt. The same request is answered from the record at no cost, even after a call fails, so a handler that asks the model needs no bookkeeping of its own.
- **`undefined` means not yet.** The model is unavailable or rate limited, or the import's daily limit is spent. Skip the record and carry on. The host then owes the asking handler a full run in which only the unanswered requests reach the model: when the model service said to ask again, an hour later when it named no time, or after the next UTC midnight for a spent limit.
- **Each import may have 100,000 answers a UTC day.** Completions and decisions count together, a recorded answer counts nothing, and the host keeps the count outside the import database, so deleting `answers` takes none of it back. A connector whose first run asks more declares `inferenceRequestsPerDay` in its manifest, up to 10,000,000, and the operator grants it at install. `rql import list` shows the day's answered and owed requests, and once the limit is spent, when it resets and the command that raises it.
- **Ask about what the answer depends on, and no more.** A question about the title is not asked again when a comment arrives, because its request is the same.
- **A connector without the grant gets `undefined`, with nothing recorded.** So does a host with no model service.

Functions and `mapEvent` have no `this.llm`.

## render

`render` turns the import's records into the files RepoQL indexes. It is one call: it is given `changes`, `{ full, since, until, keys? }`, and returns nothing. A render that returns any value fails.

### The loop

```ts
async render({ since, until }: Changes): Promise<void> {
  let after: string | undefined;
  do {
    const page = this.db.changes<Issue>('issues', { since, until, after });
    for (const row of page.changed) {
      const path = `issues/${row.key}.md`;
      try { this.files.write(path, this.markdown(row.value), { origin: row.value.url, time: row.time }); }
      catch (error) { this.files.fail(path, String(error)); }
    }
    for (const key of page.removed) this.files.remove(`issues/${key}.md`);
    after = page.next;
  } while (after);
}
```

No other handler runs during a render, so it renders one consistent state, and the host publishes its files together when it returns. When an import is too large for one call, the host splits the render by key range and publishes every slice's files together. `this.db.list` and `this.db.changes` show each slice only its own keys, so a render that reads through them needs no change. A query sees every row, so a render that queries reads its slice's bounds from `changes.keys`, `{ after?, through? }`, each a `{ collection, key }`, present only when the render is split.

### An object per core entity

Write each core entity as an RQL object, not as Markdown. `rqlObject(kind, headline)` starts a version-two object. Use `withTags` for search terms and `withReference(url, { fact })` to name the role of a reference. Each `with…` call returns a new builder with one more thing set. `this.files.write` takes the object once `withStructure` has given it a structure, and writes it to a path that ends in `.rqlobject`:

```ts
const page = this.db.changes<IncidentRow>('incidents', { since, until });
for (const row of page.changed) {
  const path = `incidents/${row.key}.rqlobject`;
  const incident = rqlObject('incident', `${row.key} — ${row.value.title}`)
    .withContent(row.value.summary)
    .withProperties({ status: row.value.status, severity: row.value.severity })
    .withStructure(`${row.value.status} · ${row.value.severity} · commander ${row.value.commander}`);
  try { this.files.write(path, incident, { origin: row.value.url, time: row.time }); }
  catch (error) { this.files.fail(path, String(error)); }
}
```

The host checks the object at the write, by the same rules the parser indexes it with. It throws for an invalid one, naming the path and the JSON path, so the loop's `this.files.fail` keeps the last good version. `representation.md` has the whole builder: parts as nodes, references to other records and to the import's own files, judgments as annotations, keys, outside text, and the warnings a render reports.

### Each file

- **A path** is relative to the import's root, with forward slashes, such as `issues/PAY-1.md`.
- **`origin`** is the link back to the record at the source. Give it on every file.
- **`time`** is the record's own time.
- **The same records always write the same bytes.** `this.clock.now()` in `render` is the time of the newest change it renders, never the wall clock. Write lists in a stable order. The Test Kit renders twice and fails a render that writes different bytes. A file whose bytes, origin and time are unchanged is left alone and not indexed again.
- **Removing a file that is not there removes nothing, and is no error**, so a render may remove every path a removed record could have written.
- **One record that cannot be rendered stops nothing.** Call `this.files.fail(path, reason)`. The file's previous version stays published, and status lists the path and the reason. An exception that escapes fails the whole call.
- **Memory is stated from `render`.** `this.concepts.set` and `this.vocabulary.set` with the values they already have change nothing, so state them on every run, and remove what is no longer stated.

### A full render

A full render is given `since` 0 and `full: true`, so `changes` lists every record and the loop above renders everything. When it publishes, the host removes every file the call did not write. The host runs one after a new version, after a settings change, and after a full pass in a new database. It removes nothing until a full pass has completed in the import's database.

### A file that shows other records

A file shows more than its own record: the name of the person who reported it, the label of its status, the model's answer about it. When one of those changes, the file is stale although its own record did not change, and `changes` on its own collection does not list it. `render` must find it.

For each collection whose records a file shows, walk that collection's `changes` too, and write again the files that show a changed or removed record. Find them with one query:

```ts
const people = this.db.changes<Person>('people', { since, until, after });
const keys = [...people.changed.map(row => row.key), ...people.removed];
// Every issue whose reporter, assignee or a comment's author is one of those people.
const showing = this.db.query(
  `SELECT key FROM kv WHERE collection = 'issues' AND list_has_any($1::JSON::VARCHAR[],
     list_concat([value->>'reporter', value->>'assignee'], json_extract_string(value, '$.comments[*].author')))`,
  [keys]);
```

An array parameter arrives as JSON text, so decode it as JSON before casting it to a list, as `$1::JSON::VARCHAR[]` does. A direct `$1::VARCHAR[]` drops the backslash of every JSON escape but `\"` and `\\`, so a key such as `José` would never match. The query must name every place a file shows the other record, so give the suite a generation that renames a person shown in each place. When the import is small, writing every file of the dependent collection again is simpler: the host leaves alone each file whose bytes come out the same.

### A file about the whole import

An overview with counts is written on every render, and the host leaves it alone when its bytes are the same. `render` runs before the first full pass has completed, so give such a file a form for "still arriving". `fetch` knows when a full pass ends: put the time it began in a row of its own on that pass's last call, and read that row in `render`.

## Settings

`this.settings.get(name)` reads a setting the manifest declares, as text, or `undefined` when it has neither a stated value nor a default. `fetch`, `analyze`, `render` and functions read settings; `mapEvent` and `parse` don't. A settings change owes a full analyze, when the connector has one, and a full render, never a fetch. So a setting that changes what `fetch` asks the source for, such as a project key, takes effect at the next pass: key the watermark by the setting's value, so a new value is read whole, and have `render` show only the records the current value selects.

## parse: which imports a connector serves

`static parse(uri)` turns an import's URI into its root and target, and `parse` must be named in the manifest's `calls`. It is given `{ scheme, authority, path, query }` and returns `{ root, target?, partition?, title? }`. Throw `InvalidImport` with what a valid URI looks like when it is not one. `fetch`, `analyze`, `render` and an import's function read the result as `this.import`: `this.import.root` and `this.import.target`. `mapEvent` and `openEvents` are given no import: each reads only `this.partition`, the partition the event arrived for or the stream is dialled for, which is `undefined` for a connector that is not partitioned.

```ts
static parse(uri: ImportUri): ImportTarget {
  if (!/^[a-z0-9-]+$/.test(uri.authority) || uri.path.length > 0)
    throw new InvalidImport('An import names one account, such as tracker://acme.');
  return { root: `tracker://${uri.authority}/`, target: { account: uri.authority } };
}
```

## Events: mapEvent

A source that pushes changes keeps an import fresh between passes. The host owns every transport, and hands each event to `mapEvent`, which names the records to fetch. A key is the record's URI under the import's root, such as `tracker://acme/PAY-123`, and `fetch` is then given `PAY-123` in `this.keys`. A URI under no import is dropped. `mapEvent` may also return `pass: true` to ask for a pass of every import the event's partition serves, `reply` to answer the sender, and `reconnect: true` to dial a stream again.

| Transport | The manifest declares | The event `mapEvent` is given |
|-----------|----------------------|-------------------------------|
| A webhook | `events: { webhook: { signature?, headers? } }` and `mapEvent` in `calls` | A request whose body is not a CloudEvent is wrapped as type `ai.repoql.webhook`, with the body, byte for byte, in `data_base64`, and the declared headers in `repoqlheaders`, a JSON object as text |
| A stream | `events: { stream: true }`, with `openEvents` and `mapEvent` in `calls` | Each frame of the socket that `openEvents()` names with `{ url, headers? }` |
| A granted folder | `source.roots`, with `mapEvent` in `calls` | Type `ai.repoql.folder`, whose `subject` is the changed path under the folder, once the folder has been quiet for a second, or once ten seconds have passed since the first change waiting, so a file written without pause is still mapped. More than 1,000 changed paths ask for a pass instead |

A stream frame arrives as type `ai.repoql.stream`, with the frame's text, as a string, in `data`: parse it with `JSON.parse(event.data)`.

`openEvents()` runs at every connect and reconnect, and returns the `wss://` URL to dial, on an origin a network entry allows, with any headers beside the credential the host attaches to the handshake. It may reach the network entries through `this.http`, and nothing else: no database, settings or model. So a source that hands out a single-use URL is asked here. Slack's Socket Mode is one: `openEvents` POSTs to `apps.connections.open`, whose own network entry declares the app-level token, and returns the URL it answers. `help:///connectors/samples/slack/` is that connector.

A webhook's JSON body is base64 text. Decode it like this:

```ts
mapEvent(event: CloudEvent): EventOutcome {
  const bytes: Uint8Array = (Uint8Array as unknown as { fromBase64(text: string): Uint8Array }).fromBase64(String(event.data_base64));
  let binary = '';
  for (const byte of bytes) binary += String.fromCharCode(byte);
  const body = JSON.parse(decodeURIComponent(escape(binary))) as { changed?: string[] };
  return { keys: (body.changed ?? []).map(key => `tracker://${this.partition}/${key}`), reply: { ok: true } };
}
```

`mapEvent` sees the event alone, under five seconds: no database, network, model or settings. It names keys under the root of the import the event is for, and finds that root one of two ways:

- **A partitioned connector** (`partitioned: true`) has a webhook URL for each partition, and `mapEvent` reads the partition the request arrived for as `this.partition`. A partition is the import URI's authority, `acme` for `tracker://acme`, unless `parse` names another. So `tracker://${this.partition}/${key}` is the key's URI, as above.
- **A connector that is not partitioned** has one webhook URL for every import. It reads the import from the body, when the source names its account there, or returns `pass: true`, which asks every import for a pass.

A wrapped webhook event's `source` is `/connectors/<scheme>/webhook` and names no import. When the source signs its requests in a way the manifest cannot declare, such as a signature over a timestamp and the body together, declare no signature: the URL's path secret alone authenticates a request. Then keep nothing the body carries. Name keys only, and let `fetch` read each record from the source, so a forged request costs a read and changes nothing. Lost events cost freshness until the next pass, never correctness, so passes still run.

### When the sender is answered

A stream frame is acknowledged only after `mapEvent` has mapped it and its keys, or a pass request covering them, are committed. The acknowledgement is the one the manifest declares in `events.ack`. If `mapEvent` returns a `reply`, the reply is sent in place of that declared acknowledgement. If mapping or storing fails, nothing is acknowledged: the frame is dropped and covered by a pass request, or the socket is dropped and the reconnect asks for a pass.

A webhook works the same way: the host answers the request only once the event is stored, with `mapEvent`'s `reply` when it returns one. A 503 leaves the delivery retryable, so the sender delivers it again.

A webhook reaches the host through the uplink gateway, at the URL `rql connector webhook <scheme>` prints, with `--for <import URI>` for a partitioned connector. The operator grants it with `--allow-webhook` and the flags that say how a request is verified, such as `--allow-webhook hmac-sha256 --webhook-secret HOOK_KEY --webhook-header X-Hub-Signature-256 --webhook-prefix sha256=`, grants each header the manifest's `headers` lists with `--webhook-forward`, such as `--webhook-forward x-github-event`, and grants the signing secret itself with `--allow-secret HOOK_KEY`.

## Functions

A function answers a query live, outside the pipeline. The manifest declares it under `functions`, names `invoke` in `calls`, and the class has a method of the same name. In SQL it is `<scheme>_<name>`, with each hyphen of the scheme written as an underscore.

- **A scalar function's method** takes up to its `batch` of argument rows at once, each an array of the declared parameters, and returns one answer for each, in the same order. So it can ask the source for all of them in one request. Within one statement, each distinct argument is usually asked once: the host keeps the statement's answers up to 64 MiB of arguments and answers, and past that bound a repeated argument may be asked again. Write the method so asking twice is harmless.
- **A table function's method** takes one call's arguments and returns an array of row objects whose members are the declared columns.
- **An import's function** takes the import's URI first in SQL, as every function of a partitioned connector does, and one that declares `import: true`. The method reads that import as `this.import` and its database through `this.db`. The URI is not among the method's arguments.

```ts
issue_status(rows: [string][]): (string | null)[] {
  const found = this.db.getMany<Issue>('issues', rows.map(([key]) => key));
  return rows.map(([key]) => found[key] === undefined ? null : found[key].title);
}
```

Called as `tracker_issue_status('tracker://acme/', 'PAY-1')`, with the grant `--allow-functions`. A function reaches the network entries the manifest declares, reads the database read-only, and has 30 seconds and no `this.llm`.

On a host that serves an uplink, every function fails when called, from SQL or from `execute`, until the host's owner turns functions on there: `rql config set uplink.connector_functions true --scope user`. The failure names that command, and the connector is asked nothing.

## When a call fails

A call that throws, breaks the contract, runs out of its five minutes, or makes no progress commits nothing but the failure: the count, the step, the instant and the message. The import is owed again after a backoff of one minute, doubling to an hour, and never before a source's `Retry-After`. After five failures in a row, `rql import list` shows the import stuck, with the step and the last message. A call that commits resets the count. Failures stop the whole pipeline, never part of it, and published files stay as they were. Once you have mended what failed, `rql import <root>` ends the backoff and starts a pass at once.

`console.log`, `console.warn` and `console.error` write lines the host logs with a failed call. `rql connector test` prints them under each call, as `console.log: <line>`, and its `--json` report holds them in each call's `console` member, with their levels.

## A module in another language

A module built from another language imports the host module `repoql_connector` and exports `repoql_connector_call`, as the TypeScript wrapper does. The TypeScript class is the documented path. A module of an earlier connector contract is refused at install, naming the import or export it lacks.
