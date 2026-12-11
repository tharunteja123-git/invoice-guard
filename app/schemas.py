from typing import List, Optional
from pydantic import BaseModel, Field


class LineItem(BaseModel):
    description: str = Field(default="")
    quantity: float = Field(default=0.0)
    unit_price: float = Field(default=0.0)
    line_total: float = Field(default=0.0)


class ExtractedInvoice(BaseModel):
    vendor: Optional[str] = Field(default=None)
    invoice_number: Optional[str] = Field(default=None)
    invoice_date: Optional[str] = Field(default=None, description="YYYY-MM-DD when possible")
    due_date: Optional[str] = Field(default=None, description="YYYY-MM-DD when possible")
    po_number: Optional[str] = Field(default=None)
    currency: str = Field(default="GBP")
    line_items: List[LineItem] = Field(default_factory=list)
    subtotal: Optional[float] = Field(default=None)
    tax: Optional[float] = Field(default=None)
    total: Optional[float] = Field(default=None)
    extraction_method: str = Field(default="pdfplumber")
    low_confidence_fields: List[str] = Field(default_factory=list)
    raw_notes: Optional[str] = Field(default=None)


class VerificationIssue(BaseModel):
    code: str
    severity: str  
    message: str


class VerificationResult(BaseModel):
    status: str  
    issues: List[VerificationIssue] = Field(default_factory=list)
    calculated_subtotal: float = 0.0
    calculated_total_with_tax: float = 0.0
