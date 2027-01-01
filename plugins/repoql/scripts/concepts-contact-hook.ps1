# After a tool call, surface the concepts that govern the files it touched, so they arrive when an agent first meets a
# file and not when it edits one. rql reads the payload itself: it finds the files a shell command names, ranks the
# concepts, and shows each once per session. Hook failures report to stderr but must never disturb the call.
# concepts-contact-hook.sh is the same hook for bash.
. (Join-Path $PSScriptRoot 'hook-io.ps1')

try {
    if (-not (Get-Command rql)) {
        Write-HookWarning 'RepoQL concept hints: rql is unavailable; continuing.'
        exit 0
    }

    # The session's project answers, not the folder a shell command last changed to: that one may be no repository at
    # all, and asking there would start a host for it. Without a project folder there is nothing to ask.
    $project = $env:CLAUDE_PROJECT_DIR
    if (-not (Test-Directory $project)) { exit 0 }
    Set-Location -LiteralPath $project
    $env:REPOQL_CWD = $project

    $hints = Invoke-Rql (Read-HookText) @('concept', 'contact', '--limit', '3')
    if ($RqlExitCode -ne 0) {
        Write-HookWarning 'RepoQL concept hints: CLI failed; continuing.'
    } elseif ($hints) {
        Write-HookContext 'PostToolUse' $hints
    }
} catch {
    Write-HookWarning 'RepoQL concept hints: hook failed; continuing.'
}
exit 0
