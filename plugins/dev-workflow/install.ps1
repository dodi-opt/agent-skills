# Installs the dev-workflow skills into your Claude Code skills directory. (Windows / PowerShell)
#
# Usage:
#   .\install.ps1                       -> installs to  %USERPROFILE%\.claude\skills   (all projects)
#   .\install.ps1 C:\path\to\project    -> installs to  <project>\.claude\skills       (that project only)
#
# If PowerShell blocks the script, run it this way instead:
#   powershell -ExecutionPolicy Bypass -File .\install.ps1

param([string]$ProjectPath = $env:USERPROFILE)

$ErrorActionPreference = "Stop"

$target = Join-Path $ProjectPath ".claude\skills"
$src    = Join-Path $PSScriptRoot "skills"

if (-not (Test-Path $src)) {
    Write-Error "skills folder not found next to this script. Run it from inside the unzipped dev-workflow-plugin folder."
}

New-Item -ItemType Directory -Force -Path $target | Out-Null

foreach ($skill in @("dev","feature-research","codebase-planning","plan-driven-implementation")) {
    $dest = Join-Path $target $skill
    if (Test-Path $dest) { Remove-Item -Recurse -Force $dest }
    Copy-Item -Recurse (Join-Path $src $skill) $dest
    Write-Host "installed: $dest"
}

Write-Host ""
Write-Host "Done. Open Claude Code and type /dev to start the workflow."
