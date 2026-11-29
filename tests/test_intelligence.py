import pytest
from agents.orchestrator import claim_from_dict,process_claim
from agents.workflow import process_graph
from rag.neo4j_store import entities
import rag.graph_rag as gr
from contracts import Evidence

def test_entities():
    assert set(entities("MED-X et plafond annuel"))=={"MED-X","limit"}

def test_graph_rag(monkeypatch):
    e=Evidence("policy_demo.json",None,"preuve","C04")
    monkeypatch.setattr(gr,"retrieve_graph",lambda *args:[e])
    monkeypatch.setattr(gr,"retrieve",lambda *args,**kw:[e])
    a,proofs,mode,backend,engine,ids=gr.ask("plafond","POL-DEMO-01")
    assert mode=="extractive" and backend=="neo4j_hybrid" and ids==["C04"] and len(proofs)==1

def test_graph_fallback(monkeypatch):
    def fail(*args): raise ConnectionError()
    monkeypatch.setattr(gr,"retrieve_graph",fail)
    assert gr.ask("plafond annuel","POL-DEMO-01")[3]=="hybrid_neo4j_unavailable"

def test_langgraph_parity():
    pytest.importorskip("langgraph")
    import json
    from pathlib import Path
    rows=json.loads((Path(__file__).resolve().parents[1]/"data/claims.json").read_text(encoding="utf-8"))
    for row in rows:
        c=claim_from_dict(row)
        for h in [0,450000,None]:
            r=process_graph(c,h);expected=process_claim(c,h)
            assert r.engine=="langgraph" and r.trace[-1]=="human_review"
            assert (r.status,r.proposed_millimes,r.exceptions)==(expected.status,expected.proposed_millimes,expected.exceptions)

def test_neo4j_exact_clause(monkeypatch):
    import rag.neo4j_store as store
    monkeypatch.setattr(store,"query",lambda *a,**kw:[{"id":"C04","text":"false text"}])
    assert store.retrieve_graph("plafond annuel","POL-DEMO-01")==[]
