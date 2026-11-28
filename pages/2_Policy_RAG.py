import streamlit as st
from rag.answer import answer_question
from evaluation.evaluate import evaluate

st.title("Assistant contractuel • RAG")
st.caption("Contrat fictif uniquement. La recherche hybride récupère les clauses; le moteur financier reste déterministe.")
st.info("Mode par défaut : BM25 + TF-IDF caractères. Embeddings denses facultatifs avec modèle local.")
q=st.text_input("Question","Quels médicaments sont couverts à 80 % ?")
generate=st.checkbox("Génération locale Qwen2.5 via Ollama")
if st.button("Rechercher"):
    try:
        answer,evidence,mode=answer_question(q,"POL-DEMO-01",generate)
        st.caption(mode)
        if mode=="extractive_fallback":
            st.warning("Qwen2.5 indisponible ou réponse non conforme : clauses exactes affichées.")
        if mode=="generated_unverified":
            st.warning("Réponse générée non vérifiée : comparer aux citations exactes ci-dessous.")
        st.write(answer)
        for e in evidence:
            st.write(f"[{e.evidence_id}] {e.quote}")
    except Exception as e:
        st.error(type(e).__name__)
st.subheader("Évaluation du retriever")
st.caption("20 questions synthétiques, 4 clauses : jeu de développement, non validation externe.")
k=st.slider("Top-k",1,4,2)
if st.button("Évaluer"):
    report=evaluate(k)
    cols=st.columns(4)
    for col,key in zip(cols,["recall","precision","f1","mrr"]):
        col.metric(key.upper(),f"{report[key]:.3f}")
    st.write(f"Latence médiane : {report['median_latency_ms']:.3f} ms")
    st.dataframe(report["details"],use_container_width=True)
