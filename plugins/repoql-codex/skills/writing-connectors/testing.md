---
description: Test a connector with rql connector test — a suite of generations, each a moment of the source with the pass it runs, the recorded HTTP interactions that answer it, the model's recorded answers, and the rows, files, memory and view rows it must leave, run through the host's own pipeline offline; and the generations that prove an import stays true.
tags: [connectors, testing, live gate, Debug host, RQL_CONNECTOR_DEBUG_SECRETS, RQL_CONNECTOR_DEBUG_ROUTES, test kit, suite, suite.json, fixtures, generations, interactions, requestHeaders, rows, files, paths, pass, full pass, incremental, keys, events, answers, render twice, deterministic, upgrade, recordsVersion, views, rql connector test]
---

# Test a connector

`rql connector test <folder>/connector.ts --fixtures <folder>/suite.json` builds the connector, checks its types, and runs it in the rql process with no host, no network and no secret store. It runs the same pipeline a host runs, so a rule that passes in a suite is the rule that runs on a host. A suite is a list of generations. Each generation is the source at one moment: the answers it gives, the pass that reads it, and the rows and files that must follow.

```json
{
  "import": "notes://team",
  "generations": [
    {
      "name": "first read",
      "clock": "2026-03-04T05:06:07Z",
      "pass": "full",
      "interactions": [
        { "method": "GET", "url": "https://source.test/notes", "requestHeaders": { "authorization": "Bearer <NOTES_TOKEN>" }, "status": 200, "json": [{ "id": "a", "title": "Alpha" }] }
      ],
      "expect": {
        "rows": { "notes/a": { "value": { "id": "a", "title": "Alpha" } } },
        "paths": { "notes/a.md": { "text": "# Alpha\n" } }
      }
    },
    {
      "name": "the note is gone",
      "clock": "2026-03-05T05:06:07Z",
      "pass": "full",
      "interactions": [
        { "method": "GET", "url": "https://source.test/notes", "status": 200, "json": [] }
      ],
      "expect": { "rows": { "notes/a": { "absent": true } }, "removed": 1, "paths": { "notes/a.md": { "absent": true } } }
    }
  ]
}
```

`import` is the URI a person would import, and `parse` must take it. The suite's other top-level members are `description`, `answers` and `source`.


File assertions for RQL objects can match `"schemaVersion":2`, authored tags, edge `kind` and `fact`, or an annotation's `rule` and target. Query assertions can check the same fields through the `rqlobject_*` views.

## A generation

A generation runs the pipeline as a host would after that moment: `fetch` until its pass ends, then `analyze` until it owes nothing, then `render`, with a render after each call that changed something. Each `render` runs twice from the same rows, and the two must publish the same bytes. The second run is split by key range whenever enough keys changed, so a render that writes a file from what one slice was shown, or whose bytes depend on anything but the database, the settings and the recorded answers, fails.

| Member | What it gives the generation |
|--------|------------------------------|
| `name` | Required, unique in the suite |
| `clock` | Required. The ISO instant every call reads. Clocks must not decrease. A `wait` moves the suite's clock at once |
| `pass` | Required. `"full"` or `"incremental"` names the pass you expect the pipeline to run, and the generation fails when it runs the other. `"keys"` runs one `fetch` for the `keys` member's keys. `"events"` sends the `events` member's CloudEvents to `mapEvent` and fetches what it names. `"none"` runs no `fetch` |
| `interactions` | The HTTP requests the generation answers |
| `rows` | Rows to hold before the generation runs, as `"collection/key": { "value": …, "time": … }`. With `"pass": "none"`, a generation tests `render` alone, from rows and with no source |
| `settings` | Setting values from this generation on, as `{ "NAME": "value" }` |
| `source` | The folder each source root of the manifest reads from this generation on, by the root's name, as `{ "claude": "fixtures/second" }`: a folder beside the suite, read-only, standing where the folder the operator grants does. The suite's top-level `source` names the folder of the first generation. Run such a suite with `--fixtures <path to the suite>`, so its folders can be found |
| `module` | Another build of the connector, such as `"v2/connector.ts"` with its `manifest.yaml` beside it, from this generation on. A new `recordsVersion` and the full render a new version owes apply as on a host |
| `keys`, `events` | The record keys of a `"keys"` pass, or the CloudEvents of an `"events"` pass |
| `stopAfterChecks` | How many reads of `this.signal.aborted` answer `false` in each call before every later one answers `true` |
| `expect` | What must be true after the generation |

The import's pipeline decides what runs, as it does on a host. The import's first pass is full, so a first generation names `"full"`. A full pass owed takes precedence over an incremental one: the first pass, one `fullFetchIntervalSeconds` after the last full pass began, or one a records version change owes. So an `"incremental"` generation must fall before the full interval runs out, or name `"full"` instead. The generation fails, saying which pass ran and why, when the pass that ran is not the one it names. When nothing is due and work is owed later, because a call returned a `wait` or the source's `Retry-After`, the clock moves to it at once. After a call that failed, the generation ends.

## Events

A generation with `"pass": "events"` sends its `events` to `mapEvent`, as a host would, then fetches the keys it named. Write each event as the host hands it over. A webhook request whose body is not a CloudEvent arrives wrapped, with its body as base64:

```json
{
  "name": "a webhook names one ticket",
  "clock": "2026-03-06T10:00:00Z",
  "pass": "events",
  "events": [
    { "specversion": "1.0", "id": "d-1", "source": "/connectors/tracker/webhook", "type": "ai.repoql.webhook",
      "datacontenttype": "application/json", "data_base64": "eyJjaGFuZ2VkIjpbIlBBWS0xIl19" }
  ],
  "interactions": [ { "method": "GET", "url": "https://source.test/api/issues/PAY-1", "status": 200, "json": { "id": "PAY-1", "title": "Checkout fails" } } ],
  "expect": { "changed": 1 }
}
```

`data_base64` here is `{"changed":["PAY-1"]}`. A stream frame is written as type `ai.repoql.stream`, with the frame's text, as a string, in `data`, as `help:///connectors/samples/slack/suite.json` writes Slack's. A partitioned connector's `mapEvent` reads the suite's import URI's partition as `this.partition`.

## A source root

A connector that reads a folder through `source.roots` is tested against folders beside the suite. The suite's `source` grants the import's root a folder, and a generation's `source` grants it another from then on, so each generation is the folder at one moment: a transcript added, changed or deleted. A suite names only the roots it reads: a manifest that declares `claude` and `pi` is tested by one suite whose import is `memory://claude` with `"source": { "claude": … }`, and another for `pi`.

```json
{ "import": "notes://notes", "source": { "notes": "fixtures/first" },
  "generations": [
    { "name": "the first read", "clock": "2026-03-04T05:06:07Z", "pass": "full", "expect": { "rows": { "notes/a.md": { "value": "Alpha" } } } },
    { "name": "a note deleted", "clock": "2026-03-04T06:06:07Z", "pass": "full", "source": { "notes": "fixtures/second" }, "expect": { "removed": 1 } } ] }
```

A database the connector reads with `this.source.query` is a file of that folder. Make it with the `sqlite3` command from a script kept beside it, as `sqlite3 fixtures/first/app.db < fixtures/first.sql`, and keep both. Begin the script with `PRAGMA journal_mode = WAL;`, the mode `this.source.query` reads. The kit queries a copy, so a run leaves the fixture's folder as it was.

`this.source.stat` answers each fixture file's own modified time on disk. A connector that maps folder events declares `mapEvent` in `calls`, as [handlers.md](handlers.md) says. A folder event is a generation with `"pass": "events"` whose events have type `ai.repoql.folder`, the `source` `repoql:folder/<scheme>/<root>`, and the changed path as `subject`.

## Interactions

An interaction is one request and the answer it gets:

| Member | Holds |
|--------|-------|
| `method`, `url` | Required. The request, matched exactly. The query string is part of the URL |
| `requestHeaders` | Headers the request must send to be answered, lowercase names, such as the credential the host attaches |
| `bodySha256` | For a request with a body: the SHA-256 of the body, lowercase hex |
| `status` | Required. The answer's status |
| `headers` | The answer's headers, such as `retry-after` with a 429 |
| `json`, `text` or `bytes` | The answer's body, at most one. `bytes` is base64 |

A secret reads `<NAME>` in a suite, so a `requestHeaders` value holds `Bearer <TRACKER_TOKEN>` where a live request holds the value. An entry that lists several credentials attaches each one, so name every header it adds, such as `{ "dd-api-key": "<DD_API_KEY>", "dd-application-key": "<DD_APPLICATION_KEY>" }`: the interaction then answers only a request that carried both.

An `oauth2` entry's token exchange is a request of its own, which the host sends to the entry's `tokenUrl` before the first request the entry allows, and again once the token it got has expired. Record it as a `POST` to the token URL, answered with `access_token` and `expires_in`. Its body is the form `grant_type=refresh_token&refresh_token=%3CREFRESH%3E&client_id=%3CCLIENT_ID%3E&client_secret=%3CCLIENT_SECRET%3E`, with the names the entry declares, so its `bodySha256` is that text's SHA-256. The suite's `requestHeaders` then hold `Bearer <access_token>`, the token the recorded answer gave.

A request's n-th answer is its n-th interaction with that method and URL, counted across every call of the generation, and a request repeated past its last interaction gets that last one again. So a 429 followed by the page's answer is a pass that waits and goes on. **A request no interaction answers fails the generation**, even when the connector catches the failure and goes on. Take each answer from the real source or its documentation, and replace every name, email and free-text body with invented ones before it goes in the suite.

## Model answers

The suite's top-level `answers` records what the model answers, for every generation:

```json
"answers": [
  { "decide": { "state": { "title": "Checkout fails" }, "questions": { "customer_facing": { "type": "noul", "instructions": "Does a customer see this issue?" } } },
    "answer": { "model": "recorded", "answers": { "customer_facing": { "type": "noul", "noul": 0.9 } }, "usage": { "input_tokens": 0, "output_tokens": 0 } } },
  { "complete": { "prompt": "Summarize: …" }, "answer": null }
]
```

A request is what the handler passes, matched with the members of each object in any order. `"answer": null` records a request the model could not answer, so the call gets `undefined`. A request the suite records no answer for also gets `undefined`, and fails the generation, naming the request to record.

## What a generation expects

| `expect` member | Must hold |
|-----------------|-----------|
| `rows` | Each `"collection/key"` holds the stated `value` and `time`, or is `{ "absent": true }` |
| `collections` | Each named collection holds this many rows |
| `paths` | Give `text`, `origin`, `time` or `contains` for a file, or use `{ "exists": true }` or `{ "absent": true }` alone. For binary formats such as Parquet, check the decoded data in an exported workspace |
| `written`, `changed`, `leftAlone`, `removed` | The counts of files the generation's renders published |
| `failed` | `true` when a call must fail. The generation then checks that nothing of the failed call was committed |
| `concepts`, `terms` | How many concepts and terms `render` stated |
| `warnings` | The warnings the generation's RQL objects carry, each as text one warning holds, such as its path. Every warning must hold one of them, and `[]` states that the objects carry none. Without it, the report lists each warning on a `warn` line and fails nothing |
| `views` | What the connector's views and macros return over this generation's files: `{ "<name>": { "rows": <count>, "contains": [ { "<column>": <value> } ] } }`. A macro is named with literal arguments, such as `tracker_open('acme')`, and so is a function, with its arguments as SQL takes them, such as `tracker_issue_status('tracker://acme/', 'PAY-1')`. A scheme's hyphens are underscores in the name, as in SQL. A function reads the settings that hold, and is answered by the generation's interactions. A view runs over the graph of the files, with every file read refused, so a view or macro that reads a file's content, such as one over `csv_data`, cannot be checked here: prove it on a host. Views run at the machine's `now()`, not the suite's `clock`, so check a macro that counts back from now with a window that holds every fixture, such as `memory_recent(100000)`, and one that holds none |

The report shows, for each generation, every call with its cursor in and out, the rows each collection holds, and the first files. `--workspace-out <folder>` writes all the files, with `workspace.json` listing each one's origin and time, and a copy of the database as `import.duckdb`.

## Functions

A suite calls a function only through a view or a table macro of the connector that calls it, checked with `expect.views`. The generation's `interactions` answer the requests the function sends, so a generation with `"pass": "none"` tests functions alone. A function that reaches the source is worth a table macro of its own, which takes the arguments a reader has and calls it, such as `tracker_issue_now('PAY-1')`.

## The generations that prove an import stays true

| Generation | It proves |
|------------|-----------|
| The first read, `full` | Every record arrives, in as many calls as it takes |
| Nothing changed, `incremental` | No row changes, every file is left alone, and only the listing is requested |
| One record edited, `incremental` | Its row and its file change, and nothing else is fetched |
| One record deleted, `incremental` | A deletion the source reports removes the row and the file at once |
| One person renamed, once in each place a file shows a person | Every file that shows the old name changes, and no other |
| One record missing from the listing, `full` | `removeUnseen` removes a record the source stopped listing |
| A listing that fails or has the wrong shape, `full` | The call fails, `expect.failed` holds, and nothing is removed |
| A 429 in the middle of a pass | The pass goes on after the wait and loses nothing |
| `stopAfterChecks` inside a page | The pass leaves the same rows over more calls |
| A webhook's event, `events` | `mapEvent` names the right keys, and only those records are fetched |
| A setting changed in `settings`, `none` | The files read the new way, with no request |
| A `module` that raises `recordsVersion` | Every record is fetched again, `analyze` runs over all of them, and the one render that follows reads the new way |
| With `analyze`: a new record the model answers, and a request recorded `"answer": null` | The render after `fetch` publishes the new file without the answer, and the render after `analyze` with it. The unanswered record's file has no answer, and the full analyze the host owes for it runs in a later generation. A suite's `answers` hold for every generation, so the same request cannot go unanswered in one generation and be answered in a later one |
| With functions: a view or macro that calls each, `none` | Each function answers from the source, and a record the source does not have answers null or no row |

The tracker sample's suite holds most of these: `rql read "help:///connectors/samples/tracker/suite.json => content"`.

## A fact read from another program's text

Some facts are read out of text another program defines: the files a shell command names, the fields of a log line, the parts of a version. Test such a reading against that program, never against what you remember of it. A table of a command's options written from memory failed review three times, and each error put a file on a record that never opened it or took one away.

- **Keep a script beside the connector that runs each case through the real program** and compares what the program did with what the connector read. For the files a command names, run the command in a folder that holds exactly those files: it must miss none, and must miss each one when it is taken away.
- **Give the script its own list of cases.** A list made from the connector's own table loses a case when its rule is taken out, and then passes.
- **Write each case beside its twin**: the same input with the one thing changed that the rule turns on, such as `grep 'a.b' notes.txt` beside `grep -e 'a.b' notes.txt`.
- **Where two builds of the program differ, choose the reading that is right for both.** The record seldom says which one ran. Say in the design which reading you chose.

The suite holds a few of these cases as a generation's expectations, and the script holds the rest.

## A reader who has never seen it

A suite proves what the import holds. It does not prove that a reader can find it. Once an import of the real source has settled, give an agent that has never seen it the import's address, the one line you would put in a project's instructions, and an open question a reader would ask: one with several parts and no single file that answers it. Ask it to end with every call it made, in order, and what each one that failed or surprised it returned.

Read that list before the answer. Each wrong call is a place the import misled a reader:

| It did this | The import lacks |
|-------------|------------------|
| Filtered on a word a column never holds, and got nothing | The column's words, in the view's description |
| Used one tool for every step | The other ways in, named in the overview |
| Counted a thing twice, or reported two totals that disagree | What one row is, in the view's description |
| Passed a macro an argument it does not take | The argument's form, in the macro's description, or a macro for that question |
| Checked the import's answer against the source, and the source differed | A fact the connector reads wrongly: fix the connector |
| Said the import could not answer | Either a fact nobody wrote down, or a way in it never found. Run it again with each tool named: what it still cannot answer is the missing fact |

Search by meaning finds what a record says. It does not find what did not happen, or a pattern across records, such as work that was started and never finished. A reader's question of that kind needs the answer worked out by `analyze` and written on a file, as [representation.md](representation.md#views) says of a fact worked out across records.

## Where a pass spends its time

A suite's fixtures are small, so a suite says nothing about how long a pass of the real source takes. The host does: it records every call of a connector, and every HTTP request, database operation and model request inside each call, as the import runs. Nothing needs to be set up. `help:///connectors/telemetry.md` has the views and the queries, and its section on where a pass's time went has the two to start from: each step's total, and each kind of operation inside a step.

Read it this way:

- **Read it while the pass runs, or within six hours.** The host keeps an import's telemetry for about six to seven hours and then deletes it. A full pass of a large source can outlast that, so take each step's totals as the pass goes and keep them.
- **Check that the machine stayed awake.** A call's time includes any time the machine slept inside it. On a laptop with its lid closed, one call can show twenty minutes of which nineteen were sleep. On macOS, `pmset -g log` lists each sleep and wake.
- **Take out the time a call waited.** A background call goes back to the host's gate whenever agents are working, and that wait is inside the call's running time. The telemetry states it alone, as `gate_while_running_ms`. An import that agents kept pausing looks like a slow connector until that time is taken out.
- **Find the step first, then what the step did.** Most of a slow pass is usually one step, and most of that step one kind of operation. A `fetch` that spends its time in `http_request` waits on the source. One that spends it in database operations waits on its own bookkeeping. Time that no operation accounts for is the module's own work or the commit after the call, and the totals do not say which.
- **Count the operations for one record, and multiply.** Two key listings and a lookup for each record cost little once. A pass that reads every record again pays them for every record. Three seconds of small reads for each of 2,000 transcripts is most of two hours.
- **Time a slow operation alone before you blame it.** Copy the import's database, `private/import.duckdb` in the folder `rql import list` names, and run the same statement on the copy with nothing else running. When it is many times faster there, the statement is not the cost: the call it ran in is, through the rows that call had already written and not yet committed, or through what else the machine was doing.
- **Look for a statement that reads the whole import inside a loop over records.** `render` writes one file for each changed record. A count across every record, asked again for each file, grows with the import twice over. Ask it once in the call and keep the answer.

## A live gate on a Debug host

A suite runs with no secret store. A live gate runs the connector on a host, with the manifest it ships, against a fake source on loopback. Two environment variables of the host's process let it do so. Only an rql built from source in Debug reads them. The released rql compiles neither, so it ignores both.

| Variable | What it gives the gate |
|----------|------------------------|
| `RQL_CONNECTOR_DEBUG_ROUTES` | Sends named hosts to loopback and accepts their certificates, as `source.test=127.0.0.1:18443;api.source.test=127.0.0.1:18443`. The fake source serves TLS |
| `RQL_CONNECTOR_DEBUG_SECRETS` | The path of a JSON file of secret names to values, as `{ "NOTES_TOKEN": "gate-token-7Hq2WmZp" }`. The host answers each named secret from the file, for every installed connector |

Give each secret the manifest declares a value in the file. Do not remove a secret from a copy of the manifest: the gate then tests another connector. Do not store a fake value under a scratch home either: on macOS it reaches the login keychain.

The host attaches a value from the file exactly as it attaches a stored one. The value goes only where a network entry allows. The module never sees it, and a response that echoes it is refused. The approval must still grant the secret with `--allow-secret`, and a value shorter than 8 characters is refused.

The host never writes a value from the file to any secret store. When the connector rotates one, as a provider that rotates refresh tokens makes it do, the new value is kept in the host's memory until the host stops. The file is read once, the first time the host needs a secret. A file that cannot be read, or is not a JSON object of names to strings, fails every secret read with a message that names the file. Status reports each secret the file names as set.
