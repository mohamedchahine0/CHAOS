from documents.ocr import suggestions,document_hints

def test_professional_fields():
    text="Dossier: CLM-003\nAssuré: SYN-03\nContrat: POL-DEMO-01\nDate: 2026-11-25\nFacture: INV-003\nPharmacie: PH-DEMO-01"
    assert suggestions(text)=={"claim_id":"CLM-003","member_id":"SYN-03","policy_id":"POL-DEMO-01","service_date":"2026-11-25","invoice_id":"INV-003","provider_id":"PH-DEMO-01"}

def test_prefill():
    hints=document_hints("MED-A | 1 | 120.000 TND\nMED-X | 1 | 30.000 TND\nMEDICATION: MED-A\nMEDICATION: MED-X\nMED-A\n7 jours")
    assert hints["invoice_items"]==[{"code":"MED-A","quantity":1,"total_tnd":"120.000"},{"code":"MED-X","quantity":1,"total_tnd":"30.000"}]
    assert hints["prescription_codes"]==["MED-A","MED-X"]
    assert hints["duration_hints"]==[{"code":"MED-A","days":7}]

def test_conflicting_identity_not_suggested():
    assert "member_id" not in suggestions("Assuré: SYN-03\nAssuré: SYN-04")

def test_no_guess():
    assert document_hints("unknown text")["invoice_items"]==[]
