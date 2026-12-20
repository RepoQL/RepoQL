#!/bin/bash
# RepoQL SessionStart hook — inject repository orientation, and load
# .repoql/concepts/readme.md when CLAUDE.md does not import it.
#
# SessionStart injects only the JSON hookSpecificOutput.additionalContext;
# plain stdout is NOT added to the agent's context, so the orientation is built
# into one string and emitted as that envelope. Always exits 0 so a missing
# rql, a host that is down, or an unindexed repo never blocks the session.
#
# The plugin never downloads or installs rql. When it is missing, this hook
# tells the agent how the user can install it, and tells the user the same as
# the reply's systemMessage.
trap 'exit 0' ERR

case "$0" in */*) script_dir=${0%/*} ;; *) script_dir=. ;; esac
script_dir=$(cd "$script_dir" && pwd)
. "$script_dir/json.sh"

workspace="$PWD"
input_cwd=$(json_leaves '^cwd$' 2>/dev/null | cut -f2)
[ -d "$input_cwd" ] && workspace="$input_cwd"

# Hooks may run with a minimal PATH; rql installs to ~/.local/bin on
# macOS/Linux and %LOCALAPPDATA%\rql on Windows (hooks run under Git Bash
# there, whose inherited PATH may predate the installer's registry entry).
export PATH="$HOME/.local/bin:$PATH"
case "$(uname -s)" in
    CYGWIN*|MSYS*|MINGW*)
        if [ -n "$LOCALAPPDATA" ] && command -v cygpath >/dev/null 2>&1; then
            export PATH="$(cygpath -u "$LOCALAPPDATA")/rql:$PATH"
        fi
        ;;
esac

ctx=""
notice=""
if ! command -v rql >/dev/null 2>&1; then
    ctx="# RepoQL: rql is not installed"$'\n'
    ctx+="The repoql plugin is installed, but the rql binary it runs is not, so RepoQL tools are unavailable. The plugin never installs it on its own. If the user wants RepoQL, ask them before installing, because installing means accepting the RepoQL Customer Terms (https://repoql.com/terms/2026-09-11/). With their yes, run the installer for their platform:"$'\n'
    ctx+='  macOS/Linux:        curl -fsSL https://downloads.repoql.ai/latest/install-rql.sh | bash'$'\n'
    ctx+='  Windows PowerShell: irm https://downloads.repoql.ai/latest/install-rql.ps1 | iex'$'\n'
    ctx+="On macOS and Linux the RepoQL tools appear in this session when the install finishes. Otherwise, tell the user to reconnect repoql from /mcp or to start a new session."$'\n'
    notice="RepoQL needs its rql binary, which the plugin does not install. Ask Claude to install it, or run: curl -fsSL https://downloads.repoql.ai/latest/install-rql.sh | bash"
else
    ctx="# RepoQL: Repository Orientation"$'\n'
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
    uplink_context=""
    if uplink_context=$(rql uplinks </dev/null 2>/dev/null); then
        ctx+=$'\n'"## Accessible Uplinks"$'\n'"$uplink_context"$'\n'
    else
        ctx+=$'\n'"## Accessible Uplinks"$'\n'"(not checked — run rql uplinks to discover account access)"$'\n'
    fi
    ctx+=$'\n'"## Concepts"$'\n'"concept:///** holds the concepts of this repository and its imports."$'\n'
fi

# The host adds the line @.repoql/concepts/README.md to CLAUDE.md, and Claude Code
# loads the index through that import; inject the readme only when the import is
# absent. The line counts when it stands alone, as the host's own check reads it.
concepts_readme=""
concepts_relative=""
if ! grep -Eq '^[[:space:]]*@\.repoql/concepts/(README|readme)\.md[[:space:]]*$' "$workspace/CLAUDE.md" 2>/dev/null; then
    for candidate in ".repoql/concepts/readme.md" ".repoql/concepts/README.md"; do
        if [ -f "$workspace/$candidate" ]; then
            concepts_readme=$(cat "$workspace/$candidate" 2>/dev/null)
            concepts_relative="$candidate"
            break
        fi
    done
fi

if [ -n "$concepts_relative" ]; then
    [ -n "$ctx" ] && ctx+=$'\n'
    ctx+="## Repository Concepts Index ($concepts_relative)"$'\n\n'"$concepts_readme"$'\n'
fi

[ -n "$ctx" ] || exit 0
if [ -n "$notice" ]; then
    printf '{"systemMessage":%s,"hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":%s}}\n' \
        "$(json_string "$notice")" "$(json_string "$ctx")"
else
    json_context_reply SessionStart "$ctx"
fi
exit 0
