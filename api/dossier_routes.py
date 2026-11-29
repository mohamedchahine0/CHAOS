import os
from dataclasses import asdict
from pathlib import Path
from fastapi import APIRouter,File,Form,HTTPException,UploadFile
from fastapi.responses import Response
from pydantic import BaseModel,Field,StrictInt
from documents.complete_dossier import analyze,sample_pdf
from api import dossier_store as store
from agents.orchestrator import claim_from_dict,process_claim
from agents.workflow import process_graph

router=APIRouter(prefix="/dossiers",tags=["Dossiers complets"])
class Confirm(BaseModel):
    confirmed: bool
    history_millimes: StrictInt | None=Field(default=None,ge=0)
class Review(BaseModel):
    decision: str
    note: str=Field(default="",max_length=2000)

@router.get("/sample")
def sample(scanned:bool=False):
    return Response(sample_pdf(scanned),media_type="application/pdf",headers={"Content-Disposition":'attachment; filename="MediFlow_dossier_complet'+('_scan' if scanned else '')+'.pdf"'})

@router.post("/analyze")
def upload(file:UploadFile=File(...),language:str=Form("eng")):
    data=file.file.read(20_000_001)
    if not data or len(data)>20_000_000: raise HTTPException(400,"PDF de 20 Mo maximum")
    if language not in {"eng","fra","fra+eng","ara"}: raise HTTPException(400,"Langue invalide")
    try: return store.create(analyze(data,Path(file.filename or "dossier.pdf").name,language))
    except ValueError as exc: raise HTTPException(400,str(exc))
    except Exception as exc: raise HTTPException(400,"Lecture impossible : "+type(exc).__name__)

@router.get("")
def listing(): return store.listing()
@router.get("/{id}")
def get(id:str):
    value=store.get(id)
    if not value: raise HTTPException(404,"Dossier introuvable")
    return value

@router.post("/{id}/confirm")
def confirm(id:str,body:Confirm):
    record=get(id)
    if record["result"] is not None: return record
    if not body.confirmed: raise HTTPException(400,"Confirmation humaine obligatoire")
    a=record["analysis"];c=a["claim"]
    if a["missing"] or a["issues"]:
        result=dict(claim_id=c.get("claim_id") or "INCONNU",status="MISSING_DOCUMENTS" if a["missing"] else "HUMAN_REVIEW",proposed_millimes=None,exceptions=["MISSING_"+x.upper() for x in a["missing"]]+a["issues"],evidence=c["evidence"],explanation="Pièces ou cohérence à vérifier avant toute proposition.",engine="dossier_validation",trace=["document_validation","human_review"],latency_ms=0)
    else:
        processor=process_graph if os.environ.get("MEDIFLOW_LANGGRAPH")=="1" else process_claim
        result=asdict(processor(claim_from_dict(c),body.history_millimes,use_rag=True))
    return store.save_result(id,result)

@router.post("/{id}/review")
def review(id:str,body:Review):
    record=get(id)
    if not record["result"]: raise HTTPException(409,"Traiter le dossier avant la revue")
    allowed={"Demander des pièces","Escalader"}
    if record["result"]["status"]=="READY_FOR_REVIEW": allowed.add("Proposition vérifiée")
    if body.decision not in allowed: raise HTTPException(400,"Décision incompatible avec le statut")
    return store.review(id,body.decision,body.note)
