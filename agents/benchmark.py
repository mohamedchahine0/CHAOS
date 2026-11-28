"""Small synthetic decision benchmark; independent expected labels, not a RAG evaluation."""
import json
from copy import deepcopy
from pathlib import Path
from statistics import median
from time import perf_counter
from agents.orchestrator import claim_from_dict, process_claim, process_batch

def run_benchmark():
    rows = json.loads((Path(__file__).resolve().parents[1] / "data/claims.json").read_text(encoding="utf-8"))
    a, b = map(claim_from_dict, rows[:2])
    unknown = deepcopy(a); unknown.invoice_items[0].code = "MED-Z"; unknown.prescription_codes.append("MED-Z")
    expired = deepcopy(a); expired.service_date = "2027-01-01"
    bad = deepcopy(a); bad.invoice_items[0].amount_millimes = -1
    cases = [
        ("normal", a, 0, "READY_FOR_REVIEW", 96000),
        ("missing prescription", b, 0, "MISSING_DOCUMENTS", None),
        ("annual cap", a, 450000, "READY_FOR_REVIEW", 50000),
        ("exhausted cap", a, 500000, "READY_FOR_REVIEW", 0),
        ("missing history", a, None, "HUMAN_REVIEW", None),
        ("unknown medication", unknown, 0, "HUMAN_REVIEW", None),
        ("expired policy", expired, 0, "HUMAN_REVIEW", None),
        ("negative amount", bad, 0, "HUMAN_REVIEW", None),
    ]
    report = []
    for name, claim, history, status, amount in cases:
        r = process_claim(claim, history)
        report.append(dict(case=name, expected_status=status, actual_status=r.status,
                           expected_amount=amount, actual_amount=r.proposed_millimes,
                           correct=(r.status, r.proposed_millimes)==(status, amount), latency_ms=r.latency_ms))
    batch = []
    for n in range(1000):
        c = deepcopy(a); c.claim_id=f"BENCH-{n}"; c.invoice_id=f"INV-BENCH-{n}"; c.member_id=f"SYN-BENCH-{n}"
        batch.append(c)
    start = perf_counter()
    result = process_batch(batch, {c.member_id: 0 for c in batch})
    elapsed = perf_counter()-start
    return dict(cases=report, accuracy=sum(x["correct"] for x in report)/len(report),
                median_latency_ms=median(x["latency_ms"] for x in report),
                batch_size=len(result), batch_seconds=elapsed, dossiers_per_second=len(result)/max(elapsed, 1e-9),
                batch_correct=sum(r.status=="READY_FOR_REVIEW" and r.proposed_millimes==96000 for r in result))

if __name__ == "__main__":
    print(json.dumps(run_benchmark(), indent=2, ensure_ascii=False))
