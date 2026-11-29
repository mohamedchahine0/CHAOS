# MediFlow AI — Next.js + FastAPI
Run from repository root, in two PowerShell terminals:
```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-api.txt
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```
Second terminal (Node.js 20.9+ required; current LTS recommended):
```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```
Open http://localhost:3000. API docs: http://127.0.0.1:8000/docs.
Tests: from repository root run python -m pytest -q; from frontend run npm.cmd run build.
Next.js rewrites /api requests to FastAPI (MEDIFLOW_API_URL server environment variable defaults to http://127.0.0.1:8000). For online deployment host Python API separately and configure this variable before building the frontend. Never expose the demo to real health data; authentication and production controls are not implemented. Streamlit remains a fallback. No measured speed improvement is claimed. Human review stays local to the browser session.

## Local LLM
See QWEN.md for Qwen2.5 via Ollama. Generation is optional; citations are validated against retrieval, not semantic entailment. Local Ollama cannot be reached by a remotely hosted FastAPI instance unless separately deployed or securely networked.

## Advanced evaluation
See FINAL_VALIDATION.md. The Performances page adds live mixed workload and retriever comparisons, plus Qwen preview and full CLI report import.

## Decision workstation and OCR
See WORKSTATION.md. Original PDF demo remains available; scanner is optional and requires Tesseract.

## LangGraph / LangChain / Neo4j
See INTELLIGENCE.md for optional integrations and explicit fallback modes.

## Stable demo launcher
Use scripts/start-demo.ps1 -Build; see STABLE_DEMO.md. This is preferred to development mode for the jury.

## Full dossier workspace
Node.js Next.js route handler is now the explicit backend-for-frontend, replacing rewrites. Python FastAPI remains the AI service; SQLite stores complete synthetic dossiers and append-only reviews. Download the four-page labeled PDF or raster PDF from Dossier complet, analyze, compare extracted pages, enter verified history (0 in the demo), confirm, then save a review. Expected 96 TND. Unknown or conflicting pages route to human review. Only synthetic labeled one-page-per-piece documents supported; uploaded contract is not the authoritative rules. No authentication or production data controls. Original review tab remains session-only; persistent reviews are in Dossier complet. Rebuild using stable supervisor after pulling.

## Unified OCR scanner
Scanner OCR is now the single full-PDF intake workspace. The previous two-file OCR interface is retired from the dashboard. Download the scanned four-page specimen, upload one PDF, select OCR language, examine page-specific evidence, confirm verified history, and save the local review. The separate legacy API endpoints are retained for backwards compatibility and tests.
