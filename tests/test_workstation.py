from documents.ocr import suggestions
from rag.knowledge_graph import graph
from fastapi.testclient import TestClient
from api.main import app

def test_suggestions():
    assert suggestions("Assure: SYN-03\nContrat: POL-DEMO-01\nDate: 2026-11-25")["member_id"]=="SYN-03"
    assert suggestions("unknown")=={}

def test_graph():
    g=graph()
    assert any(e["source"]=="C03" and e["target"]=="MED-X" and e["relation"]=="exclut" for e in g["edges"])
    ids={n["id"] for n in g["nodes"]}
    assert all(e["source"] in ids and e["target"] in ids for e in g["edges"])
    assert TestClient(app).get("/knowledge").status_code==200

def test_ocr_api_mock(monkeypatch):
    import api.main as m
    monkeypatch.setattr(m,"recognize",lambda *a:{"filename":"sample.png","pages":[{"page":1,"text":"Assure: SYN-03","method":"ocr"}],"latency_ms":1})
    r=TestClient(app).post("/ocr",files={"file":("sample.png",b"mock","image/png")})
    assert r.status_code==200 and r.json()["suggestions"]["member_id"]=="SYN-03"
