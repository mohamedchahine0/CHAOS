$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
$env:MEDIFLOW_LANGGRAPH = "1"
$env:MEDIFLOW_QWEN_MODEL = "qwen2.5:3b"
if (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue) { throw "Port 8000 occupied. Stop the previous FastAPI server." }
if ($env:MEDIFLOW_NEO4J_PASSWORD) {
    & .\.venv\Scripts\python.exe -m rag.neo4j_store
    if ($LASTEXITCODE -ne 0) { Write-Warning "Neo4j unavailable. GraphRAG will report fallback." }
}
& .\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
