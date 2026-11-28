# ClaimCheck Health — RAG module (prototype)

**AI prepares the claim; the employee decides.**

This folder is a self-contained, fictional-data RAG component for the ClaimCheck Health prototype. It is designed to be added to an existing GitHub repository.

## What it does

1. Loads fictional contract, disease, medicine and claim-process reference records from JSON.
2. Converts each record into searchable text.
3. Splits longer text into overlapping chunks.
4. Creates semantic embeddings with `sentence-transformers`.
5. Retrieves relevant chunks using cosine similarity.
6. Optionally sends the retrieved context to Gemini to draft an evidence-grounded explanation.

The vector index is built in memory when the app starts. No real patient data or external medical references are included.

## Important limitations

- All names, diseases, medicines, prices, coverage limits and rules in `data/knowledge_base/` are invented solely for software demonstration.
- This is **not** a medical, legal, insurance or reimbursement authority.
- Retrieval is informational. It must not approve, reject, diagnose, prescribe or make a final claim decision.
- An employee must review the original documents and make the decision.
- Do not place real patient information, API keys or confidential contract data in this demo repository.
- The Gemini call is optional. Without `GEMINI_API_KEY`, the module returns retrieved context and a transparent demo response.

## Files

```text
claimcheck_rag/
├── data/knowledge_base/
│   ├── contracts.json
│   ├── diseases.json
│   ├── medicines.json
│   └── claim_rules.json
├── src/
│   ├── __init__.py
│   └── rag.py
├── tests/
│   └── test_rag.py
├── .env.example
└── requirements.txt
```

## Setup

Python 3.10 or newer is recommended.

```bash
pip install -r requirements.txt
```

The first semantic search run downloads the embedding model `sentence-transformers/all-MiniLM-L6-v2`. If the environment has no internet access and the model is not already cached, model loading will fail. In that case, enable internet for the initial Kaggle run or use a pre-downloaded model.

## Run a local demo

From the `claimcheck_rag` folder:

```bash
python -m src.rag
```

For Gemini generation, set `GEMINI_API_KEY` in your environment or Kaggle Secrets. Never commit the actual key.

## Use it from another Python file or notebook

```python
from src.rag import ClaimCheckRAG

rag = ClaimCheckRAG.from_directory("data/knowledge_base")
result = rag.ask(
    "What fictional supporting documents are listed for a medicine reimbursement claim?",
    top_k=4,
)

print(result["answer"])
for item in result["sources"]:
    print(item["source"], item["score"], item["text"])
```

If your project uses a different folder layout, adjust the directory passed to `from_directory`.

## Integration contract for teammates

The main app can call:

```python
result = rag.ask(question, top_k=4)
```

The returned dictionary contains:
- `answer`: Gemini-generated draft if configured, otherwise a demo response based on retrieved context.
- `context`: concatenated retrieved passages.
- `sources`: list of retrieved passages with source filename, record ID and similarity score.
- `mode`: `"gemini"` or `"demo"`.

The RAG module does not replace structured claim validation. Exact IDs, arithmetic, eligibility checks and final claim decisions should remain in deterministic application logic and human review.

## GitHub contribution

Add the `src/`, `data/`, `tests/`, `requirements.txt`, `.env.example` and `README.md` files to your own branch, for example `rag-development`.

Before merging, coordinate with the repository owner to avoid overwriting their existing README or requirements file. If those files already exist, merge the relevant sections/dependencies instead of replacing them.
