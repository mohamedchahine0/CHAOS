"""Local text extraction for printed images and PDFs; OCR is never a financial decision."""
import io
import os
import shutil
import re
from pathlib import Path
from time import perf_counter

def recognize(data, filename, language="eng"):
    import pymupdf
    import pytesseract
    from PIL import Image, ImageOps
    if language not in {"eng","fra","fra+eng","ara"}:
        raise ValueError("Unsupported language")
    start=perf_counter()
    pages=[]
    def read_image(img):
        exe=os.environ.get("MEDIFLOW_TESSERACT") or shutil.which("tesseract")
        if not exe:
            candidate=Path(os.environ.get("ProgramFiles",r"C:\Program Files"))/"Tesseract-OCR"/"tesseract.exe"
            if candidate.exists(): exe=str(candidate)
        if not exe:
            raise RuntimeError("Tesseract non installé")
        pytesseract.pytesseract.tesseract_cmd=exe
        img=ImageOps.exif_transpose(img).convert("L")
        if img.width*img.height>16000000: raise ValueError("Image too large")
        return pytesseract.image_to_string(img,lang=language,config="--psm 6",timeout=25).strip()
    if data.startswith(b"%PDF-"):
        with pymupdf.open(stream=data,filetype="pdf") as doc:
            if doc.needs_pass or not 1<=len(doc)<=3: raise ValueError("PDF: 1–3 pages non chiffrées")
            for i,page in enumerate(doc,1):
                text=page.get_text().strip()
                if len(text)>=30:
                    pages.append(dict(page=i,text=text,method="text"))
                else:
                    if page.rect.width*page.rect.height>1500000: raise ValueError("Page too large")
                    pix=page.get_pixmap(dpi=220,colorspace=pymupdf.csGRAY)
                    img=Image.frombytes("L",(pix.width,pix.height),pix.samples)
                    pages.append(dict(page=i,text=read_image(img),method="ocr"))
    else:
        with Image.open(io.BytesIO(data)) as img:
            if img.format not in {"PNG","JPEG"}: raise ValueError("PNG/JPEG only")
            pages.append(dict(page=1,text=read_image(img),method="ocr"))
    return dict(filename=filename,pages=pages,latency_ms=round((perf_counter()-start)*1000,2))

def suggestions(text):
    """Conservative hints only for labeled demo documents; never infer unknown drugs or money."""
    patterns={"claim_id":r"(?:Dossier|CLAIM_ID)\s*:\s*(CLM-[A-Z0-9-]+)",
              "member_id":r"(?:Assure|Assuré|MEMBER_ID)\s*:\s*(SYN-[A-Z0-9-]+)",
              "policy_id":r"(?:Contrat|POLICY_ID)\s*:\s*(POL-[A-Z0-9-]+)",
              "service_date":r"(?:Date|SERVICE_DATE)\s*:\s*(\d{4}-\d{2}-\d{2})",
              "invoice_id":r"(?:Facture|INVOICE_ID)\s*:\s*(INV-[A-Z0-9-]+)",
              "provider_id":r"(?:Pharmacie|PROVIDER_ID)\s*:\s*(PH-[A-Z0-9-]+)"}
    out={}
    for key,pattern in patterns.items():
        matches={m.upper() for m in re.findall(pattern,text,re.I)}
        if len(matches)==1: out[key]=matches.pop()
    return out

def sample(kind):
    """Real raster PNG, entirely fictional, printed-style document for live OCR."""
    from PIL import Image, ImageDraw, ImageFont
    if kind not in {"invoice","prescription"}: raise ValueError("Unknown sample")
    im=Image.new("RGB",(1200,800),"white");d=ImageDraw.Draw(im)
    def font(size):
        for name in ("arial.ttf","DejaVuSans.ttf"):
            try: return ImageFont.truetype(name,size)
            except OSError: pass
        return ImageFont.load_default(size=size)
    d.rectangle((0,0,1200,120),fill="#143c4c")
    d.text((55,28),"PHARMACIE DEMO" if kind=="invoice" else "CABINET MEDICAL DEMO",font=font(45),fill="white")
    d.text((55,145),"SPECIMEN FICTIF - NON VALABLE",font=font(29),fill="#a33b38")
    lines=["FACTURE" if kind=="invoice" else "ORDONNANCE","Assure: SYN-03","Contrat: POL-DEMO-01","Date: 2026-11-25"]
    lines+=["Facture: INV-003","Pharmacie: PH-DEMO-01","MED-A    1    120.000 TND","MED-X    1     30.000 TND","Total: 150.000 TND"] if kind=="invoice" else ["MED-A","MED-X","Prescription fictive pour demonstration"]
    for i,line in enumerate(lines): d.text((60,205+i*55),line,font=font(34),fill="#172b39")
    buf=io.BytesIO();im.save(buf,format="PNG");return buf.getvalue()

def document_hints(text):
    """Conservative suggestions from printed demo codes, never a clinical judgment."""
    rows=[]
    for code,qty,amount in re.findall(r"(?mi)^[ \t]*(MED-[A-Z0-9]+)[ \t]*[|][ \t]*(\d+)[ \t]*[|][ \t]*(\d+[.,]\d{3})[ \t]*TND\b",text):
        rows.append({"code":code.upper(),"quantity":int(qty),"total_tnd":amount.replace(",",".")})
    codes=sorted({c.upper() for c in re.findall(r"(?mi)^[ \t]*MEDICATION\s*:\s*(MED-[A-Z0-9]+)\b",text)})
    durations=[{"code":code.upper(),"days":int(days)} for code,days in re.findall(r"(?mi)^[ \t]*(MED-[A-Z0-9]+)\s+(\d+)\s+jours\b",text)]
    return {"invoice_items":rows,"prescription_codes":codes,"duration_hints":durations}
