from contracts import Claim

def verify_claim(claim: Claim, policy: dict) -> list[str]:
    issues = []
    for doc in policy["required_documents"]:
        if doc not in claim.document_types:
            issues.append(f"MISSING_{doc.upper()}")
    for name in ("claim_id", "member_id", "policy_id", "service_date", "invoice_id", "provider_id"):
        if not getattr(claim, name):
            issues.append(f"MISSING_{name.upper()}")
    if not claim.invoice_items:
        issues.append("EMPTY_INVOICE")
    for item in claim.invoice_items:
        if type(item.quantity) is not int or item.quantity <= 0:
            issues.append("INVALID_QUANTITY")
        if type(item.amount_millimes) is not int or item.amount_millimes <= 0:
            issues.append("INVALID_AMOUNT")
        if "prescription" in claim.document_types and item.code not in claim.prescription_codes:
            issues.append("PRESCRIPTION_MISMATCH")
    return sorted(set(issues))
