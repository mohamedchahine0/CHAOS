from contracts import Claim

def calculate_reimbursement(claim: Claim, policy: dict, already_reimbursed: int | None) -> dict:
    if already_reimbursed is None:
        raise ValueError("MISSING_REIMBURSEMENT_HISTORY")
    if type(already_reimbursed) is not int or already_reimbursed < 0:
        raise ValueError("INVALID_HISTORY")
    covered = set(policy["covered_codes"])
    rate = policy["rate_percent"]
    limit = policy["annual_limit_millimes"]
    if type(rate) is not int or not 0 <= rate <= 100 or type(limit) is not int or limit < 0:
        raise ValueError("INVALID_POLICY")
    if any(type(i.amount_millimes) is not int or i.amount_millimes <= 0 or
           type(i.quantity) is not int or i.quantity <= 0 for i in claim.invoice_items):
        raise ValueError("INVALID_INVOICE_ITEM")
    total = sum(i.amount_millimes for i in claim.invoice_items)
    eligible = sum(i.amount_millimes for i in claim.invoice_items if i.code in covered)
    theoretical = eligible * rate // 100
    remaining = max(0, limit - already_reimbursed)
    proposed = min(theoretical, remaining)
    return dict(total_millimes=total, eligible_millimes=eligible,
                excluded_millimes=total-eligible,
                excluded_codes=sorted({i.code for i in claim.invoice_items if i.code not in covered}),
                rate_percent=rate, theoretical_millimes=theoretical,
                remaining_limit_millimes=remaining, proposed_millimes=proposed,
                patient_share_millimes=total-proposed, cap_applied=proposed < theoretical)
