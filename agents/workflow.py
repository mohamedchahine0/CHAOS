"""LangGraph deterministic decision workflow. No LLM can authorize payments."""
from datetime import date
from functools import lru_cache
from time import perf_counter
from typing import TypedDict, Any
from contracts import Claim, Result
from agents.orchestrator import load_policy, policy_evidence, process_claim
from agents.verification import verify_claim
from agents.calculation import calculate_reimbursement
from agents.critic import critique

class State(TypedDict, total=False):
    claim: Claim
    history: int | None
    use_rag: bool
    policy: dict
    calculation: dict
    proofs: list
    mode: str
    status: str
    exceptions: list
    explanation: str
    amount: int | None
    trace: list

def step(state,name,**updates):
    return {"trace":state.get("trace",[])+[name],**updates}

def stop(state,name,status,issues,explanation):
    return step(state,name,status=status,exceptions=issues,explanation=explanation,amount=None)

def verify(state):
    c=state["claim"]; p=load_policy()
    if c.policy_id!=p["policy_id"]:
        return stop(state,"verification","HUMAN_REVIEW",["UNKNOWN_POLICY"],"Contrat inconnu ou absent.")
    issues=verify_claim(c,p)
    missing=[d for d in p["required_documents"] if d not in c.document_types]
    if missing:
        return stop(state,"verification","MISSING_DOCUMENTS",issues,"Pièces obligatoires manquantes : "+", ".join(missing))
    if issues:
        return stop(state,"verification","HUMAN_REVIEW",issues,"Contrôle documentaire non conforme.")
    try:
        valid=date.fromisoformat(p["valid_from"])<=date.fromisoformat(c.service_date)<=date.fromisoformat(p["valid_to"])
    except (ValueError,TypeError):
        return stop(state,"verification","HUMAN_REVIEW",["PROCESSING_ERROR"],"Date non interprétable.")
    if not valid:
        return stop(state,"verification","HUMAN_REVIEW",["POLICY_NOT_VALID"],"Date hors couverture.")
    h=state["history"]
    if h is None:
        return stop(state,"verification","HUMAN_REVIEW",["MISSING_REIMBURSEMENT_HISTORY"],"Historique annuel non fourni.")
    if type(h) is not int or h<0:
        return stop(state,"verification","HUMAN_REVIEW",["INVALID_HISTORY"],"Historique annuel invalide.")
    if any(i.code not in set(p["covered_codes"])|{"MED-X"} for i in c.invoice_items):
        return stop(state,"verification","HUMAN_REVIEW",["UNKNOWN_MEDICATION"],"Couverture inconnue : avis humain requis.")
    return step(state,"verification",policy=p)

def calculate(state):
    return step(state,"calculation",calculation=calculate_reimbursement(state["claim"],state["policy"],state["history"]))

def evidence(state):
    c=state["calculation"]
    use=state["use_rag"] and bool(c["excluded_codes"] or c["cap_applied"])
    proofs,mode=policy_evidence(state["policy"],state["claim"],use)
    return step(state,"retrieval" if use else "structured_policy",proofs=proofs,mode=mode)

def critic(state):
    c=state["calculation"]
    issues=critique(state["claim"],state["policy"],state["history"],c,state["proofs"])
    if issues:
        return stop(state,"critic","HUMAN_REVIEW",issues,"Contrôle indépendant non conforme.")
    amount=c["proposed_millimes"]
    explanation=(f"Proposition {amount/1000:.3f} TND ; taux {c['rate_percent']} % ; "
                 f"exclusions : {', '.join(c['excluded_codes']) or 'aucune'} ; "
                 f"plafond restant {c['remaining_limit_millimes']/1000:.3f} TND. "
                 +("Plafond appliqué. " if c["cap_applied"] else "")+state["mode"])
    return step(state,"critic",status="READY_FOR_REVIEW",exceptions=[],amount=amount,explanation=explanation)

def handoff(state):
    return step(state,"human_review")

@lru_cache(maxsize=1)
def build():
    from langgraph.graph import StateGraph, START, END
    g=StateGraph(State)
    for name,fn in [("verification",verify),("calculation",calculate),("evidence",evidence),("critic",critic),("human_review",handoff)]:
        g.add_node(name,fn)
    g.add_edge(START,"verification")
    g.add_conditional_edges("verification",lambda s:"human_review" if s.get("status") else "calculation",{"human_review":"human_review","calculation":"calculation"})
    g.add_edge("calculation","evidence")
    g.add_edge("evidence","critic")
    g.add_edge("critic","human_review")
    g.add_edge("human_review",END)
    return g.compile()

def process_graph(claim, already_reimbursed=None, *, use_rag=False):
    start=perf_counter()
    try:
        flow=build()
    except ImportError:
        r=process_claim(claim,already_reimbursed,use_rag=use_rag)
        r.engine="python_fallback"
        return r
    try:
        s=flow.invoke({"claim":claim,"history":already_reimbursed,"use_rag":use_rag,"trace":[]})
        return Result(claim.claim_id,s["status"],s.get("amount"),sorted(set(s["exceptions"])),
                      list(claim.evidence)+s.get("proofs",[]),s["explanation"],
                      round((perf_counter()-start)*1000,3),engine="langgraph",trace=s["trace"])
    except Exception as exc:
        return Result(claim.claim_id,"HUMAN_REVIEW",exceptions=["PROCESSING_ERROR"],
                      explanation="Workflow interrompu : "+type(exc).__name__,engine="langgraph_error",
                      latency_ms=round((perf_counter()-start)*1000,3))
