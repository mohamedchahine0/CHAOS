# Advanced local intelligence (optional)
Preserve the tested Python baseline. Install in repository root:
    .\.venv\Scripts\python.exe -m pip install -r requirements-intelligence.txt
    $env:MEDIFLOW_LANGGRAPH="1"
Start FastAPI in the same terminal. Decision results report engine and actual executed stages. Duplicate detection remains the deterministic batch precheck. Missing dependency falls back to Python; graph execution errors go to human review.
Neo4j requires a running local Docker Desktop (or a separately installed Neo4j 5 instance). In PowerShell choose a strong password of at least 8 characters, do not commit it:
    $env:MEDIFLOW_NEO4J_PASSWORD = Read-Host "Local Neo4j password"
    docker compose -f compose.neo4j.yml up -d
    .\.venv\Scripts\python.exe -m rag.neo4j_store
Use same password environment variable in FastAPI terminal; restart backend. Browser: http://localhost:7474. Graph seed is idempotent for the fixed synthetic policy. No patient data stored in Neo4j. In Assistant RAG enable GraphRAG and generation to invoke Cypher + hybrid retrieval + LangChain LCEL + Qwen. If Neo4j is unavailable the UI explicitly reports hybrid fallback. If LangChain import fails, use Ollama HTTP fallback; other generation errors return exact evidence. Existing RAG benchmark measures original hybrid pipeline, not GraphRAG or LangChain; compare separately before claiming improvements.
Tests: python -m pytest -v. LangGraph parity test skips without package. Neo4j tests mock the database; run seed and query from UI for live validation. GraphRAG is limited to explicit entity matching and a one-hop contract graph, not general multi-hop reasoning or autonomous agents.
