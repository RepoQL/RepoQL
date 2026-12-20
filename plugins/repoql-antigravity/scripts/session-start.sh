#!/bin/bash
# RepoQL SessionStart hook for Antigravity — inject repository orientation and
# load .repoql/concepts/README.md when not already imported by AGENTS.md or
# GEMINI.md. Never downloads or installs binaries; if rql is missing, tells the
# user how to install it explicitly.
#
# Always exits 0 with valid JSON so a missing rql, a down host, or an unindexed
# repo never blocks a session.
trap 'printf "{}\n"; exit 0' ERR

case "$0" in */*) script_dir=${0%/*} ;; *) script_dir=. ;; esac
script_dir=$(cd "$script_dir" && pwd)
. "$script_dir/json.sh"
. "$script_dir/agy-reply.sh"

input=$(cat)
input_cwd=""
input_ws0=""
while IFS=$'\t' read -r name value; do
    case "$name" in
        cwd) input_cwd=$value ;;
        workspacePaths.0) input_ws0=$value ;;
    esac
done < <(printf '%s' "$input" | json_leaves '^(cwd|workspacePaths[.]0)$')

workspace=""
if [ -d "$input_cwd" ]; then
    workspace="$input_cwd"
elif [ -d "$input_ws0" ]; then
    workspace="$input_ws0"
fi

# Hooks may run with a minimal PATH; rql installs to ~/.local/bin on macOS/Linux
# and %LOCALAPPDATA%\rql on Windows.
agy_add_rql_to_path

ctx=""
notice=""
if ! command -v rql >/dev/null 2>&1; then
    ctx="# RepoQL: host not installed"$'\n'
    ctx+="The repoql plugin is installed, but the rql binary was not found on PATH. RepoQL does not install binaries automatically. Tell the user to install rql and then refresh the repoql MCP server or start a new session:"$'\n'
    ctx+='  macOS/Linux:        curl -fsSL https://downloads.repoql.ai/latest/install-rql.sh | bash'$'\n'
    ctx+='  Windows PowerShell: irm https://downloads.repoql.ai/latest/install-rql.ps1 | iex'$'\n'
    notice="RepoQL needs the \`rql\` CLI installed before its tools can run. Install it with \`curl -fsSL https://downloads.repoql.ai/latest/install-rql.sh | bash\` (or \`irm https://downloads.repoql.ai/latest/install-rql.ps1 | iex\` on Windows), then refresh \`repoql\` in **MCP Servers** or start a new session."
else
    ctx="# RepoQL: Repository Orientation"$'\n'
    if [ -n "$workspace" ]; then
        ctx+="Workspace: $workspace (pass workspace=\"$workspace\" or run command(\"host switch '$workspace'\") if repoql_repoql reports a different directory or 'not a workspace')."$'\n'
    fi
    if [ -n "$workspace" ]; then
        query_out=$(mktemp "${TMPDIR:-/tmp}/repoql-imports.XXXXXX" 2>/dev/null) || query_out=""
        guard=""
        command -v timeout >/dev/null 2>&1 && guard="timeout 30"
        query_ok=""
        workspace_repos=""
        imports=""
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
            if ( cd "$workspace" && REPOQL_CWD="$workspace" $guard rql query "$listing_sql" --timeout-ms 5000 --no-launch </dev/null >"$query_out" 2>"$query_err" ); then
                query_ok=1
                counted=1
            else
                listing_status=$?
                if [ "$listing_status" = "124" ] || grep -q 'deadline' "$query_err" 2>/dev/null; then
                    missing_why="the RepoQL host is still starting or indexing and did not answer the full listing in time"
                fi
                if grep -q 'No host is running' "$query_err" 2>/dev/null; then
                    host_absent=1
                elif ( cd "$workspace" && REPOQL_CWD="$workspace" $guard rql query "$roster_sql" --timeout-ms 5000 --no-launch </dev/null >"$query_out" 2>/dev/null ); then
                    query_ok=1
                fi
            fi
            rm -f "$query_err"
            workspace_repos=$(awk -F'\t' '$1 == "workspace" && $2 ~ /:\/\// { print $2 }' "$query_out" 2>/dev/null || true)
            imports=$(awk -F'\t' '$1 == "import" && $2 ~ /:\/\// { print $2 }' "$query_out" 2>/dev/null || true)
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
    if uplink_context=$(rql uplinks </dev/null 2>/dev/null); then
        ctx+=$'\n'"## Accessible Uplinks"$'\n'"$uplink_context"$'\n'
    else
        ctx+=$'\n'"## Accessible Uplinks"$'\n'"(not checked — run rql uplinks to discover account access)"$'\n'
    fi
    ctx+=$'\n'"## Concepts"$'\n'"concept:///** holds the concepts of this repository and its imports."$'\n'
fi

# Inject .repoql/concepts/README.md unless AGENTS.md or GEMINI.md already
# imports it (Antigravity loads AGENTS.md and GEMINI.md, not CLAUDE.md).
concepts_readme=""
concepts_relative=""
if [ -n "$workspace" ]; then
    already_imported=""
    for doc in "AGENTS.md" "GEMINI.md"; do
        if [ -f "$workspace/$doc" ] && grep -Eq '(^[[:space:]]*@\.repoql/concepts/(README|readme)\.md[[:space:]]*$|@\[[^]]*\]\([^)]*\.repoql/concepts/(README|readme)\.md\))' "$workspace/$doc" 2>/dev/null; then
            already_imported=1
            break
        fi
    done
    if [ -z "$already_imported" ]; then
        for candidate in ".repoql/concepts/readme.md" ".repoql/concepts/README.md"; do
            if [ -f "$workspace/$candidate" ]; then
                concepts_readme=$(cat "$workspace/$candidate" 2>/dev/null)
                concepts_relative="$candidate"
                break
            fi
        done
    fi
fi

if [ -n "$concepts_relative" ]; then
    [ -n "$ctx" ] && ctx+=$'\n'
    ctx+="## Repository Concepts Index ($concepts_relative)"$'\n\n'"$concepts_readme"$'\n'
fi

agy_inject_reply "$ctx" "$notice"
exit 0
