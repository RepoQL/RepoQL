# RepoQL Uplink for ChatGPT and Codex

Your organization's shared RepoQL indexes, from one remote connection. Nothing is installed on your device.

An uplink is a RepoQL index your organization hosts. This plugin connects ChatGPT, or Codex, to the single endpoint that reaches every uplink your account can access. It can then search, read and explain your team's repositories without a clone.

This folder is the package submitted to OpenAI's plugin directory. It uses the portable plugin format: `plugin.json` and `mcp.json` at the root, with `skills/` and `assets/` beside them. For Claude, and for a Codex install from this repository, use [`repoql-uplink`](../repoql-uplink/README.md).

## What is in the package

| File | What it is |
|---|---|
| `plugin.json` | The manifest: listing text, links, icons, review test cases and release notes |
| `mcp.json` | One remote MCP server, `https://mcp.repoql.com/uplink`, with OAuth sign-in through `login.repoql.ai` |
| `skills/using-uplinks/` | How to choose an uplink and which tool answers which question. It is also the onboarding skill |
| `skills/troubleshooting-repoql/` | How to find which layer a failure belongs to, and who fixes it |
| `assets/` | The icon, as SVG and as a 512 px PNG |

The package has no hooks, no scripts and no local server. Every skill ships its full text.

## What it can do

It is read-only. Its tools are `uplinks`, `explore`, `read`, `query`, `explain` and `discover_vocabulary`. It reads code that has been pushed and indexed on an uplink. It cannot see uncommitted work or files on your device, import a repository, or change code.

## What leaves your device

Your questions, and the tool calls made to answer them, go to `https://mcp.repoql.com/uplink`, which relays each call to the uplink your organization hosts. Sign-in goes to `https://login.repoql.ai`. See [Your data](https://repoql.com/docs/your-data/) and the [privacy policy](https://repoql.com/privacy/).

## Build the ZIP

The manifest must sit at the root of the archive, so zip the folder's contents, not the folder:

```sh
cd plugins/repoql-uplink-chatgpt && zip -r ../../repoql-uplink.zip . -x README.md
```

Upload it at <https://platform.openai.com/plugins>. `tests/test_chatgpt_uplink_plugin.py` checks the manifest against the directory's published limits before you do.

## Before submitting

These are entered in OpenAI's dashboard or served by us. None of them belongs in the ZIP.

- **Domain verification.** The dashboard gives a token. `https://mcp.repoql.com/.well-known/openai-apps-challenge` must return it as plain text.
- **Reviewer account.** A RepoQL account that signs in with no extra step, in an organization with a connected uplink that holds sample repositories. The five positive test cases in `plugin.json` are written against "my default uplink", so that account needs a default uplink.
- **Demo recording.** A video walkthrough, at a link the reviewer can open.
- **Category.** `plugin.json` says `Developer Tools`. Change it if the dashboard's list names it differently.

## License

MIT. See [LICENSE](LICENSE).
