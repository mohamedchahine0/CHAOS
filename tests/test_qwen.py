import rag.answer as qa

def test_qwen_valid(monkeypatch):
    monkeypatch.setattr(qa,"ollama_chat",lambda q,e:{"answer":next(x.quote for x in e if x.evidence_id=="C04"),"citations":["C04"]})
    answer,evidence,mode=qa.answer_question("plafond annuel","POL-DEMO-01",True)
    assert mode=="generated_grounded" and "[C04]" in answer

def test_qwen_bad_citation(monkeypatch):
    monkeypatch.setattr(qa,"ollama_chat",lambda q,e:{"answer":"Texte","citations":["C99"]})
    answer,evidence,mode=qa.answer_question("plafond annuel","POL-DEMO-01",True)
    assert mode=="extractive_fallback" and "[C04]" in answer

def test_qwen_unavailable(monkeypatch):
    def fail(*args):
        raise ConnectionError()
    monkeypatch.setattr(qa,"ollama_chat",fail)
    assert qa.answer_question("plafond annuel","POL-DEMO-01",True)[2]=="extractive_fallback"

def test_qwen_disabled(monkeypatch):
    def fail(*args):
        raise AssertionError("No LLM call expected")
    monkeypatch.setattr(qa,"ollama_chat",fail)
    assert qa.answer_question("plafond annuel","POL-DEMO-01",False)[2]=="extractive"

import pytest
@pytest.mark.parametrize("q,c,bad",[
    ("Le contrat commence le 1 janvier ?","C01","Non, le contrat ne commence pas le 1 janvier."),
    ("Quels documents sont obligatoires ?","C02","La facture, l'ordonnance et les documents MED-A et MED-B."),
    ("Le plafond est-il de 500 TND ?","C04","Non, le plafond n'est pas de 500 TND."),
    ("Comment tenir compte des remboursements antérieurs ?","C04","Déduire les montants des dépenses actuelles."),
])
def test_guardrail_blocks_hallucinations(monkeypatch,q,c,bad):
    monkeypatch.setattr(qa,"ollama_chat",lambda q,e:{"answer":bad,"citations":[c]})
    answer,evidence,mode=qa.answer_question(q,"POL-DEMO-01",True)
    assert mode=="extractive_guardrail"
    assert bad not in answer and any(x.evidence_id==c for x in evidence)

@pytest.mark.parametrize("payload",[{"citations":["C04"]},{"answer":"","citations":["C04"]}])
def test_selection_only(monkeypatch,payload):
    monkeypatch.setattr(qa,"ollama_chat",lambda q,e:payload)
    answer,evidence,mode=qa.answer_question("plafond annuel","POL-DEMO-01",True)
    assert mode=="selected_grounded"
    assert answer==next(e.quote for e in evidence if e.evidence_id=="C04")+"\nSources : [C04]"

def test_unknown_selected_id(monkeypatch):
    monkeypatch.setattr(qa,"ollama_chat",lambda q,e:{"citations":["C99"]})
    assert qa.answer_question("plafond annuel","POL-DEMO-01",True)[2]=="extractive_guardrail"
