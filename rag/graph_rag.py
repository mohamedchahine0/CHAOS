"""Graph-assisted RAG: exact Cypher clauses plus hybrid retrieval, with explicit fallback."""
from rag.retriever import retrieve
from rag.neo4j_store import retrieve_graph
from rag.answer import answer_from_evidence,ollama_chat

def ask(question,policy_id,generate=False):
    hybrid=retrieve(question,policy_id,k=2)
    try:
        graph=retrieve_graph(question,policy_id)
        backend="neo4j_hybrid" if graph else "hybrid_no_graph_match"
    except Exception:
        graph=[];backend="hybrid_neo4j_unavailable"
    evidence=list({e.evidence_id:e for e in graph+hybrid}.values())[:4]
    engine="none"
    def call(q,e):
        nonlocal engine
        try:
            from rag.langchain_pipeline import generate as lc_generate
            result=lc_generate(q,e)
            engine="langchain_ollama"
            return result
        except ImportError:
            engine="ollama_http_fallback"
            return ollama_chat(q,e)
        except Exception:
            engine="langchain_failed"
            raise
    answer,proofs,mode=answer_from_evidence(question,evidence,generate,call)
    return answer,proofs,mode,backend,engine,[e.evidence_id for e in graph]
