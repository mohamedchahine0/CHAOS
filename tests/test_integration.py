from copy import deepcopy
from pathlib import Path
from documents.demo_pdf import generate_demo
from documents.extract import extract_claim
from documents.registry import register_claim
from agents.orchestrator import process_batch
from rag.retriever import retrieve
from rag.answer import answer_question
from evaluation.evaluate import evaluate

def test_pdf_roundtrip(tmp_path):
    groups=generate_demo(tmp_path)
    claims=[extract_claim(cid,paths) for cid,paths in groups.items()]
    assert len(claims)==2
    r=process_batch(claims,{"SYN-01":0,"SYN-02":0},use_rag=True)
    assert r[0].proposed_millimes==96000 and r[1].status=="MISSING_DOCUMENTS"
    assert any(e.page==1 for e in r[0].evidence)

def test_registry(tmp_path):
    groups=generate_demo(tmp_path)
    paths=groups["CLM-001"]
    claim=extract_claim("CLM-001",paths)
    db=tmp_path/"registry.sqlite"
    assert register_claim(db,claim,paths)
    assert not register_claim(db,claim,paths)
    clone=deepcopy(claim);clone.claim_id="OTHER";clone.invoice_id="OTHER"
    assert not register_claim(db,clone,paths)

def test_retrieval():
    found=retrieve("Quels médicaments sont couverts à 80 % ?","POL-DEMO-01",2)
    assert len(found)==2 and any(e.evidence_id=="C03" for e in found)
    assert retrieve("plafond","OTHER")==[]

def test_answer():
    answer,evidence,mode=answer_question("plafond annuel","POL-DEMO-01")
    assert mode=="extractive" and "[C04]" in answer

def test_evaluation():
    r=evaluate(2)
    assert r["n"]==20 and 0<=r["recall"]<=1 and 0<=r["mrr"]<=1
