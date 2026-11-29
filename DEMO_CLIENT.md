# Professional client validation
The provided ZIP contains a fictional invoice, prescription, claim request and policy, with raster PNG versions of the first two. Extract it locally; never use actual patient data. The scanner only ingests invoice and prescription; the request is supporting evidence and the policy JSON remains authoritative. Human confirmation is required in the UI.
From the repository root:
    powershell -ExecutionPolicy Bypass -File scripts/prepare-demo.ps1
Install the separate Tesseract executable if absent. Start Ollama and optionally Neo4j using INTELLIGENCE.md. In the API terminal, set MEDIFLOW_NEO4J_PASSWORD to the local password if Neo4j is running, then:
    powershell -ExecutionPolicy Bypass -File scripts/start-api.ps1
In another terminal:
    cd frontend
    npm.cmd run dev
With the API running:
    .\.venv\Scripts\python.exe scripts/validate_client.py "C:\path\to\extracted\dossier"
The script measures actual OCR on the PNGs, checks fields and medication lines, performs six financial/exception scenarios, and tests live GraphRAG with LangChain. It fails explicitly if any expected condition is unmet; graph fallback is not counted as Neo4j success. Results are written to client_validation.json. This automated fictional fixture test substitutes expected transcription for the UI confirmation step; the production-like UI still requires employee confirmation. No real health data, production readiness or guaranteed accuracy claimed.
