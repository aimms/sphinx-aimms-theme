<#
.SYNOPSIS
  Build all aimms help sites with the theme of THIS folder, as the released package (wheel),
  before it is on PyPI. Nothing in the docs repos changes (no .venv, no uv.lock).

.EXAMPLE
  .\scripts\build-all-local.ps1                     # all sites into demo\_build\local\<site>, then opens them
  .\scripts\build-all-local.ps1 -Sites how-to,webui # only these sites
  Expects the docs repos next to this folder (..\how-to, ..\documentation, ...). Needs uv.
#>
param(
    [string[]]$Sites = @(),
    [int]$Port = 8000,
    [switch]$NoOpen
)

$ErrorActionPreference = "Stop"
$theme = Split-Path -Parent $PSScriptRoot
$root = Split-Path -Parent $theme
$out = Join-Path $theme "demo\_build\local"
$venv = Join-Path $theme ".venv-prod"
$py = Join-Path $venv "Scripts\python.exe"
$all = @(
    @{ Name = "how-to";             Dir = "how-to";                     Url = "https://how-to.aimms.com/" },
    @{ Name = "documentation";      Dir = "documentation";              Url = "https://documentation.aimms.com/" },
    @{ Name = "function-reference"; Dir = "function-reference";         Url = "https://documentation.aimms.com/functionreference/" },
    @{ Name = "user-guide";         Dir = "user-guide";                 Url = "https://documentation.aimms.com/user-guide/" },
    @{ Name = "language-reference"; Dir = "language-reference";         Url = "https://documentation.aimms.com/language-reference/" },
    @{ Name = "webui";              Dir = "webui\webui\documentation";  Url = "https://documentation.aimms.com/webui/" },
    @{ Name = "aimmspy";            Dir = "aimmspy\documentation";      Url = "https://documentation.aimms.com/aimmspy/" },
    @{ Name = "scn-manual";         Dir = "scn-manual";                 Url = "https://scnavigator-manual.aimms.com/" }
)

# 1. The theme as a package, exactly as it will be published
#    (Sphinx runs with -P, so it uses the installed package and not the source in this folder)
Write-Host "Building the theme package ..." -ForegroundColor Cyan
New-Item -ItemType Directory -Force (Join-Path $theme "dist") | Out-Null
Get-ChildItem (Join-Path $theme "dist\sphinx_aimms_theme-*.whl") -ErrorAction SilentlyContinue | Remove-Item
uv build --wheel --quiet -o (Join-Path $theme "dist") $theme
if ($LASTEXITCODE -ne 0) { exit 1 }
$wheel = (Get-ChildItem (Join-Path $theme "dist\sphinx_aimms_theme-*.whl") | Select-Object -First 1).FullName
if (-not (Test-Path $py)) { uv venv --quiet $venv --python 3.11 }
uv pip install --quiet --python $py -r (Join-Path $theme "requirements-prod.txt")
uv pip install --quiet --python $py --reinstall-package sphinx-aimms-theme $wheel
if ($LASTEXITCODE -ne 0) { exit 1 }
Write-Host "Theme: $(Split-Path -Leaf $wheel)"

# 2. The sites read each other's menus (one tree for documentation.aimms.com): from the local builds
$sources = @{}
foreach ($s in $all) { $sources[$s.Url] = (Join-Path $out "$($s.Name)\aimms-menu.json") }
$env:AIMMS_MENU_SOURCES = ($sources | ConvertTo-Json -Compress)

New-Item -ItemType Directory -Force $out | Out-Null
$todo = @($all | Where-Object { $Sites.Count -eq 0 -or $Sites -contains $_.Name })
# twice: the first pass writes every site's menu, the second builds the sidebars with them
$passes = if ($todo.Count -eq 1) { 1 } else { 2 }
for ($pass = 1; $pass -le $passes; $pass++) {
    Write-Host "Pass $pass of $passes" -ForegroundColor Cyan
    foreach ($s in $todo) {
        $src = Join-Path $root $s.Dir
        if (-not (Test-Path (Join-Path $src "conf.py"))) { Write-Host "  $($s.Name): $src not found, skipped"; continue }
        $log = Join-Path $out "$($s.Name).log"
        Write-Host "  $($s.Name) ..."
        & $py -P -m sphinx -b html -q -j auto $src (Join-Path $out $s.Name) *> $log
        $warnings = (Select-String -Path $log -Pattern "WARNING" -SimpleMatch | Measure-Object).Count
        if ($LASTEXITCODE -ne 0) { Write-Host "    FAILED, see $log" -ForegroundColor Red; Get-Content $log -Tail 5 }
        else { Write-Host "    done, $warnings warnings (log: demo\_build\local\$($s.Name).log)" }
    }
}

# 3. A start page with all sites
$links = ($all | Where-Object { Test-Path (Join-Path $out "$($_.Name)\index.html") } | ForEach-Object { "<a href=""$($_.Name)/index.html"">$($_.Name)</a>" }) -join ""
@"
<!DOCTYPE html><html><head><meta charset="utf-8"><title>aimms help sites, local build</title>
<style>body{font-family:Raleway,Arial,sans-serif;background:#E6DCD3;margin:0;padding:48px}main{background:#F4EFEA;border-radius:24px;padding:40px;max-width:720px}a{display:block;padding:14px 18px;margin:8px 0;background:#fff;border-radius:14px;color:#000;text-decoration:none;font-weight:600}a:hover{background:#BCEC48}</style>
</head><body><main><h1>aimms help sites</h1><p>Local build with $(Split-Path -Leaf $wheel)</p>$links</main></body></html>
"@ | Set-Content -Encoding UTF8 (Join-Path $out "index.html")

# 4. Open them (the search needs a web server, it does not work from file://)
if (-not $NoOpen) {
    Write-Host "Opening http://localhost:$Port/ (Ctrl+C to stop)" -ForegroundColor Cyan
    Start-Process "http://localhost:$Port/"
    & $py -m http.server $Port --directory $out
}
