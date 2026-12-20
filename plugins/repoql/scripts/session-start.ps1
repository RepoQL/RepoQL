# RepoQL SessionStart hook for Claude Code under PowerShell - inject repository
# orientation, and load .repoql/concepts/readme.md when CLAUDE.md does not
# import it. session-start.sh is the same hook for bash.
#
# The plugin never downloads or installs rql. When it is missing, this hook
# tells the agent how the user can install it. Always exits 0 so a missing rql,
# a host that is down, or an unindexed repo never blocks the session.
. (Join-Path $PSScriptRoot 'hook-io.ps1')

$dash = [char]0x2014
$ellipsis = [char]0x2026
$context = ''
# When rql is missing, the user also hears it, as the reply's systemMessage.
$notice = ''
try {
    $workspace = (Read-HookInput).cwd
    if (-not (Test-Directory $workspace)) { $workspace = (Get-Location).Path }
    Set-Location -LiteralPath $workspace

    if (-not (Get-Command rql)) {
        $context = "# RepoQL: rql is not installed`n"
        $context += "The repoql plugin is installed, but the rql binary it runs is not, so RepoQL tools are unavailable. The plugin never installs it on its own. If the user wants RepoQL, ask them before installing, because installing means accepting the RepoQL Customer Terms (https://repoql.com/terms/2026-09-11/). With their yes, run from PowerShell:`n"
        $context += "  irm https://downloads.repoql.ai/latest/install-rql.ps1 | iex`n"
        $context += "Then tell the user to reconnect repoql from /mcp or to start a new session.`n"
        $notice = 'RepoQL needs its rql binary, which the plugin does not install. Ask Claude to install it, or run from PowerShell: irm https://downloads.repoql.ai/latest/install-rql.ps1 | iex'
    } else {
        $context = "# RepoQL: Repository Orientation`n"
        # Every mounted source except the ones named in the WHERE clause, which the agent already knows or did not
        # ask for: the primary file:///, help, memory, and worktrees. A new kind of mount is listed by default, with
        # its kind in brackets. Each line also counts the concepts and vocab words the source carries. When that listing
        # does not answer, the roster below lists every source without kinds or counts and the orientation says what is
        # missing; it never narrows the list. The address column is uri from rql 1.7.20 and source_uri before it;
        # COLUMNS picks whichever the host has, so each query serves both.
        # --no-launch avoids starting a host just for orientation.
        # The empty branch supplies a null column on older hosts. Show the approved line once per scheme.
        $listingSql = "WITH repos AS (SELECT CASE WHEN kind = 'workspace' THEN 'workspace' ELSE 'import' END AS section, CASE WHEN kind NOT IN ('workspace', 'import') THEN kind END AS label, scheme, universal_concept, COLUMNS(c -> c IN ('uri', 'source_uri')) AS uri, concat_ws('/', scheme, nullif(authority, ''), nullif(trim(path_prefix, '/'), '')) AS memory FROM (SELECT * FROM Filesystems UNION ALL BY NAME SELECT CAST(NULL AS VARCHAR) AS universal_concept WHERE FALSE) mounts WHERE scheme NOT IN ('file', 'help', 'concept', 'vocabulary', 'worktree') AND coalesce(kind, '') NOT IN ('primary', 'worktree')), memory AS (SELECT uri FROM Files WHERE (uri LIKE 'concept:///%' AND extension = '.md' AND lower(name) <> 'readme.md') OR uri LIKE 'vocabulary:///%'), counts AS (SELECT r.section, r.label, r.uri, r.scheme, r.universal_concept, count(m.uri) FILTER (WHERE starts_with(m.uri, 'concept:///' || r.memory || '/')) AS concepts, count(m.uri) FILTER (WHERE starts_with(m.uri, 'vocabulary:///' || r.memory || '/')) AS words FROM repos r LEFT JOIN memory m ON starts_with(m.uri, 'concept:///' || r.memory || '/') OR starts_with(m.uri, 'vocabulary:///' || r.memory || '/') GROUP BY r.section, r.label, r.uri, r.scheme, r.universal_concept) SELECT section AS kind, uri || coalesce(' (' || nullif(concat_ws(', ', label, CASE WHEN concepts > 0 THEN concepts || ' concept' || CASE WHEN concepts = 1 THEN '' ELSE 's' END END, CASE WHEN words > 0 THEN words || ' vocab word' || CASE WHEN words = 1 THEN '' ELSE 's' END END), '') || ')', '') || CASE WHEN label = 'connector' AND universal_concept IS NOT NULL AND row_number() OVER (PARTITION BY scheme, label ORDER BY uri) = 1 THEN ' - ' || universal_concept ELSE '' END AS line FROM counts ORDER BY section, uri"
        # A host still starting or sweeping can take longer than the budget over the counted listing, and a host
        # that predates Filesystems.kind rejects it. Either way the roster still lists every mounted source: it
        # names neither kind nor universal_concept, so the oldest hosts answer it. rql says that no host is running
        # only when its probe finds none listening, so a busy host is never reported as down.
        $rosterSql = "SELECT 'import' AS kind, uri AS line FROM (SELECT scheme, COLUMNS(c -> c IN ('uri', 'source_uri')) AS uri FROM Filesystems) WHERE scheme NOT IN ('file', 'help', 'concept', 'vocabulary', 'worktree') ORDER BY uri"
        $queryErr = [System.IO.Path]::GetTempFileName()
        $counted = $false
        $hostAbsent = $false
        $missingWhy = 'the RepoQL host did not answer the full listing'
        # Windows PowerShell 5.1 routes native stderr through its error stream.
        # Keep it for classification in this scope; the rest of the hook stays quiet.
        $listing = & {
            $ErrorActionPreference = 'Continue'
            $null | rql query $listingSql --timeout-ms 5000 --no-launch 2>$queryErr
        }
        $queryOk = $LASTEXITCODE -eq 0
        if ($queryOk) {
            $counted = $true
        } else {
            $listingError = "$(Get-Content -Raw -LiteralPath $queryErr -ErrorAction SilentlyContinue)"
            if ($listingError -match 'deadline') {
                $missingWhy = 'the RepoQL host is still starting or indexing and did not answer the full listing in time'
            }
            if ($listingError -match 'No host is running') {
                $hostAbsent = $true
            } else {
                $listing = $null | rql query $rosterSql --timeout-ms 5000 --no-launch 2>$null
                $queryOk = $LASTEXITCODE -eq 0
            }
        }
        Remove-Item -LiteralPath $queryErr -Force -ErrorAction SilentlyContinue
        $workspaceRepos = @($listing | Where-Object { $_ -like "workspace`t*://*" } | ForEach-Object { ($_ -split "`t", 2)[1] })
        $imports = @($listing | Where-Object { $_ -like "import`t*://*" } | ForEach-Object { ($_ -split "`t", 2)[1] })
        if ($workspaceRepos.Count -gt 0) {
            $context += "`n## Workspace Repositories`n"
            $context += "This workspace is a directory of repositories. Each answers to its own URI below; file:/// is only the loose files at the top level.`n"
            $context += ($workspaceRepos -join "`n") + "`n"
        }
        $context += "`n## Imported Repositories`n"
        if ($imports.Count -gt 0) {
            $context += "Use these URIs directly with read / explore / query:`n" + ($imports -join "`n") + "`n"
            if (-not $counted) {
                $context += "(Kinds and concept and vocab word counts are missing: $missingWhy.)`n"
            }
        } elseif ($queryOk) {
            $context += "(none)`n"
        } elseif ($hostAbsent) {
            $context += "(not checked $dash the RepoQL host was not running)`n"
        } else {
            $context += "(not listed $dash $missingWhy. This orientation names no imports, though there may be some: query Filesystems for them.)`n"
        }
        $context += "Use the import tool whenever you like to add more.`n"
        $uplinks = $null | rql uplinks 2>$null
        if ($LASTEXITCODE -eq 0) {
            $context += "`n## Accessible Uplinks`n" + (@($uplinks) -join "`n") + "`n"
        } else {
            $context += "`n## Accessible Uplinks`n(not checked $dash run rql uplinks to discover account access)`n"
        }
        $context += "`n## Concepts`nconcept:///** holds the concepts of this repository and its imports.`n"
    }

    # The host adds the line @.repoql/concepts/README.md to CLAUDE.md, and Claude Code
    # loads the index through that import; inject the readme only when the import is
    # absent. The line counts when it stands alone, as the host's own check reads it.
    $claudeMd = Join-Path $workspace 'CLAUDE.md'
    $imported = $false
    if (Test-Path -LiteralPath $claudeMd -PathType Leaf) {
        $imported = @([IO.File]::ReadAllLines($claudeMd) |
            Where-Object { $_.Trim() -cmatch '^@\.repoql/concepts/(README|readme)\.md$' }).Count -gt 0
    }
    $readme = Get-ChildItem -LiteralPath (Join-Path $workspace '.repoql/concepts') -File |
        Where-Object { $_.Name -ieq 'readme.md' } | Select-Object -First 1
    if ($readme -and -not $imported) {
        if ($context) { $context += "`n" }
        $context += "## Repository Concepts Index (.repoql/concepts/$($readme.Name))`n`n"
        $context += [IO.File]::ReadAllText($readme.FullName).TrimEnd("`r", "`n") + "`n"
    }
} catch { }

if ($context -and $notice) {
    Write-HookOutput @{ systemMessage = $notice; hookSpecificOutput = @{ hookEventName = 'SessionStart'; additionalContext = $context } }
} elseif ($context) {
    Write-HookContext 'SessionStart' $context
}
exit 0
