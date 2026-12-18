# RepoQL Uplink for ChatGPT and Codex

Use the plugin to ask questions about code your team has indexed. [See how Uplink works and what it costs](https://repoql.com/uplink/).

An uplink is a RepoQL index your organization hosts. This plugin connects ChatGPT, or Codex, to the single endpoint that reaches every uplink your account can access. It can then search, read and explain your team's repositories without a clone.

This folder is the package submitted to OpenAI's plugin directory. It uses the portable plugin format: `plugin.json` and `mcp.json` at the root, with `skills/` and `assets/` beside them. For Claude, and for a Codex install from this repository, use [`repoql-uplink`](../repoql-uplink/README.md).

## What is in the package

| File | What it is |
|---|---|
| `plugin.json` | The manifest: listing text, links, icons, review test cases and release notes |
| `mcp.json` | One remote MCP server, `https://mcp.repoql.com/uplink`, with OAuth sign-in through `login.repoql.ai` |
| `skills/using-uplinks/` | How to choose an uplink and which tool answers which question. It is also the onboarding skill |
| `skills/troubleshooting-repoql/` | How to find which layer a failure belongs to, and who fixes it |
| `assets/` | A 512 px PNG for the listing and composer |

The package has no hooks, no scripts and no local server. Every skill ships its full text.

## What it can do

It is read-only. Its tools are `uplinks`, `explore`, `read`, `query`, `explain` and `discover_vocabulary`. It reads code that has been pushed and indexed on an uplink. It cannot see uncommitted work or files on your device, import a repository, or change code.

## What leaves your device

Your questions, and the tool calls made to answer them, go to `https://mcp.repoql.com/uplink`, which relays each call to the uplink your organization hosts. The browser starts at [RepoQL sign-in](https://login.repoql.ai). Shared Uplink sign-ins go through the [RepoQL portal](https://portal.repoql.ai), which holds the connection request in a short-lived, signed cookie. Sign in with the account your organization invited. After sign-in, people on Free, the Individual trial or paid Individual can install RepoQL for a local coding agent or upgrade to Pro. Local use requires an agent running on your computer. Browser and phone chats use Uplink. Select **Continue to your assistant** to finish connecting. Pro and Enterprise go straight to WorkOS for authorization. WorkOS handles consent and returns you to the assistant. The guide receives a random connection reference and the wording to show for the plan. It receives no account identifiers or OAuth parameters. See [Your data](https://repoql.com/docs/your-data/) and the [privacy policy](https://repoql.com/privacy/).

## Build the ZIP

The manifest must sit at the root of the archive, so zip the folder's contents, not the folder:

```sh
cd plugins/repoql-uplink-chatgpt && zip -r ../../repoql-uplink.zip . -x README.md
```

Upload it at <https://platform.openai.com/plugins>. `tests/test_chatgpt_uplink_plugin.py` checks the manifest against the directory's published limits before you do.

## Before submitting

Check the [guide](https://repoql.com/uplink/) and the shared sign-in flow before uploading this version. Test both paths in the directory preview. With a Free or Individual account, check that the guide appears after sign-in and that Continue returns to WorkOS. With a Pro or Enterprise organization, check that sign-in skips the guide, consent returns to the assistant and asking “Which RepoQL uplinks can I access?” lists the expected team. Reconnect once to check the existing grant. The issuer, client registration, resource and token endpoint stay the same.

These are entered in OpenAI's dashboard or served by us. None of them belongs in the ZIP.

- **Domain verification.** The dashboard gives a token. `https://mcp.repoql.com/.well-known/openai-apps-challenge` must return it as plain text.
- **Reviewer account.** Use an account that signs in without an extra step and can access exactly one uplink. Keep that uplink connected and populate it with sample repositories that include a README and configuration code.
- **Demo recording.** A video walkthrough, at a link the reviewer can open.
- **Category.** `plugin.json` says `Developer Tools`. Change it if the dashboard's list names it differently.

## License

MIT. See [LICENSE](LICENSE).
