---
description: How a connector represents its records for the tools that read them — an RQL object per core entity, built with rqlObject, with its parts as nodes, its links as references and its judgments as annotations, where each fact lives so that nothing grows with the data, Markdown, CSV and JSON for bulk, links by canonical address, memory as terms and concepts, views and macros under sql/, and functions for what is live.
tags: [connectors, representation, files, rqlobject, rqlObject, builder, nodes, annotations, relationships, references, growing list, one to many, limits, structure, key, markdown, csv, parquet, writeParquet, parquet_data, json, frontmatter, facts, headline, origin, kind, media type, links, canonical address, join, memory, concepts, vocabulary, terms, views, macros, sql, connector_sql, functions, overview, warnings]
---

# Representation

Choose a representation by how someone will reach for the thing, never by how the source stores it.

| Someone reaches for it | Represent it as | For example |
|------------------------|-----------------|-------------|
| By meaning, as a thing in its own right | An RQL object, one per core entity | An incident, a customer, a service |
| As a part, once inside the record | A node of the object | An incident's action, a timeline entry, a cause |
| By a value, to filter, count or sum | A property of the object or node, already worked out | `status: 'open'`, a customer's margin |
| As something the connector judged | An annotation on the object or node, with a rule | An overdue action, a stale incident |
| By following a reference | A reference, to the other record's canonical address | The pull request an incident names |
| In bulk: prose, a table, a raw document | A Markdown, CSV or JSON file the object refers to | A postmortem, a timeline, an API payload |
| To orient, before knowing what to ask | An overview or index file in Markdown | `overview.md`: what is open now |
| Through SQL | A view or macro under `sql/` | One row per incident |
| As it is now, or in detail the import doesn't hold | A function | A ticket's status this minute |

## The default: an object per core entity

Write each core entity of the source as an RQL object: its parts as nodes, its relationships as references, and its judgments as annotations. Link it to Markdown, CSV and JSON files for what reads best as prose, a table or a document. Keep overview and index files in Markdown.

An object is the only way to reach RepoQL's whole surface. Its kind is a type every tool can filter on. Its nodes are addressable, by `#symbol=<key>`. Its references are graph edges. Its annotations are judgments a view selects by rule, shown on the record itself. A Markdown file reaches none of these: a judgment in it is one more sentence, and a relationship is a link nobody can query.

| Format | Suits | Written with |
|--------|-------|--------------|
| RQL object, `.rqlobject` | A core entity: its state, its parts, its relationships, its judgments | `rqlObject(kind, headline)` |
| Markdown, `.md` | Prose a person reads whole: a postmortem, a thread, a runbook. An overview or index | Text, with `markdown` for outside text |
| Parquet, `.parquet` | Large tables and raw logs read by SQL | Typed columns, Zstandard compression, no searchable body |
| CSV, `.csv` | Rows a reader scans or sums: a timeline, a ledger | Text, one header row |
| JSON, `.json` | A document whose shape is the point: an API payload, a configuration | `JSON.stringify` |

`help:///formats/rqlobject.md` has the object format itself.

### Where each fact lives

No record or object holds a collection that grows with the data. An object holds at most 2 MiB, 4,096 nodes, 8,192 relationships and 1,024 file references, and a record's value at most `maxValueBytes`. Those limits bound one entity's own size, so a list that grows with the source has to live elsewhere, however the source returns it.

| The fact | Lives on | Example |
|----------|----------|---------|
| A relationship | The side the source defines it on, as a reference, unless that makes a list grow with the data. Then the other side holds it | A pull request refers to the issue it closes. A pull request refers to `people/monalisa.rqlobject`, because a person's list of pull requests grows |
| A relationship where both sides can grow | Its own object, which refers to both | A membership refers to its person and its organization |
| A part that belongs to one entity and is bounded by that entity | The entity, as nodes | A pull request's reviews; an incident's next action |
| A part of one entity that grows without bound | Its own object, which refers to the entity | A session's turns |
| What a parent is, and how much of everything it has | The parent, as properties: counts, sums, the latest time | `pulls_open: 7`, `members_total: 1001` |
| The full list of a parent's children | Nowhere stored. [A view](#views) or a references read answers it | `github_pulls_by_author('monalisa')` |

A reference is the same edge whichever end states it, so link in the direction the source defines and let only growth change that. A pull request states the issues it closes. It also states its author, although a source may list a person's pull requests, because that list grows:

```ts
const pull = rqlObject('pull', `#${row.number} — ${row.title}`)
  .withProperties({ state: row.state, author: row.author })
  .withChildNodes(row.reviews, (node, review) => node
    .withKey(key(review.id)).withKind('review').withHeadline(`${review.author} — ${review.state}`))
  .withReferences(row.closes)
  .withFileReference(`people/${key(row.author)}.rqlobject`);
```

The person's object then holds only what describes the person and the summary `analyze` stored for it: see [a parent's summary](handlers.md#a-parents-summary).

Nothing checks a list in advance. A list you judged bounded that was not fails its write or its `put`, and the error names what grew, how large it got and the limit. Move the link to the other side, as a reference there.

### Building an object

`rqlObject(kind, headline)` starts an object, and each `with…` call returns a new builder with one more thing set. A builder never changes, as `Array.prototype.with` does not, so one base can be specialised twice. `this.files.write` takes the finished object and writes its JSON.

```ts
const incident = rqlObject('incident', `${row.id} — ${row.title}`)
  .withContent(row.summary)
  .withProperties({ status: row.status, severity: row.severity, opened: row.opened })
  .withChildNodes(row.actions, (node, action) => node
    .withKey(key(action.id)).withKind('action').withHeadline(action.text)
    .withProperties({ owner: action.owner, due: action.due }))
  .withReferences(row.links)
  .withFileReference(`incidents/${row.id}/timeline.csv`);
this.files.write(`incidents/${row.id}.rqlobject`, incident.withStructure(structureOf(row)), { origin: row.url, time: row.updated });
this.files.write(`incidents/${row.id}/timeline.csv`, timelineCsv(row));
```

| Method | Sets |
|--------|------|
| `withHeadline(text)` | The one line a reader and every search result see first, written as text: write a source's title as it is |
| `withStructure(text)` | What search matches the object on: see below |
| `withSummary(text)` | A short summary |
| `withContent(text)` | Outside text, such as a source's description, written as data |
| `withMarkdown(markdown)` | The connector's own Markdown, written as it is |
| `withTags(tags)` | Search tags, exposed as a typed column |
| `withProperties(object)` | Facts a view reads; each call merges over the last |
| `withKind(kind)`, `withKey(key)` | A node's kind and key; `withKind` also renames an object's kind |
| `withChildNode(key, kind, headline, build?)` | A part; `build` receives the node and returns it built on |
| `withChildNodes(items, build)` | A part for each item; `build(node, item)` returns the node with its key, kind and headline |
| `withReference(url, options?)`, `withReferences(urls, options?)` | `REFERS_TO` another record, by its address through `canonicalAddress` |
| `withFileReference(path, options?)` | `REFERS_TO` a file this import writes, by its path |
| `withRelationship(kind, target, options?)` | `REFERS_TO`, `CALLS`, `EXTENDS`, `IMPLEMENTS` or `IMPORTS`, to a node's key, an address, or `{ file: path }` |
| `withAnnotation(severity, message, { rule, kind, targetUri, details })` | A judgment on the object, a node, or the file or line named by `targetUri` |

The reference options accept `fact` for the role of a link and `properties` for additional edge data. Every property name is available for authored data.

A node has the same methods, so a part can have parts. `withChildNode`'s `build` keeps the chain on the parent:

```ts
const told = incident.withChildNode('timeline', 'timeline', `${row.timeline.length} entries, first to last`, timeline =>
  timeline.withChildNodes(row.timeline, (node, entry) => node
    .withKey(key(entry.id)).withKind('event').withHeadline(`${entry.at} — ${entry.kind}`).withContent(entry.text)));
```

A connector that already holds its record as an object starts from it: `rqlObject({ kind, headline, structure, tags, properties, nodes })`. Each node is `{ key, kind, headline }` with its own optional members, and nests its parts in its own `nodes`.

### Structure, written last

`withStructure` is what search matches an object on, and what a search result or `=> structure` shows in place of its content. Write the record's state and key facts in a few short lines, in the words someone would search with, and name the nodes worth fetching by key. It usually comes last, once the parts it names exist.

An object without a structure is not written. The types refuse it: `files.write` takes only an object that `withStructure` returned, and the type check says to add `.withStructure(…)`. The host refuses it too, for a connector written in plain JavaScript. A node's structure is optional.

```ts
const structureOf = (row: IncidentRow): string => [
  `${row.status} · ${row.severity} · commander ${row.commander}`,
  `next: ${row.actions[0]?.text ?? 'none recorded'}`,
  ...row.actions.map(action => `action ${key(action.id)} — ${action.text}`),
].join('\n');
```

### Kinds and keys

Write a kind in the readers' words, without the connector's name: `incident`, and `action` for a node. RepoQL files every kind under the connector that wrote it, so `incident` becomes `<scheme>.incident` in the file's media type and in `rqlobject_documents.kind`, and a node's `action` becomes `<scheme>.action`. A kind that already starts with the connector's name is refused, since it would name the connector twice. The name comes from the import the file is in, so no other connector, and no hand-written file, can write your kinds.

A node key is 1 to 128 ASCII letters, digits, `_` or `-`, unique in its object. `key(text)` makes one from any identifier: a key that is already valid comes back unchanged, and anything else becomes a slug and a short hash, so two identifiers never share a key.

### Outside text

An object's readable document is Markdown: each headline is a heading, and each body follows as written. A line of outside text could therefore start a heading, and an `@` in it would make `read` assemble another file into yours. `withContent` writes its text as data, escaped as `markdown.text` escapes it. `withMarkdown` writes the connector's own Markdown as it is, so pass any outside text inside it through `markdown`.

### Judgments as annotations

What the connector concludes about a record is an annotation, on the object or on the node it concerns. Give each a `rule`, prefixed with the connector's name, so a view selects every judgment of one kind.

```ts
const judged = row.actions.some(action => overdue(action, asOf))
  ? told.withAnnotation('warning', `An action is overdue as of ${asOf}`, { rule: 'incidents.overdue-action' })
  : told;
```

### Errors and warnings when the render publishes

The host judges every object a render publishes by the parser's own rules, whether `files.write`, `files.promote` or a rename wrote it. An invalid object is not published: its previous version stays, the Test Kit fails the generation, and the import's status lists it. The report names the path and the JSON path, such as `incidents/INC-42.rqlobject: $.nodes[3].key: Use 1–128 ASCII letters…`. It refuses:

- a missing or blank structure;
- what the parser refuses: a missing or unsupported `schemaVersion`, a blank or multi-line headline, a node without a key, kind or headline, an invalid or duplicate key, an unknown field, a parent that does not exist, containment that cycles, a relationship to a key that does not exist, and a limit passed, such as 4,096 nodes;
- a kind that starts with the connector's own name.

What is valid but obviously wrong is written, and listed as a warning for its path: the Test Kit's report shows each on a `warn` line, and a suite states the ones it expects in `expect.warnings`. The warnings are:

- an object with no content, no nodes and no properties;
- a node whose headline only repeats its kind or key;
- a reference that is not an `http` or `https` address, or not in the form `canonicalAddress` gives;
- an annotation with no `rule`;
- a `withFileReference` to a file the import does not hold once the render publishes. A render can run before `analyze` has made the rows behind such a file, so refer to a file `analyze` feeds only once its row exists.

## Files

`explore` ranks files by their headline, structure and text, then points inside the top ones. So a record someone finds by meaning is a file, and a part of it someone wants alone can be a heading inside it, as long as the file ranks for the questions the part answers.

- **Lead with what a reader asks about.** The first heading is the record's title, in the readers' words. The lines under it say its state and its key facts.
- **An RQL object** is the default for a core entity: see [the default](#the-default-an-object-per-core-entity).
- **Markdown with frontmatter** suits prose that reads as one document, and the overview. Its headings are addressable sections, and its frontmatter facts are queryable: a view reads `json_extract_string(properties, '$.frontmatter.status')` from the file's node.
- **Give each kind its own folder**, such as `issues/` and `people/`, so a concept, a term or a query can name that kind's files.
- **Give every file `origin` and `time`.** The origin is the web address a person opens for the record, and what other connectors link to. A record with no such address, and a file about the whole import, has none: leave it out rather than invent one.
- **Write an overview**, such as `overview.md`, that says what the import holds and how complete it is, with a form for before the first full pass completes.
- **Name every way in, in the overview.** A reader takes the first way it is shown and seldom looks for another: an overview that ends each section with a query sends every reader to SQL, and one that lists only folders hides the views. Name the folders worth searching by meaning, with what each holds. Say how one part of a record is addressed, such as `incidents/INC-7.rqlobject#symbol=timeline`. Name each view and macro with the question it answers, and say where its page is: the host writes one for each from its description, at `help:///schema/views/<name>.md` for a view and `help:///schema/functions/table/<name>.md` for a table macro, with each underscore of the name written as a hyphen.

### Publishing a table

A build with a hundred thousand log lines might have just one error worth finding by meaning. Put the error and the build identity on the build object. Give it the address of the table so a reader can recover the lines around that error.

```ts
const columns = { line: 'bigint', message: 'varchar', elapsed: 'double', failed: 'boolean' } as const;
this.files.writeParquet('logs/42.parquet', columns, [
  [1, 'Build started', null, false],
  [2, 'Could not open the cache', 0.125, true],
], { time: build.finished });
```

In `render`, give `files.writeParquet` a workspace path ending in `.parquet`, a column map, rows in `Object.entries(columns)` order and optional `origin` and `time`. The four types above take safe integer numbers, strings, finite numbers and booleans respectively. Every column accepts explicit `null`. An empty row array still writes the schema. Use `varchar` for an identifier outside JavaScript's safe integer range.

Choose 1 to 256 names, unique ignoring case. `_source_file` and `filename` are reserved. Each row must supply every cell. Split the table before one million cells or 64 MiB of encoded input or output per file. Leave room in the sandbox for both your rows and their JSON representation. The ordinary workspace limits and publish rules apply.

Pass a RepoQL URI to `parquet_data` (see `help:///schema/functions/table/parquet-data.md`). The reader adds `_source_file` so you can trace a row across files. In `sql/log.sql`, derive the URI from the argument so registration can succeed before the first render.

```sql
macro (build_id) table
SELECT line, message, elapsed, failed, _source_file
FROM parquet_data('builds://team/logs/' || CAST(build_id AS VARCHAR) || '.parquet')
ORDER BY line
```

Use `{"exists": true}` in `expect.paths` to check publication of a binary file. Suite views have external reads disabled. To check types and values independently, export a fixture workspace with `--workspace-out` and read the published file with DuckDB.

### Text from the source

Text a source holds is data, never the file's own structure. An RQL object takes it through `withContent`; a Markdown file takes it through these helpers. A line of a message could otherwise start a heading that takes a section's anchor, a list, a fence or frontmatter, and an `@` reference in it would make `read` assemble another file into yours. Write every piece of it through `markdown`, which `repoql:connector` exports:

| Member | Writes |
|--------|--------|
| `markdown.text(value)` | Lines as paragraphs. Put a blank line before and after them |
| `markdown.quote(value)` | Lines as a blockquote. End it with a blank line |
| `markdown.inline(value)` | One line, for a heading, a list item or a table cell |
| `markdown.link(label, url)` | A link, or the words alone when `url` is not `http` or `https` |

Each one turns every line ending a source may write into `\n`, escapes any mark that would open a block, escapes HTML, table pipes and backticks, so no code span is made of a source's text, and doubles each `@` that could start a reference, which `read` shows as one `@`. `link` also percent-encodes what could end its address or break a table.

```ts
const page = (issue: Issue, body: string): string =>
  `# ${markdown.inline(issue.title)}\n\nReported by ${markdown.link(issue.reporter, issue.url)}.\n\n${markdown.quote(body)}\n`;
```

A connector may be stricter, such as one that redacts secrets first. It applies that before `markdown`.

## Facts

State each fact once, on the record it describes, already worked out:

- a ticket's status sits on the ticket;
- a person's email sits on the person, and on no other file;
- a customer's margin is computed on the customer, not left as revenue and cost to subtract.

Times are UTC instants, such as `2026-03-01T09:30:00Z`. The host reads frontmatter this way today: a Markdown fact whose text reads as a number or as `true` or `false` is read as that value, even quoted, so an id such as Slack's `1789815600.000300` loses its digits: keep it inside a longer text, such as a path, that cannot read as one. Give each fact name one type across every kind of file the import writes, since a view that casts a fact reads it from every file before it filters by kind. Name each fact and each kind in the readers' words, and reuse the names their other imports already give the same thing.

## Links

The most valuable questions cross sources: the ticket, the chat thread about it, the pull request that fixed it. Make every record joinable by any connector, written now or later.

- **Name a linked record by its canonical address in its own system**, usually the web URL a person opens. Any connector for that system produces the same string, so the link joins the day that connector exists. Write it as a Markdown link, so an agent can follow it, and as a fact, so a query joins on it.
- **Turn every reference into a link, wherever it appears**: in text, in a field holding a key, in a title. A key such as `PAY-123` needs its system's base URL, which is a setting.
- **Name a line of code by its forge address**, with the commit and the line, such as `https://github.com/acme/api/blob/<commit>/src/Auth.cs#L42`, never by `file:///`. A `file:///` address names a file of whichever workspace reads the import.
- **When several sources describe the same thing, state its id in its system of record** beside the source's own id: a customer's id in the CRM, a person's email at the identity provider.

Pass every address a source wrote through `canonicalAddress`, which `repoql:connector` exports, before you write it or join on it. It reads `&amp;`, `&lt;` and `&gt;` as the characters they escape, lowercases the scheme and the host, and drops the parameters that only track a click, such as `utm_source` and `fbclid`. It keeps every other parameter in its order, and the fragment, and it never throws. Apply what only your own system's connector knows after it, such as a pull request's page without its tab.

```ts
const address = canonicalAddress(entry.html_url);
```

## The startup concept

An agent looking at `tracker://acme` might already know how to open a ticket. Would they think to look there when someone asks why a change shipped? Give them the question that leads to this source and the evidence they can expect to find.

A package can introduce itself once. For the scheme `tracker`, write `help/tracker.concept.md` beside the other help pages. Match the scheme exactly, including hyphens. RepoQL takes the name from the filename and the invariant from `description`, as it does for a concept on disk.

```markdown
---
description: "When a change looks unnecessary, the original ticket often records the customer's constraint and the alternatives the team tried."
---

## Capsule: tracker

Start with the issue linked from the change. Check later comments for a correction or a workaround before treating the opening report as current.
```

The installer shows the exact line alongside the other permissions. Once approved, it appears beside the first import of the scheme at session start. Changing the line asks for approval again. Editing the body alone does not.

Write the line for someone deciding **where to look**, in at most 240 visible characters. Put the explanation in the body. The full page is available at `help:///connectors/installed/tracker/tracker.concept.md`. A missing or unsuitable description leaves the listing alone.

This is the connector's one universal concept. It comes from the installed package. It needs no manifest field, `AGENTS.md` or `CLAUDE.md` entry. Keep facts about this particular team, account or record in the import. Even a file with the same name written by `render` cannot introduce the connector.

After importing, check `SELECT uri, universal_concept FROM Filesystems WHERE scheme = 'tracker'`. Each mount carries the line, even though a session sees it only once. Try the line on a colleague who has never used the source. Can they recognise a reason to open it?

## Memory: terms and concepts

An import teaches agents what no single record states. RepoQL gives each piece to an agent when it reads a file the piece applies to, or looks up a word.

- **A term** says what a word means here, with aliases that connect an outsider's words to the readers': an agent asking about an "outage" is led to "Sev1". Terms also explain project keys, team names and codenames.
- **A concept** says how to read a set of files. A `rule` says what always holds, a `shape` says where things are and how they connect, and `wisdom` says how to think about the records.

`render` states them with `this.concepts.set` and `this.vocabulary.set`, on every run, and removes what is no longer stated. Patterns in `relevance` and `scope` are relative to the import's root. The host publishes them with the files, and serves them at the import's prefix, such as `concept:///tracker/acme/` and `vocabulary:///tracker/acme/`.

```ts
// What the audience's words mean, as the person confirmed them.
const TERMS: Term[] = [
  { term: 'Sev1', meaning: 'An incident a customer cannot work around. It pages the on-call engineer.', aliases: ['severity 1', 'customer down', 'outage'], scope: 'incidents/**' },
];
const CONCEPTS: Concept[] = [
  { name: 'IncidentsPointAtTheirProblem', category: 'shape', relevance: 'incidents/**', tags: ['incident', 'problem', 'cause', 'fix', 'outage'],
    invariant: 'An incident names the problem it belongs to in its problem fact. The cause and the fix are written on the problem, never on the incidents.' },
];
```

A concept's `invariant` is one short sentence, under 240 characters: put the mechanism in `why`. Teach only what the person confirmed or the source itself states, because whatever is taught reaches every reader as fact. Teach little: memory costs a reader attention every time it arrives. A meaning about one record belongs in that record's file. Check that `rql vocabulary discover "<alias>"` finds each term from its aliases once the import settles.

## Views

Files are for finding and reading, and views are for asking and joining. A view over a connector's objects reads `rqlobject_documents`, selected by its kind, with each fact from `properties`, and the connector's judgments from `rqlobject_annotations`, selected by rule. Neither needs a file opened:

```sql
-- One row per open incident, with its severity and the actions overdue as of the last pass.
view
SELECT d.uri, d.headline, d.properties->>'severity' AS severity,
       (SELECT count(*) FROM rqlobject_annotations a WHERE a.document_id = d.id AND a.rule_id = 'incidents.overdue-action') AS overdue
FROM rqlobject_documents d
WHERE d.kind = 'incidents.incident' AND (d.properties->>'status') <> 'resolved'
```

`rqlobject_nodes` lists every node with its key, kind and properties, and `rqlobject_edges` every reference. Use the `root` column to group records by import and `document_kind` to filter nodes or annotations by their document's kind. A connector ships its views as `.sql` files under `sql/` beside the manifest, at most 64 of 64 KiB each. Each file is one or more `--` comment lines, the object's description, then one header line, then the body:

```sql
-- One row per issue the import holds, with its status.
view
SELECT uri AS issue, json_extract_string(properties, '$.frontmatter.status') AS status
FROM Files WHERE uri LIKE 'tracker://%/issues/%'
```

The header is `view`, `macro (<parameters>) table` for a table macro, or `macro (<parameters>)` for a scalar macro. The object's name in SQL is the scheme with each hyphen written as an underscore, an underscore, and the file's stem, such as `tracker_issues`, or `github_pulls_pulls` for `sql/pulls.sql` of the scheme `github-pulls`. A suite's `expect.views` names it the same way. The host checks each body against the graph's catalog when the connector is installed. A body may call DuckDB's own scalar and aggregate functions, `unnest`, the graph's scalar macros, the connector's own macros, and the table functions `csv_data`, `parquet_data` and `grep_matches`. It may also call a function the host adds in code when that function reads only the graph and the workspace, or sends its text only to RepoQL's own service under the user's login, such as `decide`, `decide_questions` and `ask`. A view that calls `decide` asks the model each time it is read, and each request is charged to the person reading it. A function that reads the host's own state or a folder outside the workspace, or that sends data anywhere else, is refused. `connector_sql()` lists every object with whether it registered and why not. A suite checks views with `expect.views`.

Ship a view for each kind someone asks about in aggregate, with each fact as a typed column and each address as a join key. Ship a table macro for each question asked with an argument. A list fact, such as the files a change touches, is a `VARCHAR[]` column: `TRY_CAST(json_extract(properties, '$.frontmatter.paths') AS VARCHAR[])`. A view gives one row to each member with `unnest` in its select list, which is how a question like "what changes this folder" becomes one `WHERE` clause.

A fact that holds a bounded list of small records, such as an invoice's lines, gives one row per entry: select `unnest(json_extract(properties, '$.frontmatter.lines[*]')) AS line` in a subquery, and read each member of `line` with `json_extract_string` in the query around it. A view or macro may read the connector's other views and macros by name.

A view answers the reverse of a relationship, since no parent stores its children. It joins the parent's document to the children that refer to it over `rqlobject_edges`, and it is complete once the import is indexed, as the reference resolves to the parent's URI. A macro of the scheme `github-pulls`, in `sql/by_author.sql`:

```sql
-- Every pull request that refers to one person's object.
macro (login) table
SELECT pull.uri, pull.headline, pull.properties->>'state' AS state
FROM rqlobject_documents person
JOIN rqlobject_edges link ON link.target_uri = person.uri
JOIN rqlobject_documents pull ON pull.uri = link.document_uri
WHERE person.kind = 'github-pulls.person' AND (person.properties->>'login') = login AND pull.kind = 'github-pulls.pull_request'
```

A fact that `analyze` worked out across records, such as a theme's trend, belongs on a file of its own, such as `themes/<theme>.md`, so a view reads it as a column rather than computing it again.

The comment lines are all a reader is told about a view. The host writes them as the view's help page, beside each column's name and type, and says nothing more of a column. So the description carries what a column's name cannot:

- **Say what one row is, and what a count would take twice.** A view of calls that holds a subagent's calls beside its session's gives two totals, and a reader who does not know reports the wrong one.
- **Give the words a column holds, when it holds one of a few**, such as `status`: `open`, `waiting` or `resolved`. A filter on a word the column never holds returns no rows and no error, so the reader takes the answer to be none.
- **Name a column for what it holds.** A column that says whether a record's text is kept, named `content`, is read as the text.

Three rules of DuckDB catch a view's author:

- **Cast a fact with `TRY_CAST`, never `CAST`.** DuckDB may evaluate a column before the `WHERE` that keeps only your kind of file, so a `CAST` meets another file's fact of the same name, such as a label file's list where an issue holds an instant, and the whole query fails.
- **Compare a stored UTC instant with `now() AT TIME ZONE 'UTC'`.** The graph's connection runs in the host's own time zone, so `CAST(now() AS TIMESTAMP)` is off by its offset.
- **Name no column with a word DuckDB's grammar reserves**, such as `at`, `by`, `of` or `similar`. The check reports only a syntax error near it.

## Functions

A function is the import's live half: it asks the source about the present, or about detail the import doesn't hold, inside the same query as the views. Answer a call's rows together, because a view that sends the source a request for every row is a bug. [handlers.md](handlers.md#functions) has the method, and [manifest.md](manifest.md#functions) the declaration.

## A source too large to copy

For a source like a monitoring platform, copying everything would be gigabytes nobody reads. Copy what helps someone find their way: what exists, how it relates, and what data each part holds. Fetch the detail through functions.
