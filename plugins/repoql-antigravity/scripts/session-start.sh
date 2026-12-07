#!/bin/bash
# RepoQL SessionStart hook for Antigravity — bootstrap the rql host if needed,
# inject repository orientation, and load .repoql/concepts/README.md when not
# already imported by AGENTS.md or GEMINI.md.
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
launch_path="$PATH"
agy_add_rql_to_path

fresh_install=""
bootstrap_status=0
bootstrap_reason=""
if ! command -v rql >/dev/null 2>&1; then
    if bootstrap_reason=$(REPOQL_LAUNCH_PATH="$launch_path" "$script_dir/bootstrap-rql.sh"); then
        fresh_install=1
    else
        bootstrap_status=$?
    fi
    [ -n "$fresh_install" ] && sleep 3
fi

ctx=""
notice=""
if ! command -v rql >/dev/null 2>&1; then
    if [ "${REPOQL_NO_BOOTSTRAP:-0}" != "1" ]; then
        if [ "$bootstrap_status" = "2" ]; then
            ctx="# RepoQL: host install in progress"$'\n'
            ctx+="The RepoQL plugin is installed and the rql binary is still downloading in the background, so RepoQL tools are not available yet. They appear in this session when the download finishes if the repoql MCP server is connected; otherwise tell the user to refresh it from Additional Options (...) > MCP Servers, or start a new session in a minute. Nothing needs installing by hand."$'\n'
            notice="RepoQL is still downloading \`rql\` (about 180 MB). Its tools appear when the download finishes; if they do not, refresh \`repoql\` in **MCP Servers**."
        else
            ctx="# RepoQL: host not installed"$'\n'
            ctx+="The repoql plugin is installed but the rql binary is missing and ${bootstrap_reason:-automatic install failed}. Tell the user to install it manually and start a new session:"$'\n'
            ctx+='  macOS/Linux:        curl -fsSL https://downloads.repoql.ai/latest/install-rql.sh | bash'$'\n'
            ctx+='  Windows PowerShell: irm https://downloads.repoql.ai/latest/install-rql.ps1 | iex'$'\n'
            notice="RepoQL could not install \`rql\`: ${bootstrap_reason:-automatic install failed}. Install it manually, then start a new session: \`curl -fsSL https://downloads.repoql.ai/latest/install-rql.sh | bash\`"
        fi
    fi
else
    ctx="# RepoQL: Repository Orientation"$'\n'
    if [ -n "$workspace" ]; then
        ctx+="Workspace: $workspace (pass workspace=\"$workspace\" or run command(\"host switch '$workspace'\") if repoql_repoql reports a different directory or 'not a workspace')."$'\n'
    fi
    if [ -n "$fresh_install" ]; then
        installed_in=$(command -v rql)
        installed_in=${installed_in%/*}
        case "$installed_in" in "$HOME"/*) installed_in="~${installed_in#"$HOME"}" ;; esac
        notice="RepoQL installed \`rql\` to \`$installed_in\`."
        ctx+=$'\n'"rql was just installed (first session with this plugin). The host indexes this repository in the background, so RepoQL tools may need a moment before returning results. If the RepoQL MCP tools are unavailable, refresh the repoql server from Additional Options (...) > MCP Servers or start a new session."$'\n'
    elif [ -n "$workspace" ]; then
        query_out=$(mktemp "${TMPDIR:-/tmp}/repoql-imports.XXXXXX" 2>/dev/null) || query_out="${TMPDIR:-/tmp}/repoql-imports.$$"
        guard=""
        command -v timeout >/dev/null 2>&1 && guard="timeout 30"
        query_ok=""
        listing_sql="WITH repos AS (SELECT CASE WHEN kind = 'workspace' THEN 'workspace' ELSE 'import' END AS section, CASE WHEN kind NOT IN ('workspace', 'import') THEN kind END AS label, COLUMNS(c -> c IN ('uri', 'source_uri')) AS uri, concat_ws('/', scheme, nullif(authority, ''), nullif(trim(path_prefix, '/'), '')) AS memory FROM Filesystems WHERE scheme NOT IN ('file', 'help', 'concept', 'vocabulary', 'worktree') AND coalesce(kind, '') NOT IN ('primary', 'worktree')), memory AS (SELECT uri FROM Files WHERE (uri LIKE 'concept:///%' AND extension = '.md' AND lower(name) <> 'readme.md') OR uri LIKE 'vocabulary:///%'), counts AS (SELECT r.section, r.label, r.uri, count(m.uri) FILTER (WHERE starts_with(m.uri, 'concept:///' || r.memory || '/')) AS concepts, count(m.uri) FILTER (WHERE starts_with(m.uri, 'vocabulary:///' || r.memory || '/')) AS words FROM repos r LEFT JOIN memory m ON starts_with(m.uri, 'concept:///' || r.memory || '/') OR starts_with(m.uri, 'vocabulary:///' || r.memory || '/') GROUP BY r.section, r.label, r.uri) SELECT section AS kind, uri || coalesce(' (' || nullif(concat_ws(', ', label, CASE WHEN concepts > 0 THEN concepts || ' concept' || CASE WHEN concepts = 1 THEN '' ELSE 's' END END, CASE WHEN words > 0 THEN words || ' vocab word' || CASE WHEN words = 1 THEN '' ELSE 's' END END), '') || ')', '') AS line FROM counts ORDER BY section, uri"
        legacy_sql="SELECT 'import' AS kind, uri AS line FROM (SELECT COLUMNS(c -> c IN ('uri', 'source_uri')) AS uri FROM Filesystems) WHERE uri LIKE 'github://%' ORDER BY uri"
        if ( cd "$workspace" && REPOQL_CWD="$workspace" $guard rql query "$listing_sql" --timeout-ms 5000 --no-launch </dev/null >"$query_out" 2>/dev/null ) \
            || ( cd "$workspace" && REPOQL_CWD="$workspace" $guard rql query "$legacy_sql" --timeout-ms 5000 --no-launch </dev/null >"$query_out" 2>/dev/null ); then
            query_ok=1
        fi
        workspace_repos=$(awk -F'\t' '$1 == "workspace" && $2 ~ /:\/\// { print $2 }' "$query_out" 2>/dev/null || true)
        imports=$(awk -F'\t' '$1 == "import" && $2 ~ /:\/\// { print $2 }' "$query_out" 2>/dev/null || true)
        rm -f "$query_out"
        if [ -n "$workspace_repos" ]; then
            ctx+=$'\n'"## Workspace Repositories"$'\n'
            ctx+="This workspace is a directory of repositories. Each answers to its own URI below; file:/// is only the loose files at the top level."$'\n'"$workspace_repos"$'\n'
        fi
        ctx+=$'\n'"## Imported Repositories"$'\n'
        if [ -n "$imports" ]; then
            ctx+="Use these URIs directly with read / explore / query:"$'\n'"$imports"$'\n'
        elif [ -n "$query_ok" ]; then
            ctx+="(none)"$'\n'
        else
            ctx+="(not checked — the RepoQL host was not running)"$'\n'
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
