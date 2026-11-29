"""Local fictional dossier registry, immutable results and append-only reviews."""
import json,os,sqlite3
from contextlib import contextmanager
from pathlib import Path
from datetime import datetime,timezone
from uuid import uuid4

@contextmanager
def connect():
    path=Path(os.environ.get("MEDIFLOW_DOSSIER_DB",str(Path(__file__).resolve().parents[1]/"data"/"dossiers.sqlite3")))
    path.parent.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(path,timeout=10);c.row_factory=sqlite3.Row
    try:
        c.execute("PRAGMA journal_mode=WAL")
        c.execute("CREATE TABLE IF NOT EXISTS dossiers (id TEXT PRIMARY KEY, created TEXT NOT NULL, analysis TEXT NOT NULL, result TEXT)")
        c.execute("CREATE TABLE IF NOT EXISTS reviews (id INTEGER PRIMARY KEY, dossier_id TEXT NOT NULL, created TEXT NOT NULL, decision TEXT NOT NULL, note TEXT NOT NULL)")
        yield c
        c.commit()
    finally: c.close()

def now(): return datetime.now(timezone.utc).isoformat()
def create(a):
    id=uuid4().hex
    with connect() as c: c.execute("INSERT INTO dossiers VALUES(?,?,?,NULL)",(id,now(),json.dumps(a,ensure_ascii=False)))
    return get(id)
def get(id):
    with connect() as c:
        r=c.execute("SELECT * FROM dossiers WHERE id=?",(id,)).fetchone()
        if not r: return None
        reviews=[dict(x) for x in c.execute("SELECT created,decision,note FROM reviews WHERE dossier_id=? ORDER BY id",(id,))]
        return dict(id=id,created=r["created"],analysis=json.loads(r["analysis"]),result=json.loads(r["result"]) if r["result"] else None,reviews=reviews)
def save_result(id,result):
    with connect() as c: c.execute("UPDATE dossiers SET result=? WHERE id=? AND result IS NULL",(json.dumps(result,ensure_ascii=False),id))
    return get(id)
def review(id,decision,note):
    with connect() as c: c.execute("INSERT INTO reviews(dossier_id,created,decision,note) VALUES(?,?,?,?)",(id,now(),decision,note))
    return get(id)
def listing():
    with connect() as c: rows=c.execute("SELECT id,created,analysis,result FROM dossiers ORDER BY created DESC LIMIT 100").fetchall()
    out=[]
    for r in rows:
        a=json.loads(r["analysis"]);v=json.loads(r["result"]) if r["result"] else {}
        out.append(dict(id=r["id"],created=r["created"],filename=a["filename"],claim_id=a["claim"].get("claim_id"),status=v.get("status","EXTRACTED"),proposed_millimes=v.get("proposed_millimes")))
    return out
