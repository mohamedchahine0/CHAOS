from dataclasses import dataclass, field
from typing import Literal

@dataclass
class Evidence:
    source: str
    page: int | None
    quote: str
    evidence_id: str

@dataclass
class Item:
    code: str
    quantity: int
    amount_millimes: int  # total for this line, not unit price

@dataclass
class Claim:
    claim_id: str
    member_id: str | None
    policy_id: str | None
    service_date: str | None
    invoice_id: str | None
    provider_id: str | None
    document_types: list[str] = field(default_factory=list)
    invoice_items: list[Item] = field(default_factory=list)
    prescription_codes: list[str] = field(default_factory=list)
    evidence: list[Evidence] = field(default_factory=list)

@dataclass
class Result:
    claim_id: str
    status: Literal['READY_FOR_REVIEW', 'MISSING_DOCUMENTS', 'HUMAN_REVIEW']
    proposed_millimes: int | None = None
    exceptions: list[str] = field(default_factory=list)
    evidence: list[Evidence] = field(default_factory=list)
    explanation: str = ''
    latency_ms: float = 0.0

    engine: str = 'python'
    trace: list[str] = field(default_factory=list)
