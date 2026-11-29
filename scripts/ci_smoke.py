import json
from pathlib import Path
from time import sleep
from documents.ocr import sample, recognize, suggestions
from rag.neo4j_store import seed, retrieve_graph
from agents.orchestrator import claim_from_dict
from agents.workflow import process_graph

def main():
    report={}
    for kind in ("invoice","prescription"):
        result=recognize(sample(kind),kind+".png")
        hints=suggestions(result["pages"][0]["text"])
        assert result["pages"][0]["method"]=="ocr"
        assert hints.get("member_id")=="SYN-03", hints
        report[kind]={"latency_ms":result["latency_ms"],"fields":hints}
    for attempt in range(20):
        try:
            g=seed()
            break
        except Exception:
            if attempt==19: raise
            sleep(3)
    clauses=retrieve_graph("MED-X et plafond annuel","POL-DEMO-01")
    assert {e.evidence_id for e in clauses}=={"C03","C04"}
    report["neo4j"]={"nodes":len(g["nodes"]),"edges":len(g["edges"]),"clauses":[e.evidence_id for e in clauses]}
    row=json.loads(Path("data/claims.json").read_text(encoding="utf-8"))[0]
    r=process_graph(claim_from_dict(row),0,use_rag=True)
    assert r.engine=="langgraph" and r.proposed_millimes==96000
    report["langgraph"]={"engine":r.engine,"trace":r.trace,"proposed_millimes":r.proposed_millimes}
    Path("ci_smoke_report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
