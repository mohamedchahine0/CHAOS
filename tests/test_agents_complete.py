import json
from copy import deepcopy
from pathlib import Path
import pytest
from agents.orchestrator import claim_from_dict, process_claim, process_batch, group_exceptions, load_policy
from agents.calculation import calculate_reimbursement
from agents.critic import critique
from agents.benchmark import run_benchmark

@pytest.fixture
def claims():
    rows=json.loads((Path(__file__).resolve().parents[1]/"data/claims.json").read_text(encoding="utf-8"))
    return [claim_from_dict(r) for r in rows]

@pytest.mark.parametrize("history,amount", [(0,96000),(450000,50000),(500000,0)])
def test_amount(claims, history, amount):
    r=process_claim(claims[0],history)
    assert (r.status,r.proposed_millimes)==("READY_FOR_REVIEW",amount)
    assert {e.evidence_id for e in r.evidence} >= {"C01","C02","C03","C04"}

def test_missing(claims):
    r=process_claim(claims[1],0)
    assert r.status=="MISSING_DOCUMENTS" and r.proposed_millimes is None
    assert "MISSING_PRESCRIPTION" in r.exceptions

@pytest.mark.parametrize("history", [None,-1,True])
def test_history(claims,history):
    r=process_claim(claims[0],history)
    assert r.status=="HUMAN_REVIEW" and r.proposed_millimes is None

def test_unknown_policy(claims):
    claims[0].policy_id="NO"
    assert "UNKNOWN_POLICY" in process_claim(claims[0],0).exceptions

def test_expired(claims):
    claims[0].service_date="2027-01-01"
    assert "POLICY_NOT_VALID" in process_claim(claims[0],0).exceptions

def test_unknown_med(claims):
    claims[0].invoice_items[0].code="MED-Z"
    claims[0].prescription_codes.append("MED-Z")
    assert "UNKNOWN_MEDICATION" in process_claim(claims[0],0).exceptions

def test_mismatch(claims):
    claims[0].prescription_codes=[]
    assert "PRESCRIPTION_MISMATCH" in process_claim(claims[0],0).exceptions

def test_negative(claims):
    claims[0].invoice_items[0].amount_millimes=-1
    assert "INVALID_AMOUNT" in process_claim(claims[0],0).exceptions

def test_duplicate(claims):
    clone=deepcopy(claims[0]); clone.claim_id="OTHER"
    results=process_batch([claims[0],clone],{"SYN-01":0})
    assert all("DUPLICATE_IN_BATCH" in r.exceptions and r.proposed_millimes is None for r in results)

def test_batch_cap(claims):
    clone=deepcopy(claims[0]); clone.claim_id="OTHER"; clone.invoice_id="OTHER-INV"
    results=process_batch([claims[0],clone],{"SYN-01":400000})
    assert [r.proposed_millimes for r in results]==[96000,4000]

def test_grouping(claims):
    results=process_batch(claims,{"SYN-01":0,"SYN-02":0})
    assert group_exceptions(results)=={"MISSING_PRESCRIPTION":["CLM-002"]}

def test_critic_rejects_wrong_amount(claims):
    policy=load_policy()
    calculation=calculate_reimbursement(claims[0],policy,0)
    calculation["proposed_millimes"]=123
    assert "CRITIC_AMOUNT_MISMATCH" in critique(claims[0],policy,0,calculation,[])

def test_rag_stub_fallback(claims):
    r=process_claim(claims[0],0,use_rag=True)
    assert r.status=="READY_FOR_REVIEW" and r.proposed_millimes==96000

def test_benchmark():
    report=run_benchmark()
    assert report["accuracy"]==1 and report["batch_correct"]==1000
