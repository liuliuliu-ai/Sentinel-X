$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
$aliasRoot = Join-Path $env:TEMP 'sentinel-x-workspace'
$envRoot = if ($env:SX_ENV_ROOT) { $env:SX_ENV_ROOT } else { Join-Path $env:LOCALAPPDATA 'SentinelX' }

if (-not (Test-Path -LiteralPath $aliasRoot)) {
    New-Item -ItemType Junction -Path $aliasRoot -Target $root | Out-Null
}

$venvPython = Join-Path $envRoot 'venv\Scripts\python.exe'

if (-not (Test-Path -LiteralPath $venvPython)) {
    throw 'Missing Sentinel-X environment. Run scripts\bootstrap_env.ps1 first.'
}

Set-Location -LiteralPath $aliasRoot
$sourceRoot = Join-Path $aliasRoot 'software\edge\src'
$env:PYTHONPATH = if ($env:PYTHONPATH) { "$sourceRoot;$env:PYTHONPATH" } else { $sourceRoot }
& $venvPython -m sentinel_x

