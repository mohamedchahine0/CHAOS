import json
import tempfile
from pathlib import Path
from dataclasses import asdict
import streamlit as st
from documents.demo_pdf import generate_demo
from documents.extract import extract_claim
from documents.registry import register_claim
from agents.orchestrator import process_batch

st.title("Intake PDF • MediFlow AI")
st.warning("Uniquement PDF synthétiques au format MediFlow avec couche texte. Pas d'OCR, pas de données réelles.")
mode=st.radio("Source",["Lot de démonstration PDF","Un dossier PDF fictif"])
cid=st.text_input("Identifiant dossier","CLM-001") if mode.startswith("Un") else None
uploads=st.file_uploader("Facture et ordonnance",type="pdf",accept_multiple_files=True) if cid is not None else None
history=st.text_area("Historique annuel en millimes par assuré",'{"SYN-01":0,"SYN-02":0}' if cid is None else "{}")
rag=st.checkbox("RAG adaptatif",value=True)
persist=st.checkbox("Enregistrer les nouveaux dossiers dans le registre SQLite local (facultatif)")
if st.button("Extraire et traiter",type="primary"):
    results=[]
    try:
        h=json.loads(history)
        if not isinstance(h,dict):
            raise ValueError("INVALID_HISTORY_FORMAT")
        with tempfile.TemporaryDirectory() as temp:
            if cid is None:
                groups=generate_demo(temp)
            else:
                if not uploads or len(uploads)>2 or any(len(f.getvalue())>5_000_000 for f in uploads):
                    raise ValueError("UPLOAD_LIMIT_OR_MISSING_FILE")
                paths=[]
                for i,f in enumerate(uploads):
                    p=Path(temp)/f"{i}-{Path(f.name).name}"
                    p.write_bytes(f.getvalue());paths.append(str(p))
                groups={cid:paths}
            claims=[]
            for key,paths in groups.items():
                try:
                    claim=extract_claim(key,paths)
                    if persist and not register_claim("mediflow_intake.sqlite",claim,paths):
                        raise ValueError("DUPLICATE_PERSISTENT_REGISTRY")
                    claims.append(claim)
                except Exception as e:
                    results.append(dict(claim_id=key,status="HUMAN_REVIEW",exceptions=[str(e) if isinstance(e,ValueError) else type(e).__name__],proposed_millimes=None,evidence=[]))
            results.extend(asdict(r) for r in process_batch(claims,h,use_rag=rag))
        st.session_state["results"]=results
        # Complete missing fields for main dashboard.
        for r in results:
            r.setdefault("explanation","Extraction interrompue : revue humaine.")
            r.setdefault("latency_ms",0)
        st.session_state["reviews"]={}
        st.success("Traitement terminé. Les résultats sont aussi disponibles sur la page principale.")
    except Exception as e:
        st.error(f"Traitement interrompu : {type(e).__name__}")
for r in st.session_state.get("results",[]):
    with st.expander(f"{r['claim_id']} — {r['status']}"):
        st.json(r)
