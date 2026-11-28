param(
    [string]$RuntimeRoot,
    [ValidateSet('small', 'base', 'kannada')][string]$Model = 'small',
    [string]$EspeakPath,
    [switch]$Prepare
)

$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
if (-not $RuntimeRoot) { $RuntimeRoot = Join-Path $repo '.runtime' }
$RuntimeRoot = [IO.Path]::GetFullPath($RuntimeRoot)
$python = Join-Path $RuntimeRoot 'venv/Scripts/python.exe'
$compiled = Join-Path $repo 'frontend/dist'
[void][IO.Directory]::CreateDirectory((Join-Path $RuntimeRoot 'temp'))
$env:TEMP = Join-Path $RuntimeRoot 'temp'
$env:TMP = $env:TEMP
$env:MODEL_CACHE = Join-Path $RuntimeRoot 'models'
$env:DATABASE_PATH = Join-Path $RuntimeRoot 'local-taulsaathi.sqlite'
$env:WHISPER_MODEL = $Model
$env:CT2_USE_MKL = '0'
$env:HF_HUB_DISABLE_XET = '1'
$env:HF_HOME = Join-Path $RuntimeRoot 'huggingface'
$env:PYTHONDONTWRITEBYTECODE = '1'
if (-not $EspeakPath) {
    $stagedVoice = Join-Path $RuntimeRoot 'espeak-ng/SourceDir/eSpeak NG/espeak-ng.exe'
    if (Test-Path -LiteralPath $stagedVoice) { $EspeakPath = $stagedVoice }
}
if ($EspeakPath) {
    $env:ESPEAK_BIN = $EspeakPath
    $env:ESPEAK_DATA_PATH = Split-Path -Parent $EspeakPath
}
Set-Location -LiteralPath $repo
if ($Prepare -or -not (Test-Path -LiteralPath $python)) {
    if (-not (Test-Path -LiteralPath $python)) {
        python -m venv (Join-Path $RuntimeRoot 'venv')
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }
    & $python -m pip install -r backend/requirements-prod.lock
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
if ($Prepare -or -not (Test-Path -LiteralPath (Join-Path $compiled 'index.html'))) {
    $build = Join-Path $RuntimeRoot 'frontend'
    [void][IO.Directory]::CreateDirectory($build)
    Copy-Item -LiteralPath @('frontend/src','frontend/index.html','frontend/package.json','frontend/package-lock.json','frontend/tsconfig.json','frontend/vite.config.ts') -Destination $build -Recurse -Force
    Push-Location -LiteralPath $build
    try {
        npm.cmd ci --no-audit --no-fund
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        npm.cmd run build
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    } finally { Pop-Location }
    Copy-Item -LiteralPath (Join-Path $build 'dist') -Destination 'frontend' -Recurse -Force
}
if ($Prepare) {
    $modelArgs = if ($Model -eq 'kannada') { @('--kannada') } else { @('--model', $Model) }
    & $python scripts/download-model.py @modelArgs --vosk --allow-missing
}
Write-Host 'Open http://localhost:3000. Use Ctrl+C to stop.'
& $python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 3000

