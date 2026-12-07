# RepoQL

The `repoql` MCP server is a pre-built structural index of this repository — every file, symbol, and relationship parsed and summarized. Survey a thousand files for about 1,500 tokens instead of grepping and opening dozens.

- **Start with `explore`** — give it `uriGlob` (e.g. `file:///src/**`), `keywords`, and a `question`. It ranks what exists by meaning and teaches you the repository's real names. Prefer it to grep when you don't yet know the exact token.
- **Then `read` exactly what matters** — `file:///src/Auth.cs#symbol=Login`, `#line=40,80`, or a glob with a modifier: `=> structure` (signatures), `=> tree: headlines` (overview), `=> find: keywords`, `=> history`, `=> blame`.
- **`query`** runs DuckDB SQL over files, symbols, git, and parsed data — for counting, listing, and joining.
- **`explain`** delegates a scoped question and returns a cited answer. For RepoQL's own commands, SQL views/macros, formats, and installed connector docs, run `explain(uriGlob="help:///**", keywords="...", question="...")` instead of browsing `help:///` manually. **`discover_vocabulary`** (or `list_vocabulary`) maps your words to this repository's names when results come back weak.
- `github://owner/repo/**` reaches imported repositories and `<scheme>://**` (double slash, e.g. `feedback://**`, `costs://**`, `reddit://**`, `cve://**`, `recall://**`) reaches installed connectors; `import` adds more. `help:///**` holds RepoQL's own docs.
- `concept:///**` holds this repository's invariants. Record a hard-won one with `capture_concept`.
- **Workspace binding in Antigravity**: `repoql_repoql` runs as a shared global MCP server whose default `cwd` is the plugin folder. If a RepoQL call reports `not a workspace` or answers for a different repository, pass `workspace="<absolute-project-path>"` on the call (or run `command(command="host switch '<absolute-project-path>'")`).

A poor call costs ~1,500 tokens; a good one saves tens of thousands — experiment freely. If a RepoQL tool fails, follow its error message, then read the `troubleshooting-repoql` skill.
