#!/bin/bash
# RepoQL PreInvocation hook for Antigravity — flushes any queued hints/notices
# staged by PostToolUse hooks into injectSteps so the model sees them on its
# next turn. When nothing is queued, exits immediately with {}.
set -o pipefail
trap 'printf "{}\n"; exit 0' ERR

case "$0" in */*) script_dir=${0%/*} ;; *) script_dir=. ;; esac
script_dir=$(cd "$script_dir" && pwd)
. "$script_dir/json.sh"
. "$script_dir/agy-reply.sh"
. "$script_dir/queue.sh"

input=$(cat)
session=""
while IFS=$'\t' read -r name value; do
    case "$name" in
        conversationId) session=$value ;;
    esac
done < <(printf '%s' "$input" | json_leaves '^conversationId$')

if [ -z "$session" ]; then
    printf '{}\n'
    exit 0
fi

queued=$(queue_drain "$session")
if [ -n "$queued" ]; then
    agy_inject_reply "$queued"
else
    printf '{}\n'
fi
exit 0
