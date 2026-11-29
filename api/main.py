from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
from time import perf_counter
from fastapi.responses import Response
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from pydantic import BaseModel, Field, StrictInt
from agents.orchestrator import process_batch, claim_from_dict, group_exceptions
from agents.benchmark import run_benchmark
from documents.demo_pdf import generate_demo
from documents.extract import extract_claim
from evaluation.evaluate import evaluate
from rag.answer import answer_question

app=FastAPI(title="MediFlow API",version="1.0.0")
ROOT=Path(__file__).resolve().parents[1]

class DemoRequest(BaseModel):
    history: dict[str,StrictInt]=Field(default_factory=lambda:{"SYN-01":0,"SYN-02":0})
    use_rag: bool=True
    source: str="pdf"

class Query(BaseModel):
    question: str=Field(min_length=1,max_length=500)
    generate: bool=False
    graph: bool=False

class BatchRequest(BaseModel):
    claims: list[dict]=Field(min_length=1,max_length=1000)
    history: dict[str,StrictInt]
    use_rag: bool=True

def output(claims,history,use_rag):
    processor=None
    if os.environ.get("MEDIFLOW_LANGGRAPH")=="1":
        from agents.workflow import process_graph
        processor=process_graph
    result=process_batch(claims,history,use_rag=use_rag,processor=processor)
    return {"results":[asdict(r) for r in result],"groups":group_exceptions(result)}

@app.get("/health")
def health():
    return {"status":"ok","scope":"synthetic-only"}

@app.post("/demo")
def demo(body:DemoRequest):
    if body.source=="pdf":
        with TemporaryDirectory() as tmp:
            claims=[extract_claim(cid,paths) for cid,paths in generate_demo(tmp).items()]
    elif body.source=="json":
        claims=[claim_from_dict(row) for row in json.loads((ROOT/"data/claims.json").read_text(encoding="utf-8"))]
    else:
        raise HTTPException(400,"Unknown source")
    return output(claims,body.history,body.use_rag)

@app.post("/batch")
def batch(body:BatchRequest):
    try:
        claims=[claim_from_dict(row) for row in body.claims]
        return output(claims,body.history,body.use_rag)
    except (TypeError,ValueError,KeyError):
        raise HTTPException(400,"Invalid synthetic claim format")

@app.post("/pdf")
def pdf(claim_id:str=Form(...),history:str=Form("{}"),files:list[UploadFile]=File(...)):
    if not claim_id.strip() or len(claim_id)>80 or not 1<=len(files)<=2:
        raise HTTPException(400,"One or two PDFs required")
    try:
        h=json.loads(history)
        if not isinstance(h,dict) or any(type(v) is not int or v<0 for v in h.values()):
            raise ValueError("Invalid history")
        with TemporaryDirectory() as tmp:
            paths=[]
            for i,f in enumerate(files):
                contents=f.file.read(5_000_001)
                if len(contents)>5_000_000 or not contents.startswith(b"%PDF-"):
                    raise ValueError("Invalid PDF or size")
                p=Path(tmp)/f"{i}-{Path(f.filename or 'document.pdf').name}"
                p.write_bytes(contents)
                paths.append(str(p))
            claim=extract_claim(claim_id,paths)
        return output([claim],h,True)
    except Exception as e:
        raise HTTPException(400,f"Extraction failed: {type(e).__name__}")

@app.post("/rag")
def rag(body:Query):
    start=perf_counter()
    if body.graph:
        from rag.graph_rag import ask
        answer,evidence,mode,backend,engine,ids=ask(body.question,"POL-DEMO-01",body.generate)
    else:
        answer,evidence,mode=answer_question(body.question,"POL-DEMO-01",body.generate)
        backend,engine,ids="hybrid","ollama_http" if body.generate else "none",[]
    return {"answer":answer,"evidence":[asdict(e) for e in evidence],"mode":mode,"latency_ms":round((perf_counter()-start)*1000,2),"retrieval_backend":backend,"generation_engine":engine,"graph_clauses":ids}

@app.get("/benchmark")
def benchmark():
    return {"decision":run_benchmark(),"retrieval":evaluate(2)}

from agents.mixed_benchmark import run_mixed
from evaluation.advanced import compare_retrievers, evaluate_generation

@app.get("/benchmark/advanced")
def advanced_benchmark():
    return {"mixed":run_mixed(),"retrievers":compare_retrievers()}

@app.post("/benchmark/generation")
def generation_benchmark():
    # Bounded interactive preview. Full 20-case run is available through the CLI.
    return evaluate_generation(limit=1)

from documents.ocr import recognize,suggestions,sample,document_hints
from rag.knowledge_graph import graph

@app.get("/knowledge")
def knowledge():
    if os.environ.get("MEDIFLOW_NEO4J_PASSWORD"):
        try:
            from rag.neo4j_store import read_graph
            return read_graph()
        except Exception:
            return {**graph(),"backend":"python_fallback"}
    return {**graph(),"backend":"python"}

@app.get("/samples/{kind}")
def sample_document(kind:str):
    try:
        return Response(sample(kind),media_type="image/png",headers={"Content-Disposition":f'attachment; filename="specimen-{kind}.png"'})
    except ValueError:
        raise HTTPException(404,"Spécimen inconnu")
    except ImportError:
        raise HTTPException(503,"Installer requirements-ocr.txt")

@app.post("/ocr")
def ocr(file:UploadFile=File(...),language:str=Form("eng")):
    data=file.file.read(8_000_001)
    if not data or len(data)>8_000_000:
        raise HTTPException(400,"Fichier vide ou supérieur à 8 Mo")
    try:
        result=recognize(data,Path(file.filename or "document").name,language)
        text="\n".join(p["text"] for p in result["pages"])
        result["suggestions"]=suggestions(text)
        result["document_hints"]=document_hints(text)
        return result
    except ImportError:
        raise HTTPException(503,"Installer requirements-ocr.txt")
    except Exception as exc:
        raise HTTPException(400,"Lecture impossible : "+type(exc).__name__+". Vérifier Tesseract, langue et format.")

from api.dossier_routes import router as dossier_router
app.include_router(dossier_router)
