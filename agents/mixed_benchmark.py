"""Independent expected labels for a mixed 1,000-claim synthetic decision workload."""
import json
from collections import Counter
from copy import deepcopy
from pathlib import Path
from time import perf_counter
from statistics import median
from agents.orchestrator import claim_from_dict,process_batch,group_exceptions

def generate_mixed():
    row=json.loads((Path(__file__).resolve().parents[1]/"data/claims.json").read_text(encoding="utf-8"))[0]
    base=claim_from_dict(row)
    claims,expected,history=[],[],{}
    for i in range(1000):
        c=deepcopy(base)
        c.claim_id=f"MIX-{i:04d}"; c.member_id=f"SYN-MIX-{i:04d}"; c.invoice_id=f"MIX-INV-{i:04d}"
        history[c.member_id]=0
        if i<750:
            # Diverse amounts and caps, integer arithmetic; MED-X remains excluded.
            eligible=10000+137*i
            c.invoice_items[0].amount_millimes=eligible
            history[c.member_id]=450000 if i%5==0 else 0
            expected.append(("READY_FOR_REVIEW",min(eligible*80//100,500000-history[c.member_id]),None))
        elif i<850:
            c.document_types=["invoice"]; c.prescription_codes=[]
            expected.append(("MISSING_DOCUMENTS",None,"MISSING_PRESCRIPTION"))
        elif i<910:
            c.invoice_id=f"DUP-PAIR-{(i-850)//2}"
            expected.append(("HUMAN_REVIEW",None,"DUPLICATE_IN_BATCH"))
        elif i<960:
            c.prescription_codes=["MED-B"]
            expected.append(("HUMAN_REVIEW",None,"PRESCRIPTION_MISMATCH"))
        else:
            c.service_date="2027-01-01"
            expected.append(("HUMAN_REVIEW",None,"POLICY_NOT_VALID"))
        claims.append(c)
    return claims,history,expected

def run_mixed():
    claims,history,expected=generate_mixed()
    start=perf_counter()
    results=process_batch(claims,history,use_rag=False)
    seconds=perf_counter()-start
    correct=sum(r.status==status and r.proposed_millimes==amount and (reason is None or reason in r.exceptions)
                for r,(status,amount,reason) in zip(results,expected))
    groups=group_exceptions(results)
    return dict(n=len(results),correct=correct,accuracy=correct/len(results),seconds=seconds,
                throughput=len(results)/max(seconds,1e-9),median_latency_ms=median(r.latency_ms for r in results),
                statuses=dict(Counter(r.status for r in results)),exceptions={key:len(ids) for key,ids in groups.items()},
                proposed_millimes=sum(r.proposed_millimes or 0 for r in results),
                expected_distribution={"READY_FOR_REVIEW":750,"MISSING_DOCUMENTS":100,"HUMAN_REVIEW":150})

if __name__=="__main__":
    print(json.dumps(run_mixed(),ensure_ascii=False,indent=2))
