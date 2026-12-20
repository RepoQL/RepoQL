---
name: writing-connectors
description: "Write, extend, fix or review a RepoQL connector: the two files that copy an outside source into files RepoQL indexes, so its records can be searched and cited beside the code. Use when asked to add a source to RepoQL or make one searchable, for example 'add our Zendesk to RepoQL', 'index our Jira tickets', 'connect the wiki', 'can RepoQL read our Slack', when a source has no connector yet, or when an existing connector's import is stale, incomplete, hard to search, or holds data it should not. Not needed to install or import a connector that already exists, or to import a git repository, a local folder or an S3 bucket, which RepoQL reads without one."
---

# Write a connector

A connector copies an outside source, such as a ticket tracker, a chat workspace or a billing API, into files RepoQL indexes beside the code. It does the work of understanding the source once, ahead of time: it fetches the records, shapes them into files the way their readers think about them, and teaches what their words mean. Every question asked of the import afterwards starts from that work.

You are done when an agent that has never seen the source answers its readers' questions from the import, correctly and with citations.

## What a connector is

A connector is two files, usually in a folder of their own:

| File | What it is |
|------|------------|
| `connector.ts` | A TypeScript class that extends `Connector` from `'repoql:connector'`. RepoQL builds it into a WebAssembly module and runs it in a sandbox |
| `manifest.yaml` | What the connector is and asks for: its URI scheme, the calls it answers, the URLs it reaches with the credential each one gets, its secrets, settings, functions and events |

`connector.ts` holds at most 1 MiB (1,048,576 bytes), and a larger file is refused when it is built. Nothing raises that limit: no manifest key, and no flag of a command. The type check that `rql connector test` and `rql connector pack` run has less room than the limit: it ran out of memory on about 600 KB of ordinary code, and it says so when it does.

Beside them you keep a suite, `suite.json`, which `rql connector test` runs offline. A connector may also bring a `README.md`, help pages under `help/`, and views and macros as `.sql` files under `sql/`.

| | What it is | Lives in |
|---|------------|----------|
| **An install** | One machine's copy of one version, serving its URI scheme, under the grant the operator approved | The machine's user configuration |
| **An import** | One source, named by a URI such as `tracker://acme`, with its own database, files and schedule | A workspace's list of sources |

## The handlers, and what each may reach

An import runs one pipeline, one call at a time, in a fresh sandbox each call: `fetch` until fetching settles, then `analyze`, then `render`. Render follows every call that changed something, so files appear while a long first pass is still reading. No state survives a call except what the import database holds.

| Handler | Job | Reaches | Writes | Returns |
|---------|-----|---------|--------|---------|
| `fetch(cursor?)` | Copies what changed at the source into the import database | The network entries the manifest declares, or a granted folder; `this.llm` | Its own collections, through `this.db` | `{ cursor?, wait?, removeUnseen? }` |
| `analyze(changes, cursor?)` | Decides what needs every record: a total, a ranking, a duplicate, a model's judgment | The whole database; `this.llm`; no network | Its own collections | `{ cursor?, wait? }` |
| `render(changes)` | Turns records into files, and states the import's memory | The database, read only; settings; `this.llm` | Files through `this.files`; concepts and vocabulary | Nothing |
| `openEvents()` | Says where the host dials the source's stream, at every connect | The network entries, to ask the source for a single-use URL | Nothing | `{ url, headers? }` |
| `mapEvent(event)` | Turns a pushed event into the keys to fetch, or asks for a pass | The event alone, under five seconds | Nothing | `{ keys?, pass?, reconnect?, reply? }` |
| A function | Answers a query live, from the source or the database | The network entries; the database, read only | Nothing | One answer per argument row |

A connector needs at least one of `fetch`, `analyze` and `render`, and `static parse(uri)` to be importable. A module never holds a secret: the host attaches the credential a network entry declares to each request that entry matches. [handlers.md](handlers.md) has every rule of a call, and [manifest.md](manifest.md) every member of the manifest.

Changing `render` is cheap: a new version renders every file again from the database, without asking the source. Changing what `fetch` keeps is expensive: you raise `recordsVersion` in the manifest, and the next pass fetches every record again.

## The loop

Run every command with absolute paths. A path you type at the command line may be anywhere.

1. **Start from the worked example.** `help:///connectors/samples/tracker/` holds a complete connector for an invented, authenticated, paged API: `connector.ts`, `manifest.yaml`, `suite.json`, and the later builds its suite names, `v2/` and `v3/`, each a `connector.ts` with its `manifest.yaml`. A copy of the folder passes `rql connector test`. Read each with `rql read "help:///connectors/samples/tracker/connector.ts => content" --token-budget 20000`, and `suite.json` with `--token-budget 50000`: a read larger than its budget is refused, saying what it would cost.
2. **Write the declarations beside your connector.** `rql connector types <folder>` writes `repoql-connector.d.ts`, which declares and documents every member of the API, and a `tsconfig.json`. Read the declarations: they are the reference.
3. **Write the two files and a suite.** Take each response in the suite from the real source, or from its documentation's examples. Never invent one.
4. **Test offline.** `rql connector test <folder>/connector.ts --fixtures <folder>/suite.json` builds the connector, type-checks it, and runs every generation of the suite through the host's own pipeline, with no network and no credentials. [testing.md](testing.md) has the suite format.
5. **Pack.** `rql connector pack <folder>/connector.ts --out <folder>` writes the `.nupkg` an install takes, named by the manifest's `package` block of `id`, `version` and `authors` ([manifest.md](manifest.md#the-package-it-is-published-as)). Raise `package.version` for each release. An install refuses a `.ts` file.
6. **Install, then hand over.** The install is a grant, and the person decides it: follow `../installing-connectors/SKILL.md`. On a machine nobody sits at, state the grant as flags. To see which flags the manifest needs, install with too few, such as `--allow-host example.invalid --rate 1`: nothing is installed, and the refusal lists each flag to add. Then install with the flags it lists, leaving out the probe's own `example.invalid`.
7. **Import, and read the result.** `rql import tracker://acme` returns at once, and `rql import list` shows the import fetching, then settled. Settled means the files are published; RepoQL then indexes them like any other files, behind whatever else the host is indexing. `rql host status "tracker://**"` says when they are ready. Then find the records the way a reader would: `rql explore`, `rql read`, and `rql query` over `Files`, the connector's views, and the frontmatter facts each file's `node` row holds, as `json_extract_string(properties, '$.frontmatter.status')`.

## Rules for the whole job

- **Find out who the readers are, and what they need, before anything else.** The person who asks for the connector speaks for them, and decides what must never be kept or shown.
- **Never invent a source's response.** Take each one from the real source or its documentation, or ask the person for it.
- **A doubtful answer removes nothing.** Throw on a status outside 2xx or a listing of the wrong shape. A broken response read as an empty list, on a full pass that returns `removeUnseen: true`, empties the import.
- **Never decide what something means.** Propose a meaning, and teach it only once the person confirms it or the source states it.
- **Treat anything that stops you reaching data as a limitation of RepoQL.** Tell the person, rather than quietly connecting less.

## Shape the files for their readers

An agent finds a file with `explore`, decides from its headline and structure whether it is the one, reads it with `read`, and counts and joins with `query`. Choose each representation by how someone will reach for the thing, never by how the source stores it.

- **A core entity is an RQL object.** `rqlObject(kind, headline)` builds a version-two object: its parts are nodes, its relationships references, and what the connector judges of it annotations. Its structure leads with what a reader asks about: the state and the key facts, in the readers' words. Prose, tables and raw documents are Markdown, CSV and JSON files it refers to, and an overview stays Markdown.
- **No record or object holds a collection that grows with the data.** Link in the direction the source defines, and from the bounded side when one side's list would grow: a pull request refers to its author. `analyze` stores each parent's counts, and a view answers the list. A limit's error says what grew and what to do.
- **Give every file `origin`**, the web address a person opens for the record, and the record's own `time`.
- **State each fact once, on the record it describes, already worked out.** A person's name sits on the person, and each issue that shows it is written again when it changes.
- **Name a linked record by its canonical address in its own system**, so another connector's import joins on the same string.
- **Help a reader choose the source.** What question would make someone reach for it before they know its name? Put that cue in the [optional startup concept](representation.md#the-startup-concept), `help/<scheme>.concept.md`. Keep lessons about individual imports in `render`.
- **Teach only what no record says.** Terms translate the readers' words, and concepts say how to read a set of files. Teach only what the person confirmed or the source states.

[representation.md](representation.md) has objects, where each fact lives, files, facts, kinds, links, memory, views and functions in depth.

## Where the rest is

| Read | When |
|------|------|
| [handlers.md](handlers.md) | Writing `fetch`, `analyze`, `render`, `mapEvent` or a function: the database, full SQL, the model, events, rate limits |
| [manifest.md](manifest.md) | Declaring what the connector is and asks for |
| [testing.md](testing.md) | The suite, the generations that prove an import stays true, and the trial by a reader who has never seen it |
| [representation.md](representation.md) | Objects and the builder, files, facts, links, memory, views and functions |
| `repoql-connector.d.ts`, which `rql connector types` writes | Every member of the API |
| `help:///connectors/samples/tracker/` | A complete, tested connector |
| `help:///connectors/authoring.md` | The commands, from a folder to an import |
| `help:///connectors/telemetry.md` | What an import is doing now, what a stuck one waits for, and where a slow pass spends its time: the host records every call and every request, database operation and model request inside it, with no setup |
| `../installing-connectors/SKILL.md` | Installing and importing it |

## Before you call it done

- Does `rql connector test` pass a suite whose responses came from the real source, with a generation for each case in [testing.md](testing.md#the-generations-that-prove-an-import-stays-true)?
- Does a full pass fail, rather than remove everything, when the listing is broken?
- After the import settles, does `rql explore` with a reader's own words rank the right file first, and does its headline say what it is?
- Do you know where a full pass of the real source spends its time, from the host's own telemetry and not from a guess? [testing.md](testing.md#where-a-pass-spends-its-time)
- Has an agent that has never seen the import answered an open question from it, given only its address? Read the calls it got wrong before you read its answer: [testing.md](testing.md#a-reader-who-has-never-seen-it).
- Would you grant what this manifest asks for, from what its readme says?
