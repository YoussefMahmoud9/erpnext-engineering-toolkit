# Append the user's standing team workflow without replacing existing instructions.
[CmdletBinding()]
param([string]$CodexDirectory = $(if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $env:USERPROFILE '.codex' }))
$ErrorActionPreference = 'Stop'
$configurationPath = [IO.Path]::GetFullPath($CodexDirectory)
$skillPath = Join-Path $configurationPath 'skills\engineering-team\SKILL.md'
if (-not (Test-Path -LiteralPath $skillPath)) {
    throw 'Install engineering-team in this Codex directory before enabling its default.'
}
$block = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'ENGINEERING-TEAM-DEFAULTS.md')).Trim()
$agentsPath = Join-Path $configurationPath 'AGENTS.md'
$existing = ''
if (Test-Path -LiteralPath $agentsPath) {
    $bytes = [IO.File]::ReadAllBytes($agentsPath)
    # Reject UTF-16/32 and binary input rather than create a mixed-encoding file.
    if ([Array]::IndexOf($bytes, [byte]0) -ge 0) {
        throw 'AGENTS.md is not supported UTF-8 text; review its encoding before appending.'
    }
    try { $existing = [Text.UTF8Encoding]::new($false, $true).GetString($bytes) }
    catch { throw 'AGENTS.md is not valid UTF-8; the original file was left unchanged.' }
}
$begin = '<!-- BEGIN USER DEFAULT: ENGINEERING TEAM -->'
$end = '<!-- END USER DEFAULT: ENGINEERING TEAM -->'
if ($existing.Contains($begin) -or $existing.Contains($end)) {
    $normalized = $existing.Replace("`r`n", "`n")
    if (-not $normalized.Contains($block.Replace("`r`n", "`n"))) {
        throw 'An existing team default differs; review it before changing it.'
    }
    Write-Output 'Engineering team is already the default; no changes made.'
    return
}
# Appending preserves all original bytes, including encoding markers and line endings.
[IO.File]::AppendAllText($agentsPath, [Environment]::NewLine + [Environment]::NewLine + $block + [Environment]::NewLine,
    [Text.UTF8Encoding]::new($false))
Write-Output 'Engineering team default added to the global AGENTS.md; original instructions preserved.'
