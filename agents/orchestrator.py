import json
from collections import Counter
from datetime import date
from pathlib import Path
from time import perf_counter
from contracts import Claim, Result, Evidence, Item
from agents.verification import verify_claim
from agents.calculation import calculate_reimbursement
from agents.critic import critique

ROOT = Path(__file__).resolve().parents[1]

def load_policy():
    return json.loads((ROOT / "data/policy_demo.json").read_text(encoding="utf-8"))

def claim_from_dict(row):
    return Claim(**{**row, "invoice_items": [Item(**i) for i in row.get("invoice_items", [])],
                    "evidence": [Evidence(**e) for e in row.get("evidence", [])]})

def policy_evidence(policy, claim, use_rag=False):
    """Structured policy is authoritative. Optional colleague retriever adds exact, validated passages."""
    clauses = {c["id"]: c["text"] for c in policy["clauses"]}
    exact = [Evidence("policy_demo.json", None, value, key) for key, value in clauses.items()]
    if not use_rag:
        return exact, "Clauses structurées (mode déterministe)."
    try:
        from rag.retriever import retrieve
        question = "Documents, validité, taux, couverture et plafond des médicaments " + ", ".join(
            sorted({i.code for i in claim.invoice_items}))
        found = retrieve(question, claim.policy_id, k=5)
        valid = {e.evidence_id: e for e in found if clauses.get(e.evidence_id) == e.quote}
        if not valid:
            return exact, "RAG sans passage vérifiable ; repli sur clauses structurées."
        # Only exact matched passages are accepted; authoritative policy completes missing clauses.
        return [valid.get(e.evidence_id, e) for e in exact], f"RAG : {len(valid)} clause(s) vérifiée(s), complétées par le contrat."
    except Exception:
        return exact, "RAG indisponible ; repli sur clauses structurées."

def process_claim(claim: Claim, already_reimbursed: int | None = None, *, use_rag=False) -> Result:
    start = perf_counter()
    evidence = list(claim.evidence)
    def finish(status, exceptions, explanation, amount=None):
        return Result(claim.claim_id, status, amount, sorted(set(exceptions)), evidence,
                      explanation, round((perf_counter()-start)*1000, 3))
    try:
        policy = load_policy()
        if claim.policy_id != policy["policy_id"]:
            return finish("HUMAN_REVIEW", ["UNKNOWN_POLICY"], "Contrat inconnu ou absent.")
        issues = verify_claim(claim, policy)
        missing = [doc for doc in policy["required_documents"] if doc not in claim.document_types]
        if missing:
            return finish("MISSING_DOCUMENTS", issues, "Pièces obligatoires manquantes : " + ", ".join(missing))
        if issues:
            return finish("HUMAN_REVIEW", issues, "Contrôle documentaire non conforme.")
        service = date.fromisoformat(claim.service_date)
        if not date.fromisoformat(policy["valid_from"]) <= service <= date.fromisoformat(policy["valid_to"]):
            return finish("HUMAN_REVIEW", ["POLICY_NOT_VALID"], "Date hors couverture.")
        if already_reimbursed is None:
            return finish("HUMAN_REVIEW", ["MISSING_REIMBURSEMENT_HISTORY"], "Historique annuel non fourni.")
        if type(already_reimbursed) is not int or already_reimbursed < 0:
            return finish("HUMAN_REVIEW", ["INVALID_HISTORY"], "Historique annuel invalide.")
        # MED-X is the only explicit exclusion in the fictional C03 clause.
        if any(i.code not in set(policy["covered_codes"]) | {"MED-X"} for i in claim.invoice_items):
            return finish("HUMAN_REVIEW", ["UNKNOWN_MEDICATION"], "Couverture inconnue : avis humain requis.")
        calculation = calculate_reimbursement(claim, policy, already_reimbursed)
        # Adaptive routing: use optional RAG for exclusion/cap cases only; no generation for routine cases.
        complex_case = bool(calculation["excluded_codes"] or calculation["cap_applied"])
        proofs, mode = policy_evidence(policy, claim, use_rag and complex_case)
        evidence.extend(proofs)
        issues = critique(claim, policy, already_reimbursed, calculation, proofs)
        if issues:
            return finish("HUMAN_REVIEW", issues, "Contrôle indépendant non conforme.")
        amount = calculation["proposed_millimes"]
        explanation = (f"Proposition {amount/1000:.3f} TND ; taux {calculation['rate_percent']} % ; "
                       f"exclusions : {', '.join(calculation['excluded_codes']) or 'aucune'} ; "
                       f"plafond restant {calculation['remaining_limit_millimes']/1000:.3f} TND. "
                       + ("Plafond appliqué. " if calculation["cap_applied"] else "") + mode)
        return finish("READY_FOR_REVIEW", [], explanation, amount)
    except Exception as error:
        return finish("HUMAN_REVIEW", ["PROCESSING_ERROR"], f"Traitement interrompu ({type(error).__name__}).")

def process_batch(claims: list[Claim], history: dict[str, int] | None = None, *, use_rag=False, processor=None) -> list[Result]:
    """History keyed by member for the single demo policy/year. Proposals reserve capacity only in this batch."""
    processor = processor or process_claim
    balances = dict(history or {})
    ids = Counter(c.claim_id for c in claims if c.claim_id)
    keys = Counter((c.provider_id, c.invoice_id) for c in claims if c.provider_id and c.invoice_id)
    results = []
    for claim in claims:
        key = (claim.provider_id, claim.invoice_id)
        if ids[claim.claim_id] > 1 or keys[key] > 1:
            results.append(Result(claim.claim_id, "HUMAN_REVIEW", exceptions=["DUPLICATE_IN_BATCH"],
                                  explanation="Identifiant ou facture répété(e) ; vérifier avant toute proposition."))
            continue
        result = processor(claim, balances.get(claim.member_id), use_rag=use_rag)
        if result.status == "READY_FOR_REVIEW" and result.proposed_millimes is not None:
            balances[claim.member_id] += result.proposed_millimes
        results.append(result)
    return results

def group_exceptions(results: list[Result]) -> dict[str, list[str]]:
    groups = {}
    for result in results:
        for reason in sorted(set(result.exceptions)):
            groups.setdefault(reason, []).append(result.claim_id)
    return groups
