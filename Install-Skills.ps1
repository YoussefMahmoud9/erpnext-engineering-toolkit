# Install the bundled skills locally. Existing skill folders are preserved.
[CmdletBinding()]
param([string]$TargetRoot = $(if ($env:CODEX_HOME) { Join-Path $env:CODEX_HOME 'skills' } else { Join-Path $env:USERPROFILE '.codex\skills' }))
$ErrorActionPreference = 'Stop'
$sourceRoot = Join-Path $PSScriptRoot 'skills'
$targetPath = [IO.Path]::GetFullPath($TargetRoot)
$skillFolders = @(Get-ChildItem -LiteralPath $sourceRoot -Directory)
foreach ($folder in $skillFolders) {
    if ($folder.Attributes -band [IO.FileAttributes]::ReparsePoint) {
        throw 'Links are not accepted as skill roots in this package.'
    }
    if ($folder.Name -notmatch '^[a-z0-9]+(?:-[a-z0-9]+)*$' -or
        -not (Test-Path -LiteralPath (Join-Path $folder.FullName 'SKILL.md'))) {
        throw 'The package contains an invalid skill folder.'
    }
    if (@(Get-ChildItem -LiteralPath $folder.FullName -Recurse -Force |
        Where-Object { $_.Attributes -band [IO.FileAttributes]::ReparsePoint }).Count) {
        throw 'Links are not accepted in this package.'
    }
}
New-Item -ItemType Directory -Path $targetPath -Force | Out-Null
foreach ($folder in $skillFolders) {
    $destination = Join-Path $targetPath $folder.Name
    if (Test-Path -LiteralPath $destination) {
        Write-Output ('Preserved existing skill: ' + $folder.Name)
        continue
    }
    Copy-Item -LiteralPath $folder.FullName -Destination $destination -Recurse
    Write-Output ('Installed: ' + $folder.Name)
}
Write-Output 'Skills become available on the next turn. Invoke $engineering-team for a team task.'
