"""Generate synthetic, searchable PDF fixtures with pypdf (no external service)."""
from pathlib import Path
import json
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject

def make_pdf(path, lines):
    writer=PdfWriter()
    page=writer.add_blank_page(width=595,height=842)
    font=DictionaryObject({NameObject("/Type"):NameObject("/Font"),NameObject("/Subtype"):NameObject("/Type1"),NameObject("/BaseFont"):NameObject("/Helvetica")})
    page[NameObject("/Resources")]=DictionaryObject({NameObject("/Font"):DictionaryObject({NameObject("/F1"):writer._add_object(font)})})
    escaped=[str(l).replace("\\","\\\\").replace("(","\\(").replace(")","\\)") for l in lines]
    stream=DecodedStreamObject()
    stream.set_data(("BT /F1 12 Tf 45 790 Td 18 TL "+" ".join(f"({l}) Tj T*" for l in escaped)+" ET").encode("ascii"))
    page[NameObject("/Contents")]=writer._add_object(stream)
    with open(path,"wb") as out:
        writer.write(out)

def generate_demo(directory):
    root=Path(directory)
    root.mkdir(parents=True,exist_ok=True)
    rows=json.loads((Path(__file__).resolve().parents[1]/"data/claims.json").read_text(encoding="utf-8"))
    groups={}
    for row in rows:
        cid=row["claim_id"]
        common=["MEDIFLOW - SYNTHETIC / NO REAL HEALTH DATA",f"CLAIM_ID: {cid}"]+[f"{k.upper()}: {row[k]}" for k in ["member_id","policy_id","service_date"] if row.get(k)]
        groups[cid]=[]
        for doc in row["document_types"]:
            lines=common+[f"DOCUMENT_TYPE: {doc}"]
            if doc=="invoice":
                lines += [f"INVOICE_ID: {row['invoice_id']}",f"PROVIDER_ID: {row['provider_id']}"]
                lines += [f"ITEM: {i['code']}|{i['quantity']}|{i['amount_millimes']}" for i in row["invoice_items"]]
            else:
                lines += [f"MEDICATION: {c}" for c in row["prescription_codes"]]
            path=root/f"{cid}-{doc}.pdf"
            make_pdf(path,lines)
            groups[cid].append(str(path))
    return groups

if __name__=="__main__":
    print(generate_demo("data/demo_pdfs"))
