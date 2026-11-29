"""Run the actual local API against the professional client dossier. No fabricated results."""
import argparse
import json
from pathlib import Path
from time import perf_counter
import httpx

def validate(root,base):
    report={"scope":"fictional client, live local API","checks":[]}
    def check(name,condition,actual):
        report["checks"].append({"name":name,"passed":bool(condition),"actual":actual})
    with httpx.Client(base_url=base,timeout=180) as c:
        r=c.get("/health");r.raise_for_status()
        check("API health",r.json().get("status")=="ok",r.json())
        docs={}
        for kind,name in [("invoice","01_facture_pharmacie_scan.png"),("prescription","02_ordonnance_medicale_scan.png")]:
            t=perf_counter()
            with (root/name).open("rb") as f:
                r=c.post("/ocr",files={"file":(name,f,"image/png")},data={"language":"eng"})
            r.raise_for_status()
            docs[kind]=r.json()
            check("OCR "+kind,any(p["method"]=="ocr" for p in docs[kind]["pages"]),{"api_ms":round((perf_counter()-t)*1000,2),"ocr_ms":docs[kind]["latency_ms"],"hints":docs[kind]["document_hints"]})
        fields={}
        for d in docs.values():
            for k,v in d["suggestions"].items():
                if k in fields and fields[k]!=v: raise ValueError("Conflicting fields: "+k)
                fields[k]=v
        expected={"claim_id":"CLM-003","member_id":"SYN-03","policy_id":"POL-DEMO-01","service_date":"2026-11-25","invoice_id":"INV-003","provider_id":"PH-DEMO-01"}
        check("Identifiers",fields==expected,fields)
        items=docs["invoice"]["document_hints"]["invoice_items"]
        codes=docs["prescription"]["document_hints"]["prescription_codes"]
        check("Invoice items",items==[{"code":"MED-A","quantity":1,"total_tnd":"120.000"},{"code":"MED-X","quantity":1,"total_tnd":"30.000"}],items)
        check("Prescription codes",set(codes)=={"MED-A","MED-X"},codes)
        durations=docs["prescription"]["document_hints"]["duration_hints"]
        check("Prescription durations",sorted((d["code"],d["days"]) for d in durations)==[("MED-A",7),("MED-X",5)],durations)
        if not all(x["passed"] for x in report["checks"]):
            return report
        claim={**fields,"document_types":["invoice","prescription"],"invoice_items":[{"code":i["code"],"quantity":i["quantity"],"amount_millimes":int(i["total_tnd"].replace(".",""))} for i in items],"prescription_codes":codes,"evidence":[{"source":d["filename"],"page":p["page"],"quote":p["text"],"evidence_id":"OCR-"+kind+"-"+str(p["page"])} for kind,d in docs.items() for p in d["pages"]]}
        cases=[("complete",claim,0,"READY_FOR_REVIEW",96000),("cap",claim,450000,"READY_FOR_REVIEW",50000),("exhausted cap",claim,500000,"READY_FOR_REVIEW",0),("missing prescription",{**claim,"document_types":["invoice"],"prescription_codes":[]},0,"MISSING_DOCUMENTS",None),("mismatch",{**claim,"prescription_codes":["MED-A"]},0,"HUMAN_REVIEW",None),("expired",{**claim,"service_date":"2027-01-01"},0,"HUMAN_REVIEW",None)]
        for name,row,h,status,amount in cases:
            t=perf_counter()
            r=c.post("/batch",json={"claims":[row],"history":{"SYN-03":h},"use_rag":True});r.raise_for_status()
            v=r.json()["results"][0]
            check(name,(v["status"],v["proposed_millimes"])==(status,amount),{"status":v["status"],"amount_millimes":v["proposed_millimes"],"engine":v.get("engine"),"trace":v.get("trace"),"api_ms":round((perf_counter()-t)*1000,2)})
        r=c.post("/rag",json={"question":"Quel est le plafond annuel et MED-X est-il exclu ?","generate":True,"graph":True});r.raise_for_status()
        v=r.json()
        check("Live Neo4j + LangChain generation",v.get("retrieval_backend")=="neo4j_hybrid" and v.get("generation_engine")=="langchain_ollama" and v.get("mode")=="generated_unverified" and {"C03","C04"}.issubset(set(v.get("graph_clauses",[]))),v)
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("directory",type=Path)
    p.add_argument("--base",default="http://127.0.0.1:8000")
    p.add_argument("--output",type=Path,default=Path("client_validation.json"))
    a=p.parse_args()
    report=validate(a.directory,a.base)
    report["passed"]=sum(x["passed"] for x in report["checks"])
    report["total"]=len(report["checks"])
    a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=True,indent=2))
    raise SystemExit(0 if report["passed"]==report["total"] else 1)
