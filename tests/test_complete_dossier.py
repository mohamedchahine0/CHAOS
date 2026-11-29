import pytest
from fastapi.testclient import TestClient
from api.main import app
from documents.complete_dossier import sample_pdf,analyze,inspect_pages

@pytest.fixture
def client(tmp_path,monkeypatch):
    pytest.importorskip("pymupdf")
    monkeypatch.setenv("MEDIFLOW_DOSSIER_DB",str(tmp_path/"registry.sqlite3"))
    return TestClient(app)

def test_complete_pdf(client):
    pdf=client.get("/dossiers/sample")
    assert pdf.status_code==200
    r=client.post("/dossiers/analyze",files={"file":("case.pdf",pdf.content,"application/pdf")})
    assert r.status_code==200,r.text
    d=r.json();a=d["analysis"]
    assert len(a["pages"])==4 and not a["issues"] and not a["missing"],a
    assert a["summary"]["invoice_total_millimes"]==150000
    assert client.post("/dossiers/"+d["id"]+"/confirm",json={"confirmed":False,"history_millimes":0}).status_code==400
    result=client.post("/dossiers/"+d["id"]+"/confirm",json={"confirmed":True,"history_millimes":0}).json()
    assert result["result"]["proposed_millimes"]==96000,result
    saved=client.post("/dossiers/"+d["id"]+"/review",json={"decision":"Proposition vérifiée","note":"Test fictif"}).json()
    assert saved["reviews"][0]["note"]=="Test fictif"
    assert client.get("/dossiers/"+d["id"]).json()["result"]["proposed_millimes"]==96000
    assert len(client.get("/dossiers").json())==1

def test_missing_and_conflict(client):
    a=analyze(sample_pdf(),"demo.pdf")
    pages=[p for p in a["pages"] if p["kind"]!="prescription"]
    assert "prescription" in inspect_pages(pages,"demo.pdf")["missing"]
    a["pages"][1]["text"]=a["pages"][1]["text"].replace("SYN-04","SYN-99")
    assert "CONTRADICTION_MEMBER_ID" in inspect_pages(a["pages"],"demo.pdf")["issues"]

def test_cap(client):
    d=client.post("/dossiers/analyze",files={"file":("case.pdf",sample_pdf(),"application/pdf")}).json()
    r=client.post("/dossiers/"+d["id"]+"/confirm",json={"confirmed":True,"history_millimes":450000}).json()
    assert r["result"]["proposed_millimes"]==50000
