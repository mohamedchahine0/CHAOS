"""Reproducible retrieval and Qwen generation evaluation on synthetic development data."""
import argparse
import json
import math
import re
from collections import Counter
from pathlib import Path
from statistics import mean, median
from time import perf_counter
from evaluation.evaluate import evaluate
from rag.answer import answer_question
from rag.retriever import tokens

def compare_retrievers():
    return [evaluate(k,method) for k in (1,2) for method in ("bm25","vector","hybrid")]

def bleu4(reference, candidate):
    """Sentence BLEU-4, add-one smoothing for n>=2, effective order for short candidates."""
    r,c=tokens(reference),tokens(candidate)
    if not c or not r:
        return 0.0
    logs=[]
    for n in range(1,min(4,len(c))+1):
        rc=Counter(tuple(r[i:i+n]) for i in range(len(r)-n+1))
        cc=Counter(tuple(c[i:i+n]) for i in range(len(c)-n+1))
        matched=sum((rc&cc).values())
        count=sum(cc.values())
        if n==1 and matched==0:
            return 0.0
        p=matched/count if n==1 else (matched+1)/(count+1)
        logs.append(math.log(p))
    return math.exp(min(0,1-len(r)/len(c))+mean(logs))

def rouge_l(reference,candidate):
    r,c=tokens(reference),tokens(candidate)
    if not r or not c:
        return 0.0
    prev=[0]*(len(c)+1)
    for a in r:
        row=[0]
        for j,b in enumerate(c,1):
            row.append(prev[j-1]+1 if a==b else max(prev[j],row[-1]))
        prev=row
    return 2*prev[-1]/(len(r)+len(c))

def evaluate_generation(limit=20):
    rows=json.loads((Path(__file__).parent/"golden.json").read_text(encoding="utf-8"))[:limit]
    details=[]
    for row in rows:
        start=perf_counter()
        answer,evidence,mode=answer_question(row["question"],"POL-DEMO-01",True)
        elapsed=(perf_counter()-start)*1000
        generated=mode in {"generated_grounded","generated_unverified"}
        selected=mode=="selected_grounded"
        content=answer.split("\nSources :",1)[0]
        sources=answer.split("\nSources :",1)[1] if "\nSources :" in answer else ""
        ids=set(re.findall(r"\[(C\d+)\]",sources)) if generated or selected else set()
        relevant=set(row["relevant"])
        overlap=len(ids&relevant)
        details.append(dict(question=row["question"],reference=row["reference"],answer=content,mode=mode,
                            citations=sorted(ids),expected=sorted(relevant),latency_ms=elapsed,
                            bleu4=bleu4(row["reference"],content) if generated else None,
                            rouge_l=rouge_l(row["reference"],content) if generated else None,
                            citation_precision=overlap/max(1,len(ids)) if generated or selected else None,
                            citation_recall=overlap/len(relevant) if generated or selected else None))
        # Do not spend 20 timeouts on a server that is unavailable.
        if mode=="extractive_fallback" and len(details)==1:
            break
    generated=[d for d in details if d["mode"] in {"generated_grounded","generated_unverified"}]
    metrics={key:mean(d[key] for d in generated) if generated else None for key in ("bleu4","rouge_l","citation_precision","citation_recall")}
    selected=[d for d in details if d["mode"]=="selected_grounded"]
    return dict(requested=len(rows),attempted=len(details),generated=len(generated),selected=len(selected),selection_citation_recall=mean(d["citation_recall"] for d in selected) if selected else None,selection_citation_precision=mean(d["citation_precision"] for d in selected) if selected else None,median_selection_latency_ms=median(d["latency_ms"] for d in selected) if selected else None,fallbacks=len(details)-len(generated)-len(selected),guardrail_rejections=sum(d["mode"]=="extractive_guardrail" for d in details),grounded_generations=sum(d["mode"]=="generated_grounded" for d in details),
                median_generation_latency_ms=median(d["latency_ms"] for d in generated) if generated else None,
                **metrics,details=details)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--llm",action="store_true")
    p.add_argument("--limit",type=int,default=20,choices=range(1,21))
    p.add_argument("--output",default="benchmark_report.json")
    args=p.parse_args()
    report={"retrievers":compare_retrievers()}
    if args.llm:
        report["generation"]=evaluate_generation(args.limit)
    Path(args.output).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v if k!="retrievers" else [{x:y for x,y in d.items() if x!="details"} for d in v] for k,v in report.items()},ensure_ascii=False,indent=2))
