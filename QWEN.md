# Qwen2.5 local integration
Install Ollama for Windows: https://ollama.com/download/windows
In PowerShell:
```powershell
ollama pull qwen2.5:3b
ollama run qwen2.5:3b
```
Type /bye to leave interactive chat. Ensure Ollama remains running (default port 11434).
Restart FastAPI from the repository root:
```powershell
$env:MEDIFLOW_QWEN_MODEL = "qwen2.5:3b"
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```
Open Next.js, Assistant RAG, enable Qwen2.5 generation and ask a fictional contract question.
Modes: generated_unverified (model output with validated reference IDs; no semantic verification), extractive_fallback (model unavailable or invalid output), extractive (generation disabled).
No API key needed for local Ollama. Optionally use qwen2.5:7b if hardware supports it. The financial engine never uses the LLM to calculate amounts.
Run tests: python -m pytest -v. Unit tests mock Ollama; a live run is required to measure real generation quality and speed. Do not send real health information.
