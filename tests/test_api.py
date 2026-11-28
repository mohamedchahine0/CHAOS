from fastapi.testclient import TestClient
from api.main import app

client=TestClient(app)

def test_health():
    assert client.get("/health").json()["status"]=="ok"

def test_demo():
    r=client.post("/demo",json={"source":"pdf","history":{"SYN-01":0,"SYN-02":0}})
    assert r.status_code==200
    rows=r.json()["results"]
    assert rows[0]["proposed_millimes"]==96000
    assert rows[1]["status"]=="MISSING_DOCUMENTS"

def test_rag():
    r=client.post("/rag",json={"question":"plafond annuel"})
    assert r.status_code==200 and "[C04]" in r.json()["answer"]
