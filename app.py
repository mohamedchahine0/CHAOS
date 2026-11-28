import json
from dataclasses import asdict
from pathlib import Path
import streamlit as st
from agents.orchestrator import claim_from_dict, process_batch, group_exceptions
from agents.benchmark import run_benchmark

ROOT=Path(__file__).resolve().parent
st.set_page_config(page_title="MediFlow AI", page_icon="🩺", layout="wide")
st.title("MediFlow AI")
st.caption("Claims Intelligence • Assurance santé • Prototype fictif")
st.info("Aucun paiement automatique. Les montants sont des propositions à valider par un employé. Ne chargez aucune donnée médicale réelle.")
with st.sidebar:
    st.header("Configuration")
    source=st.radio("Source", ["Démonstration JSON", "Lot JSON fictif"])
    upload=st.file_uploader("Lot de dossiers", type=["json"]) if source=="Lot JSON fictif" else None
    use_rag=st.checkbox("Activer le RAG adaptatif si disponible", value=False)
    st.caption("Le moteur déterministe reste la référence. Si le RAG est absent, les clauses structurées servent de preuve.")
    st.markdown("**Historique annuel (TND)**")
    history_json=st.text_area("Par identifiant assuré, en millimes", value='{"SYN-01": 0, "SYN-02": 0}' if source=="Démonstration JSON" else '{}', key=source)
    st.caption("Valeurs fictives uniquement. Historique absent = revue humaine.")
    run=st.button("Traiter le lot", type="primary", use_container_width=True)
if run:
    try:
        rows=json.loads((ROOT/"data/claims.json").read_text(encoding="utf-8")) if source=="Démonstration JSON" else json.loads(upload.getvalue()) if upload else None
        history=json.loads(history_json)
        if not isinstance(rows,list) or not isinstance(history,dict):
            raise ValueError("Lot JSON ou historique invalide")
        claims=[claim_from_dict(row) for row in rows]
        results=process_batch(claims,history,use_rag=use_rag)
        st.session_state["results"]=[asdict(r) for r in results]
        st.session_state["reviews"]={}
    except Exception as e:
        st.session_state.pop("results",None)
        st.error(f"Lot non traité : {type(e).__name__}")
tabs=st.tabs(["Tableau de bord","Exceptions","Revue humaine","Benchmark"])
results=st.session_state.get("results",[])
with tabs[0]:
    if not results:
        st.write("Chargez le lot de démonstration via la barre latérale.")
    else:
        ready=[r for r in results if r["status"]=="READY_FOR_REVIEW"]
        c1,c2,c3,c4=st.columns(4)
        c1.metric("Dossiers",len(results))
        c2.metric("Prêts à vérifier",len(ready))
        c3.metric("Exceptions",len(results)-len(ready))
        c4.metric("Propositions (TND)",f"{sum(r['proposed_millimes'] or 0 for r in ready)/1000:.3f}")
        st.dataframe([{"Dossier":r["claim_id"],"Statut":r["status"],"Montant TND":None if r["proposed_millimes"] is None else r["proposed_millimes"]/1000,"Motifs":", ".join(r["exceptions"]),"Latence ms":r["latency_ms"]} for r in results],use_container_width=True,hide_index=True)
        st.download_button("Exporter les propositions JSON",json.dumps(results,ensure_ascii=False,indent=2),"mediflow_results.json","application/json")
with tabs[1]:
    grouped={}
    for r in results:
        for reason in r["exceptions"]:
            grouped.setdefault(reason,[]).append(r["claim_id"])
    if not grouped:
        st.write("Aucune exception dans le lot affiché.")
    for reason, ids in sorted(grouped.items(),key=lambda pair:-len(pair[1])):
        with st.expander(f"{reason} — {len(ids)} dossier(s)"):
            st.write(", ".join(ids))
with tabs[2]:
    if results:
        reviews=st.session_state.setdefault("reviews",{})
        idx=st.selectbox("Sélection du dossier",range(len(results)),format_func=lambda i:f"{i+1}. {results[i]['claim_id']} | {results[i]['status']}")
        r=results[idx]
        st.write(r["explanation"])
        st.write("Motifs :",", ".join(r["exceptions"]) or "Aucun")
        for proof in r["evidence"]:
            st.markdown(f"**{proof['evidence_id']}** — {proof['source']}")
            st.write(proof["quote"])
        options=["À examiner","Demander des pièces","Escalader"]
        if r["status"]=="READY_FOR_REVIEW":
            options.append("Proposition vérifiée")
        decision=st.selectbox("Décision de l'employé",options,key=f"decision_{idx}")
        note=st.text_area("Note interne (facultative)",key=f"note_{idx}")
        if st.button("Enregistrer la revue (session)"):
            reviews[str(idx)]={"claim_id":r["claim_id"],"decision":decision,"note":note}
            st.success("Revue enregistrée dans cette session, sans paiement.")
        st.download_button("Exporter les revues",json.dumps(reviews,ensure_ascii=False,indent=2),"mediflow_reviews.json","application/json")
    else:
        st.write("Aucun dossier à examiner.")
with tabs[3]:
    st.caption("8 scénarios synthétiques avec résultats attendus et lot de 1 000 dossiers fictifs. Pas une mesure du RAG ni du temps humain.")
    if st.button("Exécuter le benchmark"):
        st.session_state["benchmark"]=run_benchmark()
    if "benchmark" in st.session_state:
        b=st.session_state["benchmark"]
        c1,c2,c3=st.columns(3)
        c1.metric("Exactitude décision + montant",f"{b['accuracy']:.0%}")
        c2.metric("Débit (dossiers/s)",f"{b['dossiers_per_second']:.0f}")
        c3.metric("Latence médiane (ms)",f"{b['median_latency_ms']:.3f}")
        st.write(f"Lot synthétique : {b['batch_correct']}/{b['batch_size']} propositions attendues.")
        st.dataframe(b["cases"],hide_index=True,use_container_width=True)
