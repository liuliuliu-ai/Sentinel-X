$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
$errors = [System.Collections.Generic.List[string]]::new()

function Require-File([string]$relativePath) {
    $path = Join-Path $root $relativePath
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
        $errors.Add("Missing file: $relativePath")
    }
}

function Require-PatternFile([string]$relativeDir, [string]$pattern) {
    $dir = Join-Path $root $relativeDir
    $files = @(Get-ChildItem -LiteralPath $dir -Filter $pattern -File -ErrorAction SilentlyContinue)
    if ($files.Count -eq 0) {
        $errors.Add("Missing file matching: $relativeDir/$pattern")
        return $null
    }
    return $files[0].FullName
}

function Require-Text([string]$path, [string[]]$patterns) {
    if (-not $path -or -not (Test-Path -LiteralPath $path -PathType Leaf)) {
        return
    }
    $content = Get-Content -LiteralPath $path -Raw -Encoding UTF8
    foreach ($pattern in $patterns) {
        if ($content -notmatch [regex]::Escape($pattern)) {
            $errors.Add("$path missing required text: $pattern")
        }
    }
}

$requiredFiles = @(
    'pyproject.toml',
    'requirements.lock.txt',
    '.vscode\settings.json',
    'firmware\platformio.ini',
    'firmware\src\main.c',
    'software\edge\src\sentinel_x\app.py',
    'scripts\bootstrap_env.ps1',
    'scripts\check_env.ps1',
    'problem_files\competition_brief.jpg',
    'problem_files\brief.md',
    'hardware\BOM.csv',
    'tests\acceptance_matrix.csv',
    'crawled_data\sources.json',
    'crawled_data\processed\component_specs.csv',
    'paper_output\tasks.json',
    'paper_output\qa\evidence_gate_report.json',
    'paper_output\qa\evidence_gate_report.md',
    'memoryskill.md'
)
$requiredFiles | ForEach-Object { Require-File $_ }

$mainDoc = Require-PatternFile 'docs' '01_*'
$environmentDoc = Require-PatternFile 'docs' '00_*'
$innovationDoc = Require-PatternFile 'docs' '02_*'
$protocolDoc = Require-PatternFile 'docs' '03_*'
$scheduleDoc = Require-PatternFile 'docs' '04_*'
$urgentDoc = Require-PatternFile 'docs' '05_*'

Require-Text $mainDoc @(
    'Sentinel-X',
    '## 0.', '## 1.', '## 2.', '## 3.', '## 4.', '## 5.', '## 6.',
    '## 7.', '## 8.', '## 9.', '## 10.', '## 11.', '## 12.', '## 13.',
    '## 14.', '## 15.', '## 16.',
    'RK3588S', 'STM32G474', 'CAN-FD', 'MLX90640', 'BME688',
    'tests/acceptance_matrix.csv', 'hardware/BOM.csv'
)
Require-Text $environmentDoc @('Python 3.12', 'PlatformIO', 'RKNN', 'check_env.ps1')
Require-Text $innovationDoc @('Sentinel-X', 'RK3588', 'MCU', 'BME688')
Require-Text $protocolDoc @('CAN-FD', 'ACTION_PROPOSAL', 'AI_HEARTBEAT', 'bus-off')
Require-Text $scheduleDoc @('W1', 'W2', 'W3', 'W4', 'W5', 'W6', 'W7', 'W8')
Require-Text $urgentDoc @('2026', '12', '27', '24', 'MVP')

try {
    $sources = Get-Content -LiteralPath (Join-Path $root 'crawled_data\sources.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($sources.sources.Count -lt 5) {
        $errors.Add('sources.json must contain at least five authoritative sources')
    }
    foreach ($source in $sources.sources) {
        if (-not $source.url.StartsWith('https://')) {
            $errors.Add("Non-HTTPS source URL: $($source.id)")
        }
    }
} catch {
    $errors.Add("Invalid sources.json: $($_.Exception.Message)")
}

try {
    $tasks = Get-Content -LiteralPath (Join-Path $root 'paper_output\tasks.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($tasks.tasks.Count -lt 7) {
        $errors.Add('tasks.json must cover at least seven competition deliverable areas')
    }
} catch {
    $errors.Add("Invalid tasks.json: $($_.Exception.Message)")
}

$bom = Import-Csv -LiteralPath (Join-Path $root 'hardware\BOM.csv') -Encoding UTF8
if ($bom.Count -lt 12) {
    $errors.Add('BOM must contain at least twelve line items')
}
if (-not ($bom | Where-Object { $_.id -eq 'TOTAL' })) {
    $errors.Add('BOM is missing TOTAL row')
}
$bomItems = @($bom | Where-Object { $_.id -ne 'TOTAL' })
$bomTotalRow = $bom | Where-Object { $_.id -eq 'TOTAL' } | Select-Object -First 1
$calculatedTotal = ($bomItems | Measure-Object -Property subtotal_cny -Sum).Sum
if ($bomTotalRow -and ([decimal]$bomTotalRow.subtotal_cny -ne [decimal]$calculatedTotal)) {
    $errors.Add("BOM total mismatch: declared $($bomTotalRow.subtotal_cny), calculated $calculatedTotal")
}

$tests = Import-Csv -LiteralPath (Join-Path $root 'tests\acceptance_matrix.csv') -Encoding UTF8
if ($tests.Count -lt 12) {
    $errors.Add('Acceptance matrix must contain at least twelve tests')
}
foreach ($testId in @('T01','T03','T04','T08','T10','T14','T15')) {
    if (-not ($tests | Where-Object { $_.id -eq $testId })) {
        $errors.Add("Acceptance matrix missing test: $testId")
    }
}

$textFiles = Get-ChildItem -LiteralPath $root -Recurse -File -ErrorAction SilentlyContinue | Where-Object {
    $_.Extension -in @('.md', '.json', '.csv')
}
$placeholderPattern = 'TO' + 'DO|T' + 'BD|lorem ipsum'
foreach ($file in $textFiles) {
    $content = Get-Content -LiteralPath $file.FullName -Raw -Encoding UTF8
    if ($content -match $placeholderPattern) {
        $relative = $file.FullName.Substring($root.Length + 1)
        $errors.Add("Placeholder-like text found in $relative")
    }
}

if ($errors.Count -gt 0) {
    Write-Host "VALIDATION: FAIL ($($errors.Count) errors)" -ForegroundColor Red
    $errors | ForEach-Object { Write-Host "[ERROR] $_" -ForegroundColor Red }
    exit 1
}

Write-Host 'VALIDATION: PASS' -ForegroundColor Green
Write-Host "Checked $($requiredFiles.Count) required files, $($bom.Count) BOM rows, $($tests.Count) acceptance tests, and $($sources.sources.Count) authoritative sources."
