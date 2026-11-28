import json
from pathlib import Path
from statistics import mean,median
from time import perf_counter
from rag.retriever import retrieve, vector_mode

def evaluate(k=2, method="hybrid"):
    rows=json.loads((Path(__file__).parent/"golden.json").read_text(encoding="utf-8"))
    details=[]
    for row in rows:
        start=perf_counter()
        found=[e.evidence_id for e in retrieve(row["question"],"POL-DEMO-01",k,method=method)]
        relevant=set(row["relevant"])
        hits=len(set(found)&relevant)
        precision=hits/max(len(found),1)
        recall=hits/len(relevant)
        details.append(dict(question=row["question"],expected=row["relevant"],retrieved=found,
                            hit_at_k=int(hits>0),precision=precision,recall=recall,
                            f1=2*precision*recall/max(precision+recall,1e-9),
                            reciprocal_rank=next((1/i for i,x in enumerate(found,1) if x in relevant),0),
                            latency_ms=(perf_counter()-start)*1000))
    return dict(method=method,vector_mode=vector_mode() if method!="bm25" else "none",k=k,n=len(rows),hit_at_k=mean(d["hit_at_k"] for d in details),
                precision=mean(d["precision"] for d in details),recall=mean(d["recall"] for d in details),
                f1=mean(d["f1"] for d in details),mrr=mean(d["reciprocal_rank"] for d in details),
                median_latency_ms=median(d["latency_ms"] for d in details),details=details)

if __name__=="__main__":
    print(json.dumps(evaluate(),ensure_ascii=False,indent=2))
