#!/bin/bash
# RepoQL PostToolUse (run_command) worktree creation hook for Antigravity.
# After a shell command mentioning `worktree add`, asks rql for the mounted
# worktree URI and stages it for PreInvocation injection. Commands without
# `worktree add` return immediately without spawning rql.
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

input=$(cat)
session=""
input_cwd=""
input_ws0=""
tool_error=""
command=""
have_command=""
while IFS=$'\t' read -r name value; do
    case "$name" in
        conversationId) session=$value ;;
        cwd) input_cwd=$value ;;
        workspacePaths.0) input_ws0=$value ;;
        error) tool_error=$value ;;
        toolCall.args.CommandLine) command=$value; have_command=1 ;;
    esac
done < <(printf '%s' "$input" | json_leaves '^(conversationId|cwd|workspacePaths[.]0|error|toolCall[.]args[.]CommandLine)$')

if [ -n "$tool_error" ]; then
    printf '{}\n'
    exit 0
fi

# Fallback for multiline commands omitted by json_leaves.
if [ -z "$have_command" ]; then
    command=$(printf '%s' "$input" | json_text '^toolCall[.]args[.]CommandLine$'; printf x)
    command=${command%x}
fi

if [[ $command != *"worktree add"* ]]; then
    printf '{}\n'
    exit 0
fi

reading=""
if [ -d "$input_ws0" ]; then
    reading="$input_ws0"
elif [ -d "$input_cwd" ]; then
    reading="$input_cwd"
fi

if [ -z "$session" ] || [ -z "$reading" ]; then
    printf '{}\n'
    exit 0
fi

cd "$reading" || { printf '{}\n'; exit 0; }
if notice=$(REPOQL_CWD="$reading" rql worktree check --command "$command" --session "$session" </dev/null 2>/dev/null); then
    if [ -n "$notice" ]; then
        queue_push "$session" "worktree" "$notice"
    fi
fi

printf '{}\n'
exit 0
