---
name: installing-connectors
description: "Install a connector that already exists and import a source through it, so the source's records can be searched in RepoQL. Use when asked to install, set up or enable a connector, for example 'install the Jira connector', 'set up this .nupkg', 'connect our Zendesk' when a connector for it exists, to add another account of an installed connector, to update or remove one, or when an import is waiting for a credential or has failed. Not for writing or changing a connector: that is the writing-connectors skill."
---

# Install a connector

Installing a connector is a grant. It says which hosts the connector may send any request to, with which secrets, and which folders of this machine it may read. A connector can also ask to show agents one line at session start wherever it is imported. Review the exact words with the person. A change to that line needs their approval again. The commands are short, and `help:///connectors/installing.md` has every flag. This skill is about whose decision each step is.

## Three decisions that are the person's

| Decision | Why it is theirs | What you do |
|----------|------------------|-------------|
| The grant | The flags are the consent: whoever states them approves. A granted host may be sent any request, including one that changes data at the source, with any granted secret. The author's notes are not checked and limit nothing | Run the install with no flags, so the person is shown the request and answers it themselves. Do not state the grant for them |
| A secret's value | A value in a conversation or on a command line is in a transcript | Give them the `secret set` command to run. Never ask for the value |
| A folder | The connector may read every file under a source root and send it to any granted host | Ask which folder, and suggest the smallest one that holds what it should read. A root the request marks optional may be left out, and `rql connector update <scheme> --source-root <name>=<absolute path>` adds it later |

## The path

1. **See what is there.** `rql import schemes` lists each installed connector with an example URI. A connector that is already installed needs no second install: a second account is a second import.
2. **Find what an install takes.** A package file, `.nupkg`, or a package id with `--source <feed>`. The person's own `rql` command reads a package wherever it is; your tool call reads only one inside the workspace or a worktree of its repository. A `.ts` file is refused: it is tested and packed first, which `help:///connectors/authoring.md` covers.
3. **Let the person answer the request.** `rql connector readme <package>` prints what the author says it reads and leaves out. Then run `rql connector install <package>` with no flags. A page opens in the person's browser that shows everything the connector asks for, and the command waits up to ten minutes for their answer. Tell them it is there. They approve on the page, and you have stated nothing.
   - If no page can open, nothing is installed, and the reply lists what the connector asks for. Give the person the same command to run in their own terminal, where rql asks them and a typed `yes` grants exactly what was shown.
   - The flags, such as `--allow-host`, are for a machine nobody sits at: a CI job, a container, a host behind an uplink. There the grant was decided beforehand by a person and is written into the script. Do not use them to answer for a person who is present.
4. **Say what to look at.** Each host, and whether it is a wildcard or a local host. Each secret. Each folder. A request that is wider than the readme explains is a reason to stop and ask the author.
5. **Hand over the secret.** Give them `rql connector secret set <scheme> <NAME>`, which reads the value with the input hidden. A connector installed with `--partitioned` keeps a value for each account, so the command also takes `--for <uri>`. Tell them to create a credential that can only read: the grant cannot hold a connector to reading, so the credential must.
6. **Import.** `rql import <uri>`, with the URI in the form `rql import schemes` shows. The command returns at once and the import's first pass follows. Files appear as each render publishes them.
7. **Check it arrived.** `rql import list` shows each import's state, what its pipeline is doing, and the command that ends a wait. If it stalls, query the host's automatic `watch.connector_open` view using `help:///connectors/telemetry.md`. Once published, check indexing and semantic readiness with `rql host status "tracker://acme/**"` using the actual import root. Read `help:///connectors/installed/<scheme>/`, ask a real question through `explore` and follow the result with `read` to verify the source citation.

## Later

| The change | What to know |
|------------|--------------|
| A new version that asks for more | It is stored as pending and the old version keeps running. It is a new grant, and theirs as the first was. The refusal lists only what is missing, and ends with the command that adds just that, such as `rql connector update costs --allow-functions`: flags add to what the connector has. Show the person the list, and let them run that command, or run `rql connector install <package>` with no flags so the page shows them only what is new |
| A new version that asks for the same or less | `rql connector update <scheme> <package>` applies it at once |
| The model's daily limit is spent | `rql import list` shows `model: <answered> of <limit> requests answered today (UTC)`, the requests owed an answer, and once the limit is spent, when it resets at the next UTC midnight. The import waits, and is not stuck. Raising it spends more of the person's plan, so it is theirs to decide: `rql connector update <scheme> --allow-inference-requests <n>`, from 1 to 10,000,000, lower or higher than the 100,000 every import has. A raised limit takes effect at once: the requests the spent one deferred to midnight are asked again in the next turn |
| Taking a grant away | `rql connector update <scheme> --replace-envelope <every flag to keep>`. Flags without `--replace-envelope` only add |
| Removing a connector | `rql connector remove <scheme>` deletes its stored secret values. Its imports keep their files until `rql unimport <uri>` |
| An install that is refused before anything is read | Only a caller on this machine installs. A call over an uplink or the HTTP listener is refused |

`help:///connectors/installing.md#import-and-what-an-import-says` has what an import says and what ends a wait. `rql import <uri>` of an imported source starts a pass at once.
