$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
$aliasRoot = Join-Path $env:TEMP 'sentinel-x-workspace'
$envRoot = if ($env:SX_ENV_ROOT) { $env:SX_ENV_ROOT } else { Join-Path $env:LOCALAPPDATA 'SentinelX' }

if (Test-Path -LiteralPath $aliasRoot) {
    $aliasItem = Get-Item -LiteralPath $aliasRoot -Force
    if ($aliasItem.LinkType -ne 'Junction') {
        throw "$aliasRoot exists and is not a directory junction."
    }
} else {
    New-Item -ItemType Junction -Path $aliasRoot -Target $root | Out-Null
}

$venvPython = Join-Path $envRoot 'venv\Scripts\python.exe'
$env:PLATFORMIO_CORE_DIR = Join-Path $envRoot 'platformio'
$env:PYTHONUTF8 = '1'

if (-not (Test-Path -LiteralPath $venvPython)) {
    New-Item -ItemType Directory -Force -Path $envRoot | Out-Null
    py -3.12 -m venv (Join-Path $envRoot 'venv')
}

& $venvPython -m pip install --upgrade pip setuptools wheel
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $venvPython -m pip install -e "$aliasRoot[dev,firmware]"
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $venvPython -m pip freeze |
    Where-Object { $_ -notmatch '^# Editable' -and $_ -notmatch '^-e ' } |
    Set-Content -LiteralPath (Join-Path $root 'requirements.lock.txt') -Encoding utf8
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
& (Join-Path $envRoot 'venv\Scripts\platformio.exe') run --project-dir (Join-Path $aliasRoot 'firmware')
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host 'Sentinel-X environment is ready.' -ForegroundColor Green

