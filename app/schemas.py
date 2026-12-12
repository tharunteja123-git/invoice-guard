from typing import List, Optional
from pydantic import BaseModel, Field


class LineItem(BaseModel):
    description: Optional[str] = Field(default=None)
    quantity: Optional[float] = Field(default=None)
    unit_price: Optional[float] = Field(default=None)
    line_total: Optional[float] = Field(default=None)


class ExtractedInvoice(BaseModel):
    vendor: Optional[str] = Field(default=None)
    invoice_number: Optional[str] = Field(default=None)
    invoice_date: Optional[str] = Field(default=None, description="YYYY-MM-DD when possible")
    due_date: Optional[str] = Field(default=None, description="YYYY-MM-DD when possible")
    po_number: Optional[str] = Field(default=None)
    currency: Optional[str] = Field(default=None)
    line_items: Optional[List[LineItem]] = Field(default=None)
    subtotal: Optional[float] = Field(default=None)
    tax: Optional[float] = Field(default=None)
    total: Optional[float] = Field(default=None)
    extraction_method: Optional[str] = Field(default=None)
    low_confidence_fields: Optional[List[str]] = Field(default=None)
    raw_notes: Optional[str] = Field(default=None)


class VerificationIssue(BaseModel):
    code: str
    severity: str  # "BLOCK", "REVIEW", or "INFO"
    message: str


class VerificationResult(BaseModel):
    status: str  # "SAFE_TO_APPROVE", "NEEDS_HUMAN_REVIEW", or "BLOCKED_DUPLICATE"
    issues: List[VerificationIssue] = Field(default_factory=list)
    calculated_subtotal: float = 0.0
    calculated_total_with_tax: float = 0.0
