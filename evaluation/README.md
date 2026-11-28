# Évaluation à réaliser (membre 2 + membre 3)
- 5 à 10 questions de développement distinctes; 20 questions golden annotées et figées avant le test.
- Format: question_id, question, policy_id, claim_id, expected_answer, relevant_evidence_ids, expected_action (si applicable).
- Comparer BM25, vectoriel et hybride sur les mêmes questions avec sources pertinentes connues, avant le LLM: Precision@5, Recall@5, F1, MRR, latence.
- Évaluer ensuite exactitude des réponses, citations réellement supportées, abstention, exactitude des montants/actions, BLEU/ROUGE en secondaire.
- Mesurer séparément PDF -> résultat, question -> réponse, cache froid/chaud, débit et p50/p95; enregistrer les erreurs et appels API.
- Comparer le regroupement des exceptions et le traitement massif sur un corpus synthétique annoté. Ne pas annoncer de chiffres avant les tests.
