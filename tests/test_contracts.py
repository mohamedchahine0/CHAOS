from contracts import Claim, Result
from agents.orchestrator import group_exceptions, process_claim

def test_unimplemented_fails_closed():
    c = Claim('C1', None, None, None, None, None)
    r = process_claim(c)
    assert r.status == 'HUMAN_REVIEW'
    assert r.proposed_millimes is None

def test_grouping():
    r = [Result('C1', 'MISSING_DOCUMENTS', exceptions=['MISSING_RX']), Result('C2', 'MISSING_DOCUMENTS', exceptions=['MISSING_RX'])]
    assert group_exceptions(r) == {'MISSING_RX': ['C1','C2']}
