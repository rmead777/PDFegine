"""Pydantic schemas for Vendor operations."""
from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import UUID
from pydantic import BaseModel, Field


class VendorAliasBase(BaseModel):
    """Base schema for VendorAlias."""
    alias_name: str = Field(..., min_length=1, max_length=255)


class VendorAliasCreate(VendorAliasBase):
    """Schema for creating a VendorAlias."""
    pass


class VendorAliasResponse(VendorAliasBase):
    """Schema for VendorAlias response."""
    id: UUID
    vendor_id: UUID
    normalized_alias_name: str
    created_at: datetime

    model_config = {"from_attributes": True}


class VendorBase(BaseModel):
    """Base schema for Vendor."""
    name: str = Field(..., min_length=1, max_length=255)
    quickbooks_vendor_ref_json: Optional[Dict[str, Any]] = None
    default_account_ref_json: Optional[Dict[str, Any]] = None


class VendorCreate(VendorBase):
    """Schema for creating a Vendor."""
    client_id: UUID
    aliases: Optional[List[str]] = None


class VendorUpdate(BaseModel):
    """Schema for updating a Vendor."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    quickbooks_vendor_ref_json: Optional[Dict[str, Any]] = None
    default_account_ref_json: Optional[Dict[str, Any]] = None


class VendorResponse(VendorBase):
    """Schema for Vendor response."""
    id: UUID
    client_id: UUID
    normalized_name: str
    aliases: List[VendorAliasResponse] = []
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class VendorListResponse(BaseModel):
    """Schema for paginated vendor list."""
    items: List[VendorResponse]
    total: int
    page: int
    page_size: int
    pages: int


class VendorMatchRequest(BaseModel):
    """Schema for vendor matching request."""
    vendor_name: str
    client_id: UUID


class VendorMatchResponse(BaseModel):
    """Schema for vendor matching response."""
    matched: bool
    vendor: Optional[VendorResponse] = None
    confidence: float = 0.0
    suggestions: List[VendorResponse] = []
