from contracts import Claim, Result

def process_claim(claim: Claim) -> Result:
    """Member 3: orchestrate verification and decision; fail closed until implemented."""
    return Result(claim.claim_id, 'HUMAN_REVIEW', exceptions=['NOT_IMPLEMENTED'], explanation='Moteur de décision non implémenté.')

def process_batch(claims: list[Claim]) -> list[Result]:
    return [process_claim(c) for c in claims]

def group_exceptions(results: list[Result]) -> dict[str, list[str]]:
    groups: dict[str, list[str]] = {}
    for result in results:
        for reason in set(result.exceptions):
            groups.setdefault(reason, []).append(result.claim_id)
    return groups
