"""Optional local SQLite registry: atomic recording of synthetic claims, not payment."""
import hashlib
import sqlite3
from pathlib import Path

def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def register_claim(db_path, claim, paths):
    hashes=[file_hash(p) for p in paths]
    if not claim.claim_id or not claim.invoice_id or not claim.provider_id or not hashes:
        raise ValueError("MISSING_REGISTRY_KEY")
    if len(set(hashes))!=len(hashes):
        return False
    with sqlite3.connect(db_path) as db:
        db.execute("CREATE TABLE IF NOT EXISTS intake (claim_id TEXT PRIMARY KEY, provider TEXT NOT NULL, invoice TEXT NOT NULL, UNIQUE(provider,invoice))")
        db.execute("CREATE TABLE IF NOT EXISTS documents (digest TEXT PRIMARY KEY, claim_id TEXT NOT NULL)")
        try:
            with db:
                db.execute("INSERT INTO intake VALUES (?,?,?)",(claim.claim_id,claim.provider_id,claim.invoice_id))
                db.executemany("INSERT INTO documents VALUES (?,?)",[(h,claim.claim_id) for h in hashes])
            return True
        except sqlite3.IntegrityError:
            return False
