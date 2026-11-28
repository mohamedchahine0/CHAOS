# Pitch • MediFlow AI (3 minutes)
**0:00–0:30 | Problem** — Insurance staff repeatedly verify invoices, prescriptions and contract clauses. Their expertise should be used on exceptions rather than repetitive checking.

**0:30–1:10 | Solution** — MediFlow AI extracts synthetic PDF evidence, checks mandatory fields and duplicates, routes the claim, calculates a transparent proposal and independently checks the result. It groups exceptions and lets employees review evidence rather than blindly trusting an answer.

**1:10–2:10 | Live demo** — Open PDF Intake; run the synthetic lot with adaptive RAG. CLM-001: 150 TND invoice, 30 TND excluded, 96 TND proposed (history zero). CLM-002: missing prescription. Open the dashboard, grouped exceptions and human review. Change history for SYN-01 to 450000 millimes: proposed amount becomes 50 TND. Show policy question and retrieved clause.

**2:10–2:40 | Evaluation** — Show measured results of the 20-question retrieval development set and 1,000-claim synthetic benchmark. Do not claim measured time savings or generalization. Explain that the financial engine never delegates arithmetic to an LLM.

**2:40–3:00 | Impact** — Reduce repeated checking, maintain traceability, reserve judgment for employees. Next steps: real document formats and OCR with consent, richer policies, independent evaluation and secure infrastructure.

## Questions from the jury
- Why hybrid retrieval? Exact terms and lexical variations; optional dense semantic embeddings.
- Why human review? The output is a proposal, not an automatic payment.
- How prevent hallucination? Exact contract evidence, deterministic arithmetic and independent critic.
- Why no Neo4j? Four clauses do not justify graph infrastructure; relationships become useful for larger corpora.
- What remains? Production integration, external benchmark, OCR, additional benefits and security.
