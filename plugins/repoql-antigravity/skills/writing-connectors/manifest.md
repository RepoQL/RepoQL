---
description: Every member of a connector's manifest.yaml — scheme, title, calls, the network entries as URL patterns with the credential the host attaches, secrets, settings, intervals, recordsVersion, retention, functions, events, source roots, inference and its daily requests, and the package identity — with its bounds and what each costs the operator's grant.
tags: [connectors, manifest, manifest.yaml, scheme, calls, network, hosts, url pattern, auth, several credentials, two api keys, bearer, basic, header, query, oauth2, secrets, settings, recordsVersion, fetchIntervalSeconds, fullFetchIntervalSeconds, retentionDays, maxValueBytes, functions, batch, events, webhook, stream, source roots, inference, inferenceRequestsPerDay, daily limit, model requests, partitioned, embedding, package, package id, version, authors, nuget, connector pack]
---

# The manifest

`manifest.yaml` stands beside `connector.ts` and says what the connector is and what it asks for. RepoQL reads it with no connector code running: the install shows the operator what it asks for, and the operator grants it. A member the reader does not know is refused, and every refusal names the member, its line, and a corrected example.

```yaml
scheme: tracker
title: Tracker issues and people
summary: Copies one Tracker account into the workspace, one file for each issue and one for each person.
calls: [parse, fetch, render, invoke]
recordsVersion: 1
uri:
  example: tracker://acme
partitioned: true
network:
  hosts:
    - url: https://acme.tracker.test/api/v1/**
      note: The account's own API. Every request the code sends is a GET.
      auth: [{ bearer: TRACKER_TOKEN }]
  requestsPerMinute: 100
secrets:
  - name: TRACKER_TOKEN
    note: An API token of the account, with the role Read only.
functions:
  issue_status:
    description: Each issue's status and assignee, from what the import holds.
    parameters: [{ name: key, type: text }]
    returns: text
    batch: 100
```

## What the connector is

| Member | Holds |
|--------|-------|
| `scheme` | Required. The URI scheme its imports use: 1 to 32 lowercase letters, digits or hyphens, starting with a letter. One install serves one scheme on a machine |
| `title` | Required. The source's name, at most 256 characters |
| `summary` | What the connector does, in one paragraph of at most 280 characters of visible text. The operator sees it as your words, beside what is asked for |
| `calls` | Required. The operations the module answers: at least one of `fetch`, `analyze` and `render`, and any of `parse`, `mapEvent`, `openEvents` and `invoke`. An import needs `parse`. Functions need `invoke` |
| `uri.example` | An import URI an operator could type, such as `tracker://acme`, which `rql import schemes` shows |
| `partitioned` | `true` when each import has credentials of its own, such as one token per account. Every secret is then stored per import, and every function takes the import's URI first |
| `embedding` | `full`, the default, `structure` or `none`: how much of the import's files RepoQL embeds for search by meaning |

## What fetch does, and how often

| Member | Default | Holds |
|--------|---------|-------|
| `recordsVersion` | 1 | Raise it whenever `fetch` keeps records differently. The next pass is full, and `fetch` reads rows of an older version as absent. `analyze` then runs over the whole import, and only then does `render` run |
| `fetchIntervalSeconds` | 900 | How often a pass is due, from 60 through 86,400 |
| `fullFetchIntervalSeconds` | 86,400 | How often a full pass is due, from `fetchIntervalSeconds` through thirty days |
| `retentionDays` | none | Remove records whose time is older than this many days, 1 through 3,650. Without it, records stay until the source removes them |
| `maxValueBytes` | 16,384 | The most one record's value may hold, up to 131,072. A larger bound costs the import memory, which the install shows |
| `memoryMiB`, `workspaceMiB` | 300, 1,024 | Asked for only when a call needs more memory, or the import's files more disk. The operator grants each with a flag |

## What the connector reaches

**`network.hosts`** lists the URLs the connector reaches, at most 32 entries. Each entry is a URL pattern, or a mapping of `url` with `note`, `auth` and `local`.

- **A pattern** is an absolute `https://` URL. In its path, `*` matches within one segment, `**` matches whole segments, and `?` matches one character. The scheme, the host and the port match exactly, and the query string takes no part. A URL with no wildcard allows only itself, so write `https://api.example.com/**` for a whole host.
- **`auth`** is the list of credentials the host attaches to each request the entry allows, including each redirect hop. It is a list even of one, `auth: [{ bearer: TOKEN }]`. A source that asks for two keys on one request lists both, each in its own place, and the host attaches every one. When several entries allow a URL, the most specific one's `auth` is attached. A module never holds a secret, and a request that sets any of the credentials' headers or query parameters itself is refused, as is a response that echoes any value the host attached.
- **No two credentials of an entry take one place.** At most one of `bearer`, `basic`, `oauth2` and a header named `Authorization`, because a request carries one `Authorization` header. No header or query parameter is named twice. An entry lists at most 8.
- **`local: true`** marks a host the connector may also reach at an address inside the operator's network. Only a local entry may be plain `http://`.
- **`requestsPerMinute`** paces every request the connector sends, from 1 through 600, 60 by default.

| `auth` | Attaches |
|--------|----------|
| `{ bearer: TOKEN }` | `Authorization: Bearer <TOKEN>` |
| `{ basic: { user: EMAIL, password: TOKEN } }` | `Authorization: Basic`, from the two names |
| `{ header: { name: X-Api-Key, secret: KEY } }` | That header |
| `{ query: { name: key, secret: KEY } }` | That query parameter |
| `{ oauth2: { tokenUrl, clientId, clientSecret, refreshToken } }` | A bearer token the host gets and refreshes from the token URL, which another entry must allow |

Each row is one item of the list. Two keys in two headers, as Datadog asks for:

```yaml
    - url: https://api.datadoghq.com/api/v2/usage/**
      auth:
        - header: { name: DD-API-KEY, secret: DD_API_KEY }
        - header: { name: DD-APPLICATION-KEY, secret: DD_APPLICATION_KEY }
```

Each name an `auth` uses is a declared secret, or, where it is not a credential such as `basic.user`, a declared setting.

**`secrets`** lists the credentials the operator stores with `rql connector secret set`, at most 32. Each is a name that matches `^[A-Z][A-Z0-9_]{0,63}$`, such as `TRACKER_TOKEN`, or a mapping of `name` with `note` and `link`, which say what the secret is and where to create it.

**`source.roots`** asks for local folders by name, which the operator chooses at install, as `source: { roots: { notes: { default: "~/notes", title: "My notes", note: "Reads every Markdown file under it." } } }`. An import then names a root, never a path, as `notes://notes`, and `fetch` reads the folder read-only through `this.source`. A root must be given a folder at install unless it says `optional: true`, as `pi: { default: "~/.pi/agent/sessions", optional: true }`. Mark a root optional when the connector is useful without it, such as one root for each of several tools a person may not all have. The operator may then leave it with no folder, and an import that names it is refused with the command that gives it one: `rql connector update <scheme> --source-root <name>=<absolute path>`. No call runs for a root with no folder, so `fetch` needs no code for that case.

**`inference: true`** declares that the connector asks the model through `this.llm`. The operator grants it with `--allow-inference`.

**`inferenceRequestsPerDay`** asks for the model requests each import may have answered in a UTC day, a whole number from 1 through 10,000,000, beside `inference: true`. Without it each import has 100,000. Ask for more only when a first run judges more records than that in a day: at 100,000 a day, 1,000,000 records take ten days. The install shows the number beside the inference grant. An ask up to 100,000 is covered by `--allow-inference` alone; a larger one the operator grants with `--allow-inference-requests <n>`, as asked or another number.

```yaml
inference: true
inferenceRequestsPerDay: 1000000
```

## Settings

```yaml
settings:
  - name: PROJECT
    note: The project key whose issues the import copies, such as PAY.
    required: true
  - name: PAGE_SIZE
    note: How many issues one request asks for.
    default: "50"
```

A setting is a value that is not a secret, read with `this.settings.get(name)`, at most 32 of them. Its name follows the rule for secret names, and never repeats a secret's. A `required` setting has no default, and an import of a connector that lacks its value waits, naming the command that gives it. A default is text, so quote a number. The operator gives a value at install with `--setting PROJECT=PAY`, and changes it with `rql connector setting set`.

## Functions

```yaml
functions:
  issue_status:
    description: Each issue's status and assignee, from what the import holds.
    parameters: [{ name: key, type: text }]
    returns: text
    batch: 100
  open_issues:
    description: The open issues of one project, live from the source.
    import: true
    parameters: [{ name: project, type: text }]
    returns:
      columns: [{ name: key, type: text }, { name: title, type: text }]
```

`functions` maps each function's name, lowercase with underscores, to its `description`, its `parameters`, and what it `returns`: a type, or `columns` for a table function. Types are `text`, `integer`, `number`, `boolean` and `json`. `batch`, 1 through 2,048, is how many argument rows one call of a scalar function takes. `import: true` makes a function take an import's URI first, as every function of a partitioned connector does. A connector with functions names `invoke` in `calls`, and the operator grants them with `--allow-functions`. In SQL each is `<scheme>_<name>`, with each hyphen of the scheme written as an underscore, such as `tracker_issue_status`, or `acme_crm_lookup` for a function `lookup` of the scheme `acme-crm`.

## Events

```yaml
calls: [parse, fetch, render, mapEvent]
secrets: [HOOK_KEY]
events:
  webhook:
    signature: { scheme: hmac-sha256, secret: HOOK_KEY, header: X-Hub-Signature-256, prefix: sha256= }
    headers: [X-GitHub-Event]
```

A stream whose protocol wants each frame acknowledged, such as Slack's Socket Mode:

```yaml
calls: [parse, fetch, render, openEvents, mapEvent]
events:
  stream: true
  ack: { path: envelope_id, reply: { envelope_id: "{{value}}" } }
```

The socket's own host needs a network entry, such as `https://wss-primary.slack.com/link/**`. When `openEvents` asks the source for the URL, as Slack's does with `apps.connections.open`, that method's entry declares the credential it takes, such as `[{ bearer: SLACK_APP_TOKEN }]`, beside the entry that gives every other method the bot's token.

`events.webhook` declares a public URL that delivers to the host. `signature` is `{ scheme: hmac-sha256, secret, header, prefix? }`, `{ scheme: slack-v0, secret }`, or absent, when the URL's path secret alone authenticates a request. `headers` lists up to 16 request headers passed to `mapEvent`. `events.stream: true` declares a socket the host holds, and needs `openEvents` and `mapEvent` in `calls`. `events.ack: { path, reply }`, beside `stream: true`, declares how the protocol acknowledges each frame: `path` is a dotted member path into the frame's JSON, such as `envelope_id`, of 1 to 8 names, and `reply` is the JSON the host sends back, of at most 4 KiB, with the string `"{{value}}"`, at most four times, where the value found at `path` goes. [handlers.md](handlers.md) says when it is sent. The operator grants a webhook with `--allow-webhook` and a stream with `--allow-stream`. A stream that acknowledges is granted with `--stream-ack <path> --stream-reply '<json>'` as well, matching the manifest.

## The package it is published as

`package` names the NuGet package `rql connector pack` writes, so a new version is one edit to the manifest. It describes the package and grants nothing: an install shows it nowhere and asks nothing of it.

```yaml
package:
  id: Acme.Connectors.Tracker
  version: 1.0.0
  authors: Acme
```

| Member | Holds |
|--------|-------|
| `id` | The package id: ASCII words of letters, digits and underscores joined by single dots or hyphens, at most 100 characters |
| `version` | One to four numeric segments, then an optional prerelease label, such as `1.0.0` or `1.2.3-preview.1`. It is normalized as NuGet normalizes it, so `1` is `1.0.0`. Quote one that YAML would read as a decimal, such as `'1.10'` |
| `authors` | Who publishes the package, at most 4,000 characters of visible text |

Each member is optional. `--id`, `--version` and `--authors` override their member for one pack, and a member that neither gives is refused, naming both places.

## What else travels with it

A package carries the manifest, the built module, and three optional things from the connector's folder:

| File | Holds |
|------|-------|
| `README.md` | What the connector reads and leaves out, which the operator reads before granting it |
| `help/**.md` | Help pages, served at `help:///connectors/installed/<scheme>/` once installed |
| `sql/*.sql` | Views and macros over the import's files, as [representation.md](representation.md#views) describes |

One help page has a special role. The [startup concept](representation.md#the-startup-concept) at `help/<scheme>.concept.md` introduces the connector beside its imported sources. The filename opts in. There is no manifest setting.
