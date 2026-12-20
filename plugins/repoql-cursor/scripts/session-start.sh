#!/bin/bash
# RepoQL sessionStart hook for Cursor — bootstrap the host if needed, export a
# PATH that finds rql to later hooks, and inject repository orientation.
# session-start.ps1 is the same hook for Windows; run-hook.cmd picks between them.
#
# Cursor reads snake_case JSON from stdout: additional_context joins the
# conversation's initial context and env reaches every later hook in the
# session. Cursor treats empty stdout as an invalid response and stderr as a
# failure, so every path prints one JSON object and nothing else. Delivery of
# additional_context races the first message (a known Cursor bug); the static
# rule in rules/ carries what must always arrive, so this context is a bonus.
trap 'printf "{}\n"; exit 0' ERR
exec 2>/dev/null

# Hooks may run with a minimal PATH; rql installs to ~/.local/bin.
export PATH="$HOME/.local/bin:$PATH"

case "$0" in */*) script_dir=${0%/*} ;; *) script_dir=. ;; esac
script_dir=$(cd "$script_dir" && pwd)
. "$script_dir/json.sh"

workspace="${CURSOR_PROJECT_DIR:-}"
[ -d "$workspace" ] || workspace="$PWD"
cd "$workspace" || { printf '{}\n'; exit 0; }

fresh_install=""
bootstrap_status=0
bootstrap_reason=""
if ! command -v rql >/dev/null 2>&1; then
    # A failed bootstrap prints why; exit 2 means another session is installing.
    if bootstrap_reason=$("$script_dir/bootstrap-rql.sh"); then
        fresh_install=1
    else
        bootstrap_status=$?
    fi
fi

ctx=""
if ! command -v rql >/dev/null 2>&1; then
    if [ "${REPOQL_NO_BOOTSTRAP:-0}" != "1" ]; then
        if [ "$bootstrap_status" = "2" ]; then
            ctx="# RepoQL: host install in progress"$'\n'
            ctx+="The RepoQL plugin is installed and another session is installing the rql binary right now, so RepoQL tools are not available in this session yet. Tell the user to reload the Cursor window in a minute; nothing needs installing by hand."$'\n'
        else
            ctx="# RepoQL: host not installed"$'\n'
            ctx+="The RepoQL plugin is installed but the rql binary is missing and ${bootstrap_reason:-automatic install failed}. Tell the user to install it manually, then reload the Cursor window:"$'\n'
            ctx+='  curl -fsSL https://downloads.repoql.ai/latest/install-rql.sh | bash'$'\n'
        fi
    fi
else
    ctx="# RepoQL: Repository Orientation"$'\n'
    if [ -n "$fresh_install" ]; then
        # Cursor starts MCP servers with the editor, before this hook installed rql.
        ctx+=$'\n'"rql was just installed (first session with this plugin). Cursor started its MCP servers before the install, so RepoQL's tools (explore, read, query, …) appear after the user runs \"Developer: Reload Window\". The host indexes this repository in the background, so the tools may need a moment before returning results."$'\n'
    else
        # Use a file instead of command substitution so a host inheriting stdout
        # cannot keep the hook open. Also avoid launching a host just for orientation.
        query_out=$(mktemp "${TMPDIR:-/tmp}/repoql-imports.XXXXXX" 2>/dev/null) || query_out=""
        guard=""
        command -v timeout >/dev/null 2>&1 && guard="timeout 30"
        query_ok=""
        workspace_repos=""
        imports=""
        # Every mounted source except the ones named in the WHERE clause, which the agent already knows or did not
        # ask for: the primary file:///, help, memory, and worktrees. A new kind of mount is listed by default, with
        # its kind in brackets. Each line also counts the concepts and vocab words the source carries. When that listing
        # does not answer, the roster below lists every source without kinds or counts and the orientation says what is
        # missing; it never narrows the list. The address column is uri from rql 1.7.20 and source_uri before it;
        # COLUMNS picks whichever the host has, so each query serves both.
        # The empty branch supplies a null column on older hosts. Show the approved line once per scheme.
        listing_sql="WITH repos AS (SELECT CASE WHEN kind = 'workspace' THEN 'workspace' ELSE 'import' END AS section, CASE WHEN kind NOT IN ('workspace', 'import') THEN kind END AS label, scheme, universal_concept, COLUMNS(c -> c IN ('uri', 'source_uri')) AS uri, concat_ws('/', scheme, nullif(authority, ''), nullif(trim(path_prefix, '/'), '')) AS memory FROM (SELECT * FROM Filesystems UNION ALL BY NAME SELECT CAST(NULL AS VARCHAR) AS universal_concept WHERE FALSE) mounts WHERE scheme NOT IN ('file', 'help', 'concept', 'vocabulary', 'worktree') AND coalesce(kind, '') NOT IN ('primary', 'worktree')), memory AS (SELECT uri FROM Files WHERE (uri LIKE 'concept:///%' AND extension = '.md' AND lower(name) <> 'readme.md') OR uri LIKE 'vocabulary:///%'), counts AS (SELECT r.section, r.label, r.uri, r.scheme, r.universal_concept, count(m.uri) FILTER (WHERE starts_with(m.uri, 'concept:///' || r.memory || '/')) AS concepts, count(m.uri) FILTER (WHERE starts_with(m.uri, 'vocabulary:///' || r.memory || '/')) AS words FROM repos r LEFT JOIN memory m ON starts_with(m.uri, 'concept:///' || r.memory || '/') OR starts_with(m.uri, 'vocabulary:///' || r.memory || '/') GROUP BY r.section, r.label, r.uri, r.scheme, r.universal_concept) SELECT section AS kind, uri || coalesce(' (' || nullif(concat_ws(', ', label, CASE WHEN concepts > 0 THEN concepts || ' concept' || CASE WHEN concepts = 1 THEN '' ELSE 's' END END, CASE WHEN words > 0 THEN words || ' vocab word' || CASE WHEN words = 1 THEN '' ELSE 's' END END), '') || ')', '') || CASE WHEN label = 'connector' AND universal_concept IS NOT NULL AND row_number() OVER (PARTITION BY scheme, label ORDER BY uri) = 1 THEN ' - ' || universal_concept ELSE '' END AS line FROM counts ORDER BY section, uri"
        # A host still starting or sweeping can take longer than the budget over the counted listing, and a host that
        # predates Filesystems.kind rejects it. Either way the roster still lists every mounted source: it names neither
        # kind nor universal_concept, so the oldest hosts answer it. rql says that no host is running only when its probe
        # finds none listening, so a busy host is never reported as down.
        roster_sql="SELECT 'import' AS kind, uri AS line FROM (SELECT scheme, COLUMNS(c -> c IN ('uri', 'source_uri')) AS uri FROM Filesystems) WHERE scheme NOT IN ('file', 'help', 'concept', 'vocabulary', 'worktree') ORDER BY uri"
        counted=""
        host_absent=""
        missing_why="the RepoQL host did not answer the full listing"
        [ -n "$query_out" ] || missing_why="this hook could not make a temporary file to hold the listing"
        if [ -n "$query_out" ]; then
            query_err="$query_out.err"
            if $guard rql query "$listing_sql" --timeout-ms 5000 --no-launch </dev/null >"$query_out" 2>"$query_err"; then
                query_ok=1
                counted=1
            else
                listing_status=$?
                if [ "$listing_status" = "124" ] || grep -q 'deadline' "$query_err" 2>/dev/null; then
                    missing_why="the RepoQL host is still starting or indexing and did not answer the full listing in time"
                fi
                if grep -q 'No host is running' "$query_err" 2>/dev/null; then
                    host_absent=1
                elif $guard rql query "$roster_sql" --timeout-ms 5000 --no-launch </dev/null >"$query_out" 2>/dev/null; then
                    query_ok=1
                fi
            fi
            rm -f "$query_err"
            workspace_repos=$(awk -F'\t' '$1 == "workspace" && $2 ~ /:\/\// { print $2 }' "$query_out" || true)
            imports=$(awk -F'\t' '$1 == "import" && $2 ~ /:\/\// { print $2 }' "$query_out" || true)
            rm -f "$query_out"
        fi
        if [ -n "$workspace_repos" ]; then
            ctx+=$'\n'"## Workspace Repositories"$'\n'
            ctx+="This workspace is a directory of repositories. Each answers to its own URI below; file:/// is only the loose files at the top level."$'\n'"$workspace_repos"$'\n'
        fi
        ctx+=$'\n'"## Imported Repositories"$'\n'
        if [ -n "$imports" ]; then
            ctx+="Use these URIs directly with read / explore / query:"$'\n'"$imports"$'\n'
            if [ -z "$counted" ]; then
                ctx+="(Kinds and concept and vocab word counts are missing: $missing_why.)"$'\n'
            fi
        elif [ -n "$query_ok" ]; then
            ctx+="(none)"$'\n'
        elif [ -n "$host_absent" ]; then
            ctx+="(not checked — the RepoQL host was not running)"$'\n'
        else
            ctx+="(not listed — $missing_why. This orientation names no imports, though there may be some: query Filesystems for them.)"$'\n'
        fi
        ctx+="Use the import tool whenever you like to add more."$'\n'
    fi
    uplink_context=""
    if uplink_context=$(rql uplinks </dev/null); then
        ctx+=$'\n'"## Accessible Uplinks"$'\n'"$uplink_context"$'\n'
    else
        ctx+=$'\n'"## Accessible Uplinks"$'\n'"(not checked — run rql uplinks to discover account access)"$'\n'
    fi
    ctx+=$'\n'"## Concepts"$'\n'"concept:///** holds the concepts of this repository and its imports."$'\n'
fi

# The host maintains .cursor/rules/repoql-concepts.g.mdc, an always-applied rule
# carrying the same index; inject the readme only when that rule is absent.
if [ ! -f "$workspace/.cursor/rules/repoql-concepts.g.mdc" ]; then
    for candidate in ".repoql/concepts/readme.md" ".repoql/concepts/README.md"; do
        if [ -f "$workspace/$candidate" ]; then
            [ -n "$ctx" ] && ctx+=$'\n'
            ctx+="## Repository Concepts Index ($candidate)"$'\n\n'"$(cat "$workspace/$candidate")"$'\n'
            break
        fi
    done
fi

output="{\"env\":{\"PATH\":$(json_string "$PATH")}" || { printf '{}\n'; exit 0; }
if [ -n "$ctx" ]; then
    output+=",\"additional_context\":$(json_string "$ctx")" || { printf '{}\n'; exit 0; }
fi
printf '%s}\n' "$output"
exit 0
