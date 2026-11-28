"""Strict parser for synthetic, text-layer MediFlow PDFs; no OCR or inference."""
from pathlib import Path
from pypdf import PdfReader
from contracts import Claim, Item, Evidence

FIELDS = {"MEMBER_ID":"member_id", "POLICY_ID":"policy_id", "SERVICE_DATE":"service_date",
          "INVOICE_ID":"invoice_id", "PROVIDER_ID":"provider_id"}

def extract_claim(claim_id: str, paths: list[str]) -> Claim:
    fields = {v: None for v in FIELDS.values()}
    docs, items, codes, evidence = [], [], [], []
    for path in paths:
        reader = PdfReader(path)
        if reader.is_encrypted or len(reader.pages)>20:
            raise ValueError("PDF_ENCRYPTED_OR_TOO_LONG")
        pages = [(n, page.extract_text() or "") for n,page in enumerate(reader.pages,1)]
        lines = [(n,l.strip()) for n,t in pages for l in t.splitlines() if l.strip()]
        types = [l.split(":",1)[1].strip().lower() for n,l in lines if l.startswith("DOCUMENT_TYPE:")]
        if len(types)!=1 or types[0] not in {"invoice","prescription"}:
            raise ValueError("UNSUPPORTED_PDF_TEMPLATE_OR_NO_TEXT")
        doc = types[0]
        if doc in docs:
            raise ValueError("REPEATED_DOCUMENT_TYPE")
        docs.append(doc)
        for n,line in lines:
            key,sep,value = line.partition(":")
            value=value.strip()
            if not sep:
                continue
            if key in FIELDS:
                field=FIELDS[key]
                if value and fields[field] not in (None,value):
                    raise ValueError("CONFLICTING_"+key)
                if value:
                    fields[field]=value
            elif key=="ITEM" and doc=="invoice":
                code,qty,amount=value.split("|")
                items.append(Item(code.strip(),int(qty),int(amount)))
            elif key=="MEDICATION" and doc=="prescription":
                codes.append(value)
            elif key=="CLAIM_ID" and value!=claim_id:
                raise ValueError("CONFLICTING_CLAIM_ID")
            else:
                continue
            evidence.append(Evidence(Path(path).name,n,line,f"DOC-{len(evidence)+1:03d}"))
    return Claim(claim_id=claim_id,**fields,document_types=docs,invoice_items=items,
                 prescription_codes=codes,evidence=evidence)
