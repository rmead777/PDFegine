"""Pydantic schemas for Extraction service operations."""
from typing import Optional, List
from uuid import UUID
from pydantic import BaseModel, Field


class ExtractionRequest(BaseModel):
    """Request to run dual model extraction."""
    job_id: UUID
    models: List[str] = Field(default_factory=list)
    force: bool = False


class ExtractionResultItem(BaseModel):
    """Single extraction result."""
    model_name: str
    extraction_result_id: UUID


class ExtractionSuccessResponse(BaseModel):
    """Successful extraction response."""
    job_id: UUID
    status: str = "ok"
    results: List[ExtractionResultItem]


class ExtractionErrorResponse(BaseModel):
    """Failed extraction response."""
    job_id: UUID
    status: str = "error"
    error_code: str
    error_message: str


class TokenBox(BaseModel):
    """Token with bounding box coordinates."""
    text: str
    x: float
    y: float
    width: float
    height: float


class PageSummary(BaseModel):
    """Summary of a single page for extraction."""
    page_number: int
    image_url: str
    text_raw: Optional[str] = None
    tokens: Optional[List[TokenBox]] = None


class DocumentSummary(BaseModel):
    """Full document summary for extraction."""
    job_id: str
    client_id: str
    pages: List[PageSummary]
    source_filename: str
