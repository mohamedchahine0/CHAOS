import rag.answer as qa

def test_qwen_valid(monkeypatch):
    monkeypatch.setattr(qa,"ollama_chat",lambda q,e:{"answer":"Le plafond annuel est de 500 TND.","citations":["C04"]})
    answer,evidence,mode=qa.answer_question("plafond annuel","POL-DEMO-01",True)
    assert mode=="generated_unverified" and "[C04]" in answer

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
