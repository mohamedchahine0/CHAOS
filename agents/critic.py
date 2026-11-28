from contracts import Claim, Evidence

def critique(claim: Claim, policy: dict, history: int, calculation: dict, evidence: list[Evidence]) -> list[str]:
    """Independent integer arithmetic and evidence check, not an LLM."""
    covered = set(policy["covered_codes"])
    total = sum(item.amount_millimes for item in claim.invoice_items)
    eligible = total - sum(item.amount_millimes for item in claim.invoice_items if item.code not in covered)
    expected = min(eligible * policy["rate_percent"] // 100,
                   max(0, policy["annual_limit_millimes"] - history))
    reasons = []
    if calculation["proposed_millimes"] != expected or not 0 <= expected <= total:
        reasons.append("CRITIC_AMOUNT_MISMATCH")
    clauses = {c["id"]: c["text"] for c in policy["clauses"]}
    valid = {e.evidence_id for e in evidence if clauses.get(e.evidence_id) == e.quote}
    if not {"C01", "C02", "C03", "C04"}.issubset(valid):
        reasons.append("CRITIC_MISSING_POLICY_EVIDENCE")
    return reasons
