$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
$python = Join-Path (Get-Location) ".venv\Scripts\python.exe"
if (!(Test-Path $python)) { python -m venv .venv; if ($LASTEXITCODE -ne 0) { throw "venv failed" } }
& $python -m pip install -r requirements-api.txt -r requirements-ocr.txt -r requirements-intelligence.txt
if ($LASTEXITCODE -ne 0) { throw "Python dependency install failed" }
Push-Location frontend
try { npm.cmd install; if ($LASTEXITCODE -ne 0) { throw "npm install failed" }; npm.cmd run build; if ($LASTEXITCODE -ne 0) { throw "Next.js build failed" } } finally { Pop-Location }
& $python -m pytest -v
if ($LASTEXITCODE -ne 0) { throw "Tests failed" }
Write-Host "Preparation complete. Start Ollama and Neo4j separately if needed."
