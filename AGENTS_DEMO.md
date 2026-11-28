# MediFlow AI — moteur de décision et démonstration
Données et règles fictives uniquement. Aucun paiement ni décision médicale automatique.

## Exécuter
    python -m pip install -r requirements.txt
    python -m pytest -q
    python -m agents.benchmark
    python -m streamlit run app.py

## Architecture
Verification (pièces, champs, facture/ordonnance) → Supervisor (contrat/date/historique/route) → Calculation (millimes, exclusions, plafond) → Critic indépendant (montant et clauses) → proposition ou exception → revue humaine.

Le mode RAG adaptatif appelle rag.retriever.retrieve seulement pour exclusions/plafond, accepte les citations exactes du contrat et complète les preuves par les clauses structurées. Le mode fonctionne sans API ni modèle. Un retriever non implémenté est annoncé comme indisponible. Ce système est une orchestration de règles et outils, pas un ensemble de LLM autonomes.

## Démo
CLM-001 : facture 150 TND, MED-X exclu, proposition 96 TND si historique nul. CLM-002 : ordonnance absente. Historique 450 000 millimes pour SYN-01 → proposition plafonnée à 50 TND. Lancer le benchmark depuis le tableau de bord.

## Limites et intégration
- Données JSON, un contrat fictif de pharmacie et une année; pas de couverture réelle consultation/opération.
- Historique fourni explicitement par assuré; les propositions réservent le plafond dans un lot, sans persistance ni paiement. Vérifier les historiques/doublons inter-lots auprès du membre Documents avant production.
- Extraction PDF, déduplication SHA-256 persistante et véritable retriever hybride restent sous la responsabilité des deux autres branches. Les interfaces partagées n'ont pas été modifiées.
- Les revues sont temporaires et exportables; pas de système d'authentification, ni de stockage des données réelles.
- Benchmark synthétique 8 cas et 1000 dossiers; ne pas présenter ce résultat comme une validation clinique, un benchmark de retrieval ou une réduction mesurée du travail humain.
