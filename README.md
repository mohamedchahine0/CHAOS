# MediFlow AI — Integrated hackathon demo
**Synthetic health-insurance claims only.** Automate repetitive checks and route judgment calls to staff. No automatic payments.

## Run
```bash
python -m pip install -r requirements.txt
python -m pytest -q
python -m agents.benchmark
python -m evaluation.evaluate
python -m streamlit run app.py
```
Open the main dashboard, PDF Intake and Policy RAG pages. On PDF Intake, choose the demonstration lot, enable adaptive RAG and click Extract and process. The first claim proposes 96 TND, the second requests the missing prescription. The main dashboard displays both.

## Architecture
PDF text extraction with page evidence → schema Claim → duplicate detection (batch + optional SQLite registry) → supervisor → deterministic verification and integer reimbursement → conditional contract retrieval → independent arithmetic/quote critic → review queue, exception groups and export.

Retrieval defaults to BM25 + character TF-IDF vectors with reciprocal rank fusion. Optional dense embeddings: install requirements-ai.txt, set MEDIFLOW_EMBEDDINGS=1 and MEDIFLOW_EMBEDDING_MODEL to a local multilingual E5 model folder. Optional Gemini answer generation: install requirements-ai.txt, set GEMINI_API_KEY locally, opt in on the RAG page. Never publish keys. Generated answers are not verified and never authorize money. No LLM required for demo.

## Evaluation
Run pytest and the two benchmarks. The retrieval benchmark includes 20 hand-written development questions over four clauses. Report actual recall@k, precision@k, F1, MRR, latency. Decision benchmark: eight labeled scenarios and 1,000 synthetic claims. These are not independent production validation or measured staff savings.

## Scope
One fictional medicine policy, one year, tagged searchable PDFs only. No OCR, handwriting, real health data, consultation/surgery policy, production authentication or payment. History is supplied by the user, and within-batch proposals reserve the cap. SQLite registry records intake only, not approval or payment. Human review is session-local. The deterministic critic is not an LLM. Neo4j is not required for this small corpus. The integrated branch does not replace teammates' branches; reconcile before merging.
