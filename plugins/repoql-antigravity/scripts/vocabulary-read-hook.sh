#!/bin/bash
# RepoQL PostToolUse (read_file/view_file) vocabulary hints hook for Antigravity.
# Antigravity PostToolUse does not pass tool output on stdin, so for native file
# reads we read the requested text slice from disk (up to 65,536 bytes), ask rql
# for vocabulary hints, and stage them for PreInvocation injection.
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
target=""
start_line=""
end_line=""
while IFS=$'\t' read -r name value; do
    case "$name" in
        conversationId) session=$value ;;
        cwd) input_cwd=$value ;;
        workspacePaths.0) input_ws0=$value ;;
        error) tool_error=$value ;;
        toolCall.args.Path|toolCall.args.AbsolutePath|toolCall.args.file_path|toolCall.args.path)
            [ -z "$target" ] && target=$value
            ;;
        toolCall.args.StartLine) start_line=$value ;;
        toolCall.args.EndLine) end_line=$value ;;
    esac
done < <(printf '%s' "$input" | json_leaves '^(conversationId|cwd|workspacePaths[.]0|error|toolCall[.]args[.](Path|AbsolutePath|file_path|path|StartLine|EndLine))$')

if [ -n "$tool_error" ] || [ -z "$session" ] || [ -z "$target" ]; then
    printf '{}\n'
    exit 0
fi

workspace=""
if [ -d "$input_cwd" ]; then
    workspace="$input_cwd"
elif [ -d "$input_ws0" ]; then
    workspace="$input_ws0"
fi

case "$target" in
    /*|[A-Za-z]:*) ;;
    *)
        if [ -n "$workspace" ]; then
            target="$workspace/$target"
        else
            printf '{}\n'
            exit 0
        fi
        ;;
esac

if [ ! -f "$target" ] || [ ! -r "$target" ] || [ ! -s "$target" ]; then
    printf '{}\n'
    exit 0
fi

# Skip obvious non-text / media / binary extensions.
lower_target=$(printf '%s' "$target" | LC_ALL=C tr '[:upper:]' '[:lower:]')
case "$lower_target" in
    *.png|*.jpg|*.jpeg|*.gif|*.webp|*.bmp|*.ico|*.pdf|*.mp3|*.mp4|*.mov|*.avi|*.wav|*.ogg|*.zip|*.gz|*.tar|*.tgz|*.7z|*.jar|*.wasm|*.exe|*.dll|*.so|*.dylib|*.bin|*.woff|*.woff2|*.ttf|*.otf|*.sqlite|*.db|*.duckdb)
        printf '{}\n'
        exit 0
        ;;
esac

# Skip files containing NUL bytes in the first 4 KiB.
nul_count=$(head -c 4096 "$target" 2>/dev/null | LC_ALL=C tr -cd '\000' | wc -c | tr -d ' ')
if [ "${nul_count:-0}" -gt 0 ]; then
    printf '{}\n'
    exit 0
fi

if [ -z "$workspace" ]; then
    workspace=$(dirname "$target" 2>/dev/null || true)
fi
if [ ! -d "$workspace" ]; then
    printf '{}\n'
    exit 0
fi

# Read the requested line range (if numeric and valid) or the head of the file,
# capped at 65,536 bytes to stay well within rql's 131,072 UTF-16 char limit.
# Guard sed against SIGPIPE under pipefail when head closes the pipe early.
text=""
case "$start_line:$end_line" in
    [0-9]*:[0-9]*)
        if [ "$start_line" -ge 1 ] 2>/dev/null && [ "$end_line" -ge "$start_line" ] 2>/dev/null; then
            text=$({ sed -n "${start_line},${end_line}p" "$target" 2>/dev/null || true; } | LC_ALL=C head -c 65536 | { iconv -c -f UTF-8 -t UTF-8 2>/dev/null || cat; })
        fi
        ;;
    [0-9]*:)
        if [ "$start_line" -ge 1 ] 2>/dev/null; then
            text=$({ sed -n "${start_line},\$p" "$target" 2>/dev/null || true; } | LC_ALL=C head -c 65536 | { iconv -c -f UTF-8 -t UTF-8 2>/dev/null || cat; })
        fi
        ;;
esac
if [ -z "$text" ]; then
    text=$(LC_ALL=C head -c 65536 "$target" 2>/dev/null | { iconv -c -f UTF-8 -t UTF-8 2>/dev/null || cat; })
fi

if [ -z "$text" ]; then
    printf '{}\n'
    exit 0
fi

cd "$workspace" || { printf '{}\n'; exit 0; }
if hints=$(printf '%s' "$text" | REPOQL_CWD="$workspace" rql vocabulary hints "$(literal_target "$target")" --session "$session" --limit 5 --max-chars 2000 2>/dev/null); then
    if [ -n "$hints" ]; then
        queue_push "$session" "vocabulary" "# RepoQL Vocabulary Hints"$'\n\n'"$hints"
    fi
fi

printf '{}\n'
exit 0
