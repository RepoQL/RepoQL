#!/bin/bash
# After a tool call, surface the concepts that govern the files it touched, so they arrive when an agent first meets a
# file and not when it edits one. rql reads the payload itself: it finds the files a shell command names, ranks the
# concepts, and shows each once per session. Hook failures report to stderr but must never disturb the call.
# concepts-contact-hook.ps1 is the same hook for Windows PowerShell.
set -o pipefail
trap 'printf "%s\n" "RepoQL concept hints: hook failed; continuing." >&2; exit 0' ERR

command -v rql >/dev/null 2>&1 || {
    printf '%s\n' 'RepoQL concept hints: rql is unavailable; continuing.' >&2
    exit 0
}

case "$0" in */*) script_dir=${0%/*} ;; *) script_dir=. ;; esac
script_dir=$(cd "$script_dir" && pwd)
. "$script_dir/json.sh"

# The session's project answers, not the folder a shell command last changed to: that one may be no repository at all,
# and asking there would start a host for it. Without a project folder there is nothing to ask.
project="${CLAUDE_PROJECT_DIR:-}"
[ -d "$project" ] || exit 0
cd "$project"

# Claude Code hands a hook its payload on a socket, which rql refuses to read, so cat turns it into a pipe. The payload
# never becomes an argument: a long command would not fit one.
if ! hints=$(cat | REPOQL_CWD="$project" rql concept contact --limit 3); then
    printf '%s\n' 'RepoQL concept hints: CLI failed; continuing.' >&2
    exit 0
fi
[ -n "$hints" ] || exit 0
json_context_reply PostToolUse "$hints"
exit 0
