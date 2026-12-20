# RepoQL Uplink

The `repoql-uplink` MCP server connects to your organization's shared, remotely hosted RepoQL indexes — every file, symbol, and relationship already parsed and summarized without cloning locally. Nothing runs on this machine, the local working directory is not searched, and uncommitted edits are not in any uplink.

- **Start with `uplinks()`** — lists your organization, any sign-in default, and each accessible uplink with `connected` or `offline` and its source globs. Use names exactly as returned.
- **Route every call deliberately** — pass `uplink="<name>"` on every follow-up call (nothing is remembered between calls; omit only to use the sign-in default). Never guess between uplinks when the destination is unclear.
- **Start with `explore`** — give it `uriGlob` (from the uplink's sources, e.g. `github://owner/repo/**`), `keywords`, and a `question`. It ranks what exists by meaning and teaches you the repository's real names.
- **Then `read` exactly what matters** — `#symbol=Name`, `#line=40,80`, or a glob with a modifier: `=> structure` (signatures), `=> tree: headlines` (overview), `=> find: keywords`, `=> history`, `=> blame`.
- **`query`** runs DuckDB SQL over files, symbols, git, and parsed data — start with `SELECT uri, file_count FROM Filesystems ORDER BY uri` to orient.
- **`explain`** returns a scoped, cited answer from source; **`discover_vocabulary`** translates your words into the repository's real names.
- **Read-only remote scope**: `file:///` addresses the uplink host's own workspace, never this machine. Only `uplinks`, `explore`, `read`, `query`, `explain`, and `discover_vocabulary` are available on this connection.

A poor call costs ~1,500 tokens; a good one saves tens of thousands — experiment freely. If a tool fails, follow its error message, then read the `troubleshooting-repoql` skill.
