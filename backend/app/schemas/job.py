"""Pydantic schemas for Job operations."""
from datetime import datetime
from typing import Optional, List
from uuid import UUID
from pydantic import BaseModel, Field

from app.models.enums import JobStatus, ReviewStatus


class JobBase(BaseModel):
    """Base schema for Job."""
    source_filename: str = Field(..., min_length=1, max_length=512)


class JobCreate(JobBase):
    """Schema for creating a Job."""
    client_id: UUID


class JobUpdate(BaseModel):
    """Schema for updating a Job."""
    status: Optional[JobStatus] = None
    error_code: Optional[str] = None
    error_details: Optional[str] = None


class DocumentResponse(BaseModel):
    """Schema for Document response."""
    id: UUID
    job_id: UUID
    storage_path: str
    mime_type: str
    is_primary: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class PageResponse(BaseModel):
    """Schema for Page response."""
    id: UUID
    document_id: UUID
    page_number: int
    image_path: str
    text_raw: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ExtractionResultResponse(BaseModel):
    """Schema for ExtractionResult response."""
    id: UUID
    job_id: UUID
    model_name: str
    version: str
    payload_json: dict
    tokens_used_prompt: Optional[int] = None
    tokens_used_completion: Optional[int] = None
    api_latency_ms: Optional[int] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ValidationIssueResponse(BaseModel):
    """Schema for ValidationIssue response."""
    id: UUID
    merged_invoice_id: UUID
    issue_code: str
    field_path: Optional[str] = None
    details: str
    created_at: datetime

    model_config = {"from_attributes": True}


class MergedInvoiceResponse(BaseModel):
    """Schema for MergedInvoice response."""
    id: UUID
    job_id: UUID
    client_id: UUID
    vendor_id: Optional[UUID] = None
    canonical_json: dict
    field_confidence_json: dict
    has_conflicts: bool
    requires_review: bool
    review_status: ReviewStatus
    reviewed_by_user_id: Optional[UUID] = None
    reviewed_at: Optional[datetime] = None
    validation_issues: List[ValidationIssueResponse] = []
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class JobResponse(JobBase):
    """Schema for Job response."""
    id: UUID
    client_id: UUID
    status: JobStatus
    page_count: Optional[int] = None
    error_code: Optional[str] = None
    error_details: Optional[str] = None
    created_by_user_id: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class JobDetailResponse(JobResponse):
    """Schema for detailed Job response with related data."""
    documents: List[DocumentResponse] = []
    extraction_results: List[ExtractionResultResponse] = []
    merged_invoice: Optional[MergedInvoiceResponse] = None


class JobListResponse(BaseModel):
    """Schema for paginated job list."""
    items: List[JobResponse]
    total: int
    page: int
    page_size: int
    pages: int
