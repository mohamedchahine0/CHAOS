# Final validation
## Local run
From repository root:
    python -m pytest -q
    python -m agents.mixed_benchmark
    python -m evaluation.advanced
    python -m evaluation.advanced --llm --limit 20 --output qwen_report.json
The last command calls real Ollama for each question; no fabricated scores. Import qwen_report.json into Next.js > Performances > Évaluation de Qwen2.5.
Default retrieval uses TF-IDF character vectors, not semantic embeddings. Optional E5:
    python -m pip install sentence-transformers
    python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('intfloat/multilingual-e5-small').save('models/e5-small')"
PowerShell (same terminal as benchmark or API):
    $env:MEDIFLOW_EMBEDDINGS="1"
    $env:MEDIFLOW_EMBEDDING_MODEL=(Resolve-Path models/e5-small).Path
    python -m evaluation.advanced --output dense_report.json
Model download requires Internet; dense vectors cached in process. Reset MEDIFLOW_EMBEDDINGS to 0 for default comparison. The 20 questions are a development set with handwritten references, not an independent test.
BLEU is sentence BLEU-4 (effective order; add-one smoothing for n>=2), ROUGE-L is token LCS F1. Scores measure lexical overlap, not semantic entailment. Citation precision/recall use gold clause IDs. Fallbacks are counted separately. Mixed benchmark is 1000 structured synthetic claims, not 1000 PDFs or LLM calls. No staff-time reduction measured.
## Jury
Launch FastAPI, Next.js and Ollama locally. Demonstrate 2 actual PDF fixtures, the 96 TND proposal, exception grouping, Qwen grounded answer, then measured mixed workload and retriever comparison. Use the full generation report if available. No real medical data or automatic payments.
