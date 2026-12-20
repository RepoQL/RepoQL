# Antigravity hook reply and PATH helpers — sourced, never run directly.
# Requires json.sh to be sourced first.

# Put the canonical rql install directories on PATH (hooks may run with a minimal PATH).
agy_add_rql_to_path() {
    export PATH="$HOME/.local/bin:$PATH"
    case "$(uname -s)" in
        CYGWIN*|MSYS*|MINGW*)
            if [ -n "${LOCALAPPDATA:-}" ] && command -v cygpath >/dev/null 2>&1; then
                export PATH="$(cygpath -u "$LOCALAPPDATA")/rql:$PATH"
            fi
            ;;
    esac
}

# Print an Antigravity injectSteps reply for SessionStart / PreInvocation / PostInvocation.
# Usage: agy_inject_reply <model_system_message> [user_markdown_notice]
agy_inject_reply() {
    local ctx=$1
    local notice=${2:-}
    local steps=""
    if [ -n "$ctx" ]; then
        local enc_ctx
        enc_ctx=$(json_string "$ctx") || return 1
        steps="{\"systemMessage\":{\"systemMessage\":${enc_ctx}}}"
    fi
    if [ -n "$notice" ]; then
        local enc_notice
        enc_notice=$(json_string "$notice") || return 1
        local notice_step="{\"systemMessage\":{\"systemMessage\":\"\",\"metadata\":{\"user_markdown\":${enc_notice}}}}"
        if [ -n "$steps" ]; then
            steps="${steps},${notice_step}"
        else
            steps="${notice_step}"
        fi
    fi
    if [ -n "$steps" ]; then
        printf '{"injectSteps":[%s]}\n' "$steps"
    else
        printf '{}\n'
    fi
}
