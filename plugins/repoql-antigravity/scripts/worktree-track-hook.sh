#!/bin/bash
# RepoQL PostToolUse (edit/write) worktree tracking hook for Antigravity.
# Records which git worktree this conversation edits in the background so edits
# are never slowed or blocked.
set -o pipefail
trap 'printf "{}\n"; exit 0' ERR

case "$0" in */*) script_dir=${0%/*} ;; *) script_dir=. ;; esac
script_dir=$(cd "$script_dir" && pwd)
. "$script_dir/json.sh"
. "$script_dir/agy-reply.sh"

agy_add_rql_to_path
command -v rql >/dev/null 2>&1 || {
    printf '{}\n'
    exit 0
}

input=$(cat)
session=""
input_cwd=""
input_ws0=""
tool_error=""
files=""
while IFS=$'\t' read -r name value; do
    case "$name" in
        conversationId) session=$value ;;
        cwd) input_cwd=$value ;;
        workspacePaths.0) input_ws0=$value ;;
        error) tool_error=$value ;;
        toolCall.args.*) files+="$value"$'\n' ;;
    esac
done < <(printf '%s' "$input" | json_leaves '^(conversationId|cwd|workspacePaths[.]0|error|toolCall[.]args[.](Path|TargetFile|AbsolutePath|file_path|path))$')

reading=""
if [ -d "$input_ws0" ]; then
    reading="$input_ws0"
elif [ -d "$input_cwd" ]; then
    reading="$input_cwd"
fi

if [ -n "$tool_error" ] || [ -z "$session" ] || [ -z "$reading" ]; then
    printf '{}\n'
    exit 0
fi

files=$(printf '%s' "$files" | sort -u)
if [ -z "$files" ]; then
    printf '{}\n'
    exit 0
fi

workspace="$reading"
[ -d "$input_cwd" ] && workspace="$input_cwd"

(
    cd "$reading" || exit 0
    count=0
    while IFS= read -r file; do
        [ -n "$file" ] || continue
        [ "$count" -lt 8 ] || break
        count=$((count + 1))
        case "$file" in
            /*|[A-Za-z]:*) ;;
            *) file="$workspace/$file" ;;
        esac
        REPOQL_CWD="$reading" rql worktree track "$file" --session "$session"
    done <<<"$files"
) </dev/null >/dev/null 2>&1 &

printf '{}\n'
exit 0
