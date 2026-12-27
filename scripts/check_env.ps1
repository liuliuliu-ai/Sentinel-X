$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
$aliasRoot = Join-Path $env:TEMP 'sentinel-x-workspace'
$envRoot = if ($env:SX_ENV_ROOT) { $env:SX_ENV_ROOT } else { Join-Path $env:LOCALAPPDATA 'SentinelX' }

if (-not (Test-Path -LiteralPath $aliasRoot)) {
    New-Item -ItemType Junction -Path $aliasRoot -Target $root | Out-Null
}

$venvPython = Join-Path $envRoot 'venv\Scripts\python.exe'
$pio = Join-Path $envRoot 'venv\Scripts\platformio.exe'
$env:PLATFORMIO_CORE_DIR = Join-Path $envRoot 'platformio'
$env:PYTHONUTF8 = '1'

if (-not (Test-Path -LiteralPath $venvPython)) {
    throw 'Missing Sentinel-X environment. Run scripts\bootstrap_env.ps1 first.'
}

& $venvPython --version
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $venvPython -m pip check
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $venvPython (Join-Path $aliasRoot 'scripts\generate_protocol.py') --check
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $venvPython -m pytest
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $venvPython -m ruff check .
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $venvPython -m ruff format --check software\edge\src software\edge\tests
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $venvPython -m mypy software\edge\src
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $pio run --project-dir (Join-Path $aliasRoot 'firmware')
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host 'Environment check passed.' -ForegroundColor Green

