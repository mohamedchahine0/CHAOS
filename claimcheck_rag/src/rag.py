"""
ClaimCheck Health — Retrieval-Augmented Generation prototype.

All bundled knowledge-base content is fictional demo data.
The module retrieves reference passages and optionally asks Gemini
to draft an answer grounded in those passages. It never decides a claim.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

import numpy as np

DEFAULT_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
DEFAULT_GEMINI_MODEL = "gemini-2.0-flash"


@dataclass
class DocumentChunk:
    text: str
    source: str
    record_id: str
    title: str


def _normalise_text(value: str) -> str:
    return re.sub(r"\s+", " ", str(value)).strip()


def chunk_text(text: str, chunk_size: int = 450, overlap: int = 70) -> list[str]:
    """Split text into word-based chunks with overlap."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be >= 0 and smaller than chunk_size")

    words = _normalise_text(text).split()
    if not words:
        return []

    chunks = []
    start = 0
    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunks.append(" ".join(words[start:end]))
        if end == len(words):
            break
        start = end - overlap
    return chunks


def load_json_documents(directory: str | Path) -> list[DocumentChunk]:
    """Load JSON knowledge files. Each file must contain a list of records."""
    directory = Path(directory)
    if not directory.exists():
        raise FileNotFoundError(f"Knowledge-base directory not found: {directory}")

    documents: list[DocumentChunk] = []
    for path in sorted(directory.glob("*.json")):
        with path.open("r", encoding="utf-8") as handle:
            records = json.load(handle)
        if not isinstance(records, list):
            raise ValueError(f"{path.name} must contain a JSON list of records")

        for index, record in enumerate(records):
            if not isinstance(record, dict):
                continue
            record_id = str(record.get("id", f"{path.stem}-{index}"))
            title = _normalise_text(record.get("title", ""))
            body = _normalise_text(record.get("text", ""))
            combined = _normalise_text(f"{title}. {body}")
            if not combined:
                continue
            for part_number, part in enumerate(chunk_text(combined)):
                documents.append(
                    DocumentChunk(
                        text=part,
                        source=path.name,
                        record_id=f"{record_id}#chunk-{part_number + 1}",
                        title=title,
                    )
                )
    return documents


class ClaimCheckRAG:
    """Semantic retrieval with optional Gemini answer generation."""

    def __init__(
        self,
        documents: Iterable[DocumentChunk],
        embedding_model: str = DEFAULT_MODEL,
        gemini_model: str = DEFAULT_GEMINI_MODEL,
        use_gemini: bool = True,
    ):
        self.documents = list(documents)
        if not self.documents:
            raise ValueError("No knowledge-base documents were loaded.")

        # Lazy dependency use: fail with a clear message if package/model unavailable.
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise ImportError(
                "Install dependencies with: pip install -r requirements.txt"
            ) from exc

        self.encoder = SentenceTransformer(embedding_model)
        texts = [doc.text for doc in self.documents]
        vectors = self.encoder.encode(
            texts, convert_to_numpy=True, normalize_embeddings=True
        )
        self.vectors = np.asarray(vectors, dtype=np.float32)
        self.gemini_model = gemini_model
        self.use_gemini = use_gemini

    @classmethod
    def from_directory(
        cls,
        directory: str | Path,
        **kwargs: Any,
    ) -> "ClaimCheckRAG":
        docs = load_json_documents(directory)
        return cls(docs, **kwargs)

    def retrieve(self, query: str, top_k: int = 4) -> list[dict[str, Any]]:
        """Return the top semantic matches, with cosine similarity scores."""
        query = _normalise_text(query)
        if not query:
            raise ValueError("query cannot be empty")
        if top_k < 1:
            raise ValueError("top_k must be at least 1")

        query_vector = self.encoder.encode(
            [query], convert_to_numpy=True, normalize_embeddings=True
        )[0]
        scores = self.vectors @ np.asarray(query_vector, dtype=np.float32)
        indexes = np.argsort(scores)[::-1][: min(top_k, len(self.documents))]

        results = []
        for index in indexes:
            doc = self.documents[int(index)]
            results.append({
                "text": doc.text,
                "source": doc.source,
                "record_id": doc.record_id,
                "title": doc.title,
                "score": float(scores[int(index)]),
            })
        return results

    def _generate_with_gemini(self, query: str, context: str) -> str | None:
        api_key = os.getenv("GEMINI_API_KEY")
        if not self.use_gemini or not api_key:
            return None

        try:
            from google import genai
            client = genai.Client(api_key=api_key)
            prompt = f"""
You are assisting an employee in a fictional health-claim software demo.
Use only the supplied retrieved context. Do not invent rules or facts.
If the context does not answer the question, say that the knowledge base
does not contain enough information. Distinguish demo data from real facts.
Do not diagnose, prescribe, approve, reject, or make a final claim decision.
The employee is responsible for reviewing original documents and deciding.

RETRIEVED CONTEXT:
{context}

QUESTION:
{query}

Write a concise draft explanation and identify which retrieved source IDs
support it. Do not treat similarity scores as proof.
"""
            response = client.models.generate_content(
                model=self.gemini_model,
                contents=prompt,
            )
            return getattr(response, "text", None) or str(response)
        except Exception as exc:
            # Keep demo retrieval usable if Gemini is unavailable.
            return f"Gemini generation was unavailable ({type(exc).__name__}). Retrieved context is provided for employee review."

    def ask(self, query: str, top_k: int = 4) -> dict[str, Any]:
        """Retrieve context and return a Gemini draft or transparent demo response."""
        sources = self.retrieve(query, top_k=top_k)
        context = "\n\n".join(
            f"[{item['source']} | {item['record_id']} | {item['title']}]\n{item['text']}"
            for item in sources
        )
        answer = self._generate_with_gemini(query, context)
        mode = "gemini" if answer and os.getenv("GEMINI_API_KEY") and self.use_gemini else "demo"

        if answer is None:
            answer = (
                "DEMO MODE — No Gemini answer was generated. The passages below "
                "are the most semantically relevant fictional reference records. "
                "An employee must review the original documents and make the decision.\n\n"
                + context
            )

        return {
            "answer": answer,
            "context": context,
            "sources": sources,
            "mode": mode,
        }


def main() -> None:
    project_root = Path(__file__).resolve().parents[1]
    kb_dir = project_root / "data" / "knowledge_base"
    print("Loading fictional ClaimCheck Health knowledge base...")
    rag = ClaimCheckRAG.from_directory(kb_dir)
    print(f"Loaded {len(rag.documents)} text chunks.")
    question = "Which sample documents are listed in the demo claim workflow?"
    result = rag.ask(question, top_k=3)
    print(f"\nMode: {result['mode']}\n")
    print(result["answer"])


if __name__ == "__main__":
    main()
