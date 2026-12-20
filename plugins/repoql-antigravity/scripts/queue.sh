# Per-conversation context queue helpers for PostToolUse -> PreInvocation delivery.
# Sourced, never run directly.

queue_base_dir() {
    if [ -n "${PLUGIN_DATA:-}" ]; then
        printf '%s/queue' "$PLUGIN_DATA"
    else
        printf '%s/repoql-agy-hooks-%s/queue' "${TMPDIR:-/tmp}" "$(id -u 2>/dev/null || echo 0)"
    fi
}

queue_sanitize_id() {
    printf '%s' "$1" | LC_ALL=C tr -cd 'A-Za-z0-9._-'
}

# Enqueue a message for a conversation.
# Usage: queue_push <conversationId> <kind> <content>
queue_push() {
    local conv_id=$1
    local kind=$2
    local content=$3
    [ -n "$conv_id" ] && [ -n "$content" ] || return 0

    local safe_id
    safe_id=$(queue_sanitize_id "$conv_id")
    [ -n "$safe_id" ] || return 0

    local qdir
    qdir="$(queue_base_dir)/$safe_id"
    mkdir -p "$qdir" 2>/dev/null || return 0

    local stamp tmp final
    stamp=$(date +%s 2>/dev/null || echo 0)
    tmp="$qdir/.tmp.$$.${RANDOM:-0}"
    final="$qdir/${stamp}-$$-${RANDOM:-0}-${kind}.txt"
    printf '%s' "$content" >"$tmp" 2>/dev/null && mv "$tmp" "$final" 2>/dev/null || rm -f "$tmp" 2>/dev/null
}

# Atomically drain all queued messages for a conversation and print them to stdout.
# Usage: queue_drain <conversationId>
queue_drain() {
    local conv_id=$1
    [ -n "$conv_id" ] || return 0

    local safe_id
    safe_id=$(queue_sanitize_id "$conv_id")
    [ -n "$safe_id" ] || return 0

    local base qdir draining
    base=$(queue_base_dir)
    qdir="$base/$safe_id"
    [ -d "$qdir" ] || return 0

    draining="${qdir}.draining.$$"
    mv "$qdir" "$draining" 2>/dev/null || return 0

    local combined=""
    local file body
    # Read regular .txt files in sorted order (skip hidden .tmp files).
    for file in "$draining"/*.txt; do
        [ -f "$file" ] || continue
        body=$(cat "$file" 2>/dev/null || true)
        [ -n "$body" ] || continue
        [ -z "$combined" ] || combined+=$'\n\n'
        combined+="$body"
    done
    rm -rf "$draining" 2>/dev/null || true

    # Best-effort cleanup of stale conversation queues older than 24h.
    find "$base" -mindepth 1 -maxdepth 1 -type d -mmin +1440 -exec rm -rf {} + 2>/dev/null || true

    printf '%s' "$combined"
}
