"""Pydantic schemas for Invoice data structures."""
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class VendorData(BaseModel):
    """Vendor information extracted from invoice."""
    name: Optional[str] = None
    address: Optional[str] = None
    tax_id: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None


class InvoiceData(BaseModel):
    """Invoice header information."""
    number: Optional[str] = None
    issue_date: Optional[str] = Field(None, description="ISO format YYYY-MM-DD")
    due_date: Optional[str] = Field(None, description="ISO format YYYY-MM-DD")
    currency: Optional[str] = Field(default="USD")
    po_number: Optional[str] = None
    payment_terms: Optional[str] = None
    subtotal: Optional[float] = None
    tax: Optional[float] = None
    shipping: Optional[float] = None
    total: Optional[float] = None


class LineItem(BaseModel):
    """Invoice line item."""
    description: str
    quantity: Optional[float] = None
    unit_price: Optional[float] = None
    line_total: Optional[float] = None
    sku: Optional[str] = None
    uom: Optional[str] = None


class InvoiceMeta(BaseModel):
    """Invoice metadata."""
    page_count: int
    source_filename: str


class CanonicalInvoice(BaseModel):
    """Canonical invoice structure for extraction output."""
    vendor: VendorData
    invoice: InvoiceData
    lines: List[LineItem]
    meta: InvoiceMeta


class FieldRationale(BaseModel):
    """Rationale for a single extracted field."""
    page: int
    snippet: str
    explanation: str


class LineItemRationale(BaseModel):
    """Rationale for a line item."""
    index: int
    page: int
    snippet: str
    explanation: str


class ExtractionRationale(BaseModel):
    """Full rationale for extraction."""
    fields: Dict[str, FieldRationale]
    line_items: List[LineItemRationale]


class ExtractionPayload(BaseModel):
    """Full extraction response from a model."""
    data: CanonicalInvoice
    rationale: ExtractionRationale


class ReviewUpdateRequest(BaseModel):
    """Request to update review status."""
    approved: bool
    canonical_json: Optional[Dict[str, Any]] = None
    vendor_id: Optional[str] = None


class InvoiceFieldUpdate(BaseModel):
    """Request to update a specific invoice field."""
    field_path: str
    value: Any
