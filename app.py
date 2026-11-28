import json
from pathlib import Path
import streamlit as st
from contracts import Claim, Item
from agents.orchestrator import process_batch, group_exceptions

st.set_page_config(page_title='MediFlow AI', layout='wide')
st.title('MediFlow AI — espace de développement')
st.warning('Squelette technique : extraction, RAG et moteur de décision à implémenter. Données fictives uniquement.')
if st.button('Charger les deux dossiers JSON de départ'):
    rows = json.loads((Path(__file__).parent / 'data/claims.json').read_text())
    claims = [Claim(**{**r, 'invoice_items': [Item(**x) for x in r['invoice_items']]}) for r in rows]
    results = process_batch(claims)
    st.dataframe([{'Dossier': r.claim_id, 'Statut': r.status, 'Exceptions': ', '.join(r.exceptions)} for r in results])
    st.json(group_exceptions(results))
