#!/bin/bash
# RepoQL PostToolUse (edit/write) concept hints hook for Antigravity.
# Queries rql for concept:// invariants relevant to the edited file and stages
# them for PreInvocation injection, keeping edits permission-neutral and fail-open.
set -o pipefail
trap 'printf "{}\n"; exit 0' ERR

case "$0" in */*) script_dir=${0%/*} ;; *) script_dir=. ;; esac
script_dir=$(cd "$script_dir" && pwd)
. "$script_dir/json.sh"
. "$script_dir/agy-reply.sh"
. "$script_dir/queue.sh"

agy_add_rql_to_path
command -v rql >/dev/null 2>&1 || {
    printf '{}\n'
    exit 0
}

literal_target() {
    local path=$1
    path=${path//\*/%2A}
    path=${path//\?/%3F}
    path=${path//\[/%5B}
    path=${path//\{/%7B}
    path=${path//;/%3B}
    printf '%s' "$path"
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

if [ -n "$tool_error" ] || [ -z "$session" ]; then
    printf '{}\n'
    exit 0
fi

files=$(printf '%s' "$files" | sort -u)
if [ -z "$files" ]; then
    printf '{}\n'
    exit 0
fi

workspace=""
if [ -d "$input_cwd" ]; then
    workspace="$input_cwd"
elif [ -d "$input_ws0" ]; then
    workspace="$input_ws0"
else
    IFS= read -r first_file <<<"$files"
    first_dir=$(dirname "$first_file" 2>/dev/null || true)
    [ -d "$first_dir" ] && workspace="$first_dir"
fi

if [ -z "$workspace" ]; then
    printf '{}\n'
    exit 0
fi

cd "$workspace" || { printf '{}\n'; exit 0; }

context=""
remaining=5
file_count=0
while IFS= read -r file; do
    [ -n "$file" ] || continue
    [ "$file_count" -lt 8 ] || break
    file_count=$((file_count + 1))
    if ! hints=$(REPOQL_CWD="$workspace" rql concept hints "$(literal_target "$file")" --session "$session" --limit "$remaining" </dev/null 2>/dev/null); then
        continue
    fi
    count=0
    while IFS= read -r line; do
        case "$line" in [a-z]*://*$'\t'*) count=$((count + 1)) ;; esac
    done <<<"$hints"
    [ "$count" -gt 0 ] || continue
    [ -z "$context" ] || context+=$'\n\n'
    context+="$hints"
    remaining=$((remaining - count))
    [ "$remaining" -gt 0 ] || break
done <<<"$files"

if [ -n "$context" ]; then
    queue_push "$session" "concepts" "# RepoQL Concept Invariants (relevant to edited file)"$'\n\n'"$context"
fi

printf '{}\n'
exit 0
