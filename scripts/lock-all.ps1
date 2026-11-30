<#
.SYNOPSIS
  After a new sphinx-aimms-theme version is on PyPI, move every docs repo
  to it (uv.lock) and build each site once the way CI does. Commits and pushes stay with you.

.EXAMPLE
  .\scripts\lock-all.ps1                       # all repos
  .\scripts\lock-all.ps1 -Sites how-to,webui   # only these
  .\scripts\lock-all.ps1 -NoBuild              # only uv lock + uv sync
  Expects the docs repos next to this folder (..\how-to, ..\documentation, ...). Needs uv.
#>
param(
    [string[]]$Sites = @(),
    [string]$Version = "1.0.0",
    [switch]$NoBuild
)

$theme = Split-Path -Parent $PSScriptRoot
$root = Split-Path -Parent $theme
$all = [ordered]@{
    "how-to"             = "how-to"
    "function-reference" = "function-reference"
    "user-guide"         = "user-guide"
    "language-reference" = "language-reference"
    "webui"              = "webui\webui\documentation"
    "aimmspy"            = "aimmspy\documentation"
    "scn-manual"         = "scn-manual"
    "documentation"      = "documentation"
}
$todo = @($all.Keys | Where-Object { $Sites.Count -eq 0 -or $Sites -contains $_ })
$report = @()

foreach ($name in $todo) {
    $dir = Join-Path $root $all[$name]
    Write-Host "`n== $name ($dir)" -ForegroundColor Cyan
    if (-not (Test-Path (Join-Path $dir "pyproject.toml"))) {
        $report += [pscustomobject]@{ Site = $name; Theme = "-"; Build = "no pyproject.toml" }; continue
    }
    Push-Location $dir
    try {
        $branch = (git branch --show-current) 2>$null
        if ($branch -ne "feature/aimms-rebrand") { Write-Host "   branch is '$branch', not feature/aimms-rebrand" -ForegroundColor Yellow }

        if (Test-Path "uv.lock") { uv lock --upgrade-package sphinx-aimms-theme } else { uv lock }
        if ($LASTEXITCODE -ne 0) { $report += [pscustomobject]@{ Site = $name; Theme = "uv lock failed"; Build = "-" }; continue }

        $lock = Get-Content "uv.lock" -Raw
        $m = [regex]::Match($lock, 'name = "sphinx-aimms-theme"\s*\r?\nversion = "([^"]+)"')
        $got = if ($m.Success) { $m.Groups[1].Value } else { "?" }
        if ($got -ne $Version) { Write-Host "   uv.lock has sphinx-aimms-theme $got, expected $Version (is it on PyPI yet?)" -ForegroundColor Yellow }

        uv sync --quiet
        if ($LASTEXITCODE -ne 0) { $report += [pscustomobject]@{ Site = $name; Theme = $got; Build = "uv sync failed" }; continue }

        $build = "skipped"
        if (-not $NoBuild) {
            # same command as the CI html job
            uv run sphinx-build -W --keep-going -b html . _build/html
            $build = if ($LASTEXITCODE -eq 0) { "ok" } else { "FAILED (see output above)" }
        }
        $report += [pscustomobject]@{ Site = $name; Theme = $got; Build = $build }
    }
    finally { Pop-Location }
}

Write-Host "`nSummary" -ForegroundColor Cyan
$report | Format-Table -AutoSize
Write-Host "Next: in each repo, review 'git status', commit uv.lock, push the branch."
