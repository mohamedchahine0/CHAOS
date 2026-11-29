param([switch]$Build)
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
$python = Join-Path (Get-Location) ".venv\Scripts\python.exe"
if (!(Test-Path $python)) { throw "Run scripts/prepare-demo.ps1 first." }
$env:MEDIFLOW_API_URL = "http://127.0.0.1:8000"
$env:NEXT_TELEMETRY_DISABLED = "1"
if ($Build -or !(Test-Path "frontend\.next\BUILD_ID")) {
    if (Get-NetTCPConnection -LocalPort 3000 -State Listen -ErrorAction SilentlyContinue) {
        throw "Stop the existing Next.js terminal before building."
    }
    Push-Location frontend
    try {
        npm.cmd run build
        if ($LASTEXITCODE -ne 0) { throw "Next.js build failed." }
    } finally { Pop-Location }
}
& $python scripts/serve_demo.py
