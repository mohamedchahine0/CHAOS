"""Classify and cross-check one multipage fictional dossier. Uploaded policy is not authoritative."""
import re
from datetime import date
from decimal import Decimal
from time import perf_counter
from documents.ocr import recognize,suggestions,document_hints

REQUIRED={"claim","invoice","prescription"}

def kind_of(text):
    markers={x.lower() for x in re.findall(r"(?mi)^[ \t]*DOCUMENT_TYPE[ \t]*:[ \t]*(claim|invoice|prescription|policy)\b",text)}
    return next(iter(markers)) if len(markers)==1 else "unknown"

def field(text,label,pattern):
    values=set(re.findall(r"(?mi)^[ \t]*"+re.escape(label)+r"[ \t]*:[ \t]*("+pattern+r")\b",text))
    return next(iter(values)) if len(values)==1 else None

def amount(text,label):
    v=field(text,label,r"\d+[.,]\d{3}")
    return int(Decimal(v.replace(",","."))*1000) if v is not None else None

def inspect_pages(pages,filename):
    issues=[];sections={};fields={};conflicts=set();evidence=[]
    for page in pages:
        text=page["text"];kind=kind_of(text);page["kind"]=kind
        evidence.append(dict(source=filename,page=page["page"],quote=text,evidence_id="PDF-"+str(page["page"])))
        if kind=="unknown": issues.append("PAGE_NON_IDENTIFIEE");continue
        if kind in sections: issues.append("PIECE_REPETEE_"+kind.upper());continue
        sections[kind]=text
        if kind!="policy":
            hints=suggestions(text)
            if any(not hints.get(k) for k in ("claim_id","member_id","policy_id","service_date")):
                issues.append("IDENTITE_INCOMPLETE_"+kind.upper())
            for k,v in hints.items():
                if k in fields and fields[k]!=v: conflicts.add(k)
                else: fields[k]=v
    for k in conflicts:
        fields.pop(k,None);issues.append("CONTRADICTION_"+k.upper())
    inv=sections.get("invoice","");rx=sections.get("prescription","");req=sections.get("claim","")
    hints=document_hints(inv);pres=document_hints(rx)
    items=[dict(code=x["code"],quantity=x["quantity"],amount_millimes=int(Decimal(x["total_tnd"])*1000)) for x in hints["invoice_items"]]
    subtotal=sum(x["amount_millimes"] for x in items)
    stated=amount(inv,"TOTAL_FACTURE");requested=amount(req,"MONTANT_RECLAME")
    rx_ref=field(rx,"REFERENCE_ORDONNANCE",r"RX-[A-Z0-9-]+")
    inv_ref=field(inv,"ORDONNANCE_ASSOCIEE",r"RX-[A-Z0-9-]+")
    rx_date=field(rx,"DATE_PRESCRIPTION",r"\d{4}-\d{2}-\d{2}")
    claim_date=field(req,"DATE_RECLAMATION",r"\d{4}-\d{2}-\d{2}")
    if inv and (not items or stated is None or stated!=subtotal): issues.append("TOTAL_FACTURE_A_VERIFIER")
    if req and (requested is None or stated is not None and requested!=stated): issues.append("MONTANT_RECLAME_A_VERIFIER")
    if rx and not pres["prescription_codes"]: issues.append("MEDICAMENTS_ORDONNANCE_NON_LUS")
    if inv and rx and (not rx_ref or rx_ref!=inv_ref): issues.append("REFERENCE_ORDONNANCE_A_VERIFIER")
    if REQUIRED.issubset(sections):
        try:
            if not date.fromisoformat(rx_date)<=date.fromisoformat(fields.get("service_date"))<=date.fromisoformat(claim_date): issues.append("CHRONOLOGIE_INCOHERENTE")
        except (ValueError,TypeError): issues.append("DATES_A_VERIFIER")
    for k in ("claim_id","member_id","policy_id","service_date","invoice_id","provider_id"):
        if not fields.get(k): issues.append("CHAMP_A_VERIFIER_"+k.upper())
    if "policy" in sections and suggestions(sections["policy"]).get("policy_id")!=fields.get("policy_id"):
        issues.append("CONTRAT_DEPOSE_INCOHERENT")
    claim={**{k:fields.get(k) for k in ("claim_id","member_id","policy_id","service_date","invoice_id","provider_id")},"document_types":[k for k in ("invoice","prescription") if k in sections],"invoice_items":items,"prescription_codes":pres["prescription_codes"],"evidence":evidence}
    return dict(filename=filename,pages=pages,present=sorted(sections),missing=sorted(REQUIRED-set(sections)),issues=sorted(set(issues)),claim=claim,summary=dict(invoice_total_millimes=stated,computed_total_millimes=subtotal,requested_millimes=requested,declared_history_millimes=amount(req,"HISTORIQUE_DECLARE"),prescription_ref=rx_ref,prescription_date=rx_date,claim_date=claim_date,durations=pres["duration_hints"]))

def analyze(data,filename,language="eng"):
    import pymupdf
    if not data.startswith(b"%PDF-"): raise ValueError("PDF uniquement")
    start=perf_counter();pages=[]
    with pymupdf.open(stream=data,filetype="pdf") as doc:
        if doc.needs_pass or not 1<=len(doc)<=8: raise ValueError("PDF non chiffré de 1 à 8 pages")
        for i,p in enumerate(doc):
            text=p.get_text().strip()
            if len(text)>=30:
                pages.append(dict(page=i+1,text=text,method="text"))
            else:
                with pymupdf.open() as single:
                    single.insert_pdf(doc,from_page=i,to_page=i)
                    out=recognize(single.tobytes(),filename,language)
                    pages.append({**out["pages"][0],"page":i+1})
    result=inspect_pages(pages,filename)
    result["latency_ms"]=round((perf_counter()-start)*1000,2)
    return result

def sample_pdf(scanned=False):
    import pymupdf
    common=["Dossier: CLM-004","Assure: SYN-04","Contrat: POL-DEMO-01","Date: 2026-11-25"]
    pages=[
      ("01 / DEMANDE DE REMBOURSEMENT","claim",common+["Client: Patient Demo 04 - identite fictive","DATE_RECLAMATION: 2026-11-27","MONTANT_RECLAME: 150.000 TND","HISTORIQUE_DECLARE: 0.000 TND","Pieces: facture, ordonnance, contrat","Historique declare, a verifier par le gestionnaire."]),
      ("02 / FACTURE PHARMACIE","invoice",common+["Facture: INV-004","Pharmacie: PH-DEMO-01","ORDONNANCE_ASSOCIEE: RX-DEMO-004","Devise: TND | Paiement fictif","Code | Quantite | Total ligne","MED-A | 1 | 120.000 TND","MED-X | 1 | 30.000 TND","TOTAL_FACTURE: 150.000 TND"]),
      ("03 / ORDONNANCE","prescription",common+["REFERENCE_ORDONNANCE: RX-DEMO-004","DATE_PRESCRIPTION: 2026-11-24","Prescripteur: DEMO-MED-01 (fictif)","MED-A 7 jours","MED-X 5 jours","MEDICATION: MED-A","MEDICATION: MED-X","Durees simulees, aucune posologie clinique."]),
      ("04 / CONTRAT ASSURANCE","policy",["Contrat: POL-DEMO-01","Validite: 2026-01-01 au 2026-12-31","C01 - Validite annuelle","C02 - Facture et ordonnance obligatoires","C03 - MED-A et MED-B couverts a 80 %","MED-X exclu","C04 - Plafond annuel 500.000 TND","Copie informative - referentiel interne prioritaire."])
    ]
    with pymupdf.open() as doc:
        for title,kind,lines in pages:
            p=doc.new_page(width=595,height=842)
            p.draw_rect(pymupdf.Rect(0,0,595,145),color=None,fill=(.05,.13,.23))
            p.insert_text((40,43),"MEDIFLOW / HORIZON DEMO",fontsize=13,color=(.35,.9,.85))
            p.insert_text((40,91),title,fontsize=22,color=(1,1,1))
            p.insert_text((40,123),"SPECIMEN FICTIF - NON VALABLE",fontsize=12,color=(1,.75,.65))
            p.insert_text((40,179),"DOCUMENT_TYPE: "+kind,fontsize=11,color=(.15,.25,.32))
            for i,line in enumerate(lines):
                y=225+i*33
                if i%2==0: p.draw_rect(pymupdf.Rect(36,y-17,559,y+9),color=None,fill=(.93,.96,.97))
                p.insert_text((47,y),line,fontsize=12,color=(.09,.17,.25))
            p.draw_line((40,755),(555,755),color=(.2,.65,.62))
            p.insert_text((40,778),"AUCUN USAGE MEDICAL OU FINANCIER | DONNEES FICTIVES",fontsize=10,color=(.55,.2,.2))
            p.insert_text((520,805),str(len(doc))+"/4",fontsize=10)
        if not scanned: return doc.tobytes(garbage=4,deflate=True)
        with pymupdf.open() as raster:
            for p in doc:
                pix=p.get_pixmap(dpi=180,alpha=False)
                dst=raster.new_page(width=p.rect.width,height=p.rect.height)
                dst.insert_image(dst.rect,stream=pix.tobytes("png"))
            return raster.tobytes(garbage=4,deflate=True)
