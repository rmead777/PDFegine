"""Pydantic schemas for Client operations."""
from datetime import datetime
from typing import Optional, Dict, Any
from uuid import UUID
from pydantic import BaseModel, Field

from app.models.enums import QuickBooksType


class ClientBase(BaseModel):
    """Base schema for Client."""
    name: str = Field(..., min_length=1, max_length=255)
    quickbooks_type: QuickBooksType = QuickBooksType.NONE
    quickbooks_company_id: Optional[str] = None
    config_json: Optional[Dict[str, Any]] = None


class ClientCreate(ClientBase):
    """Schema for creating a Client."""
    pass


class ClientUpdate(BaseModel):
    """Schema for updating a Client."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    quickbooks_type: Optional[QuickBooksType] = None
    quickbooks_company_id: Optional[str] = None
    config_json: Optional[Dict[str, Any]] = None


class ClientResponse(ClientBase):
    """Schema for Client response."""
    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ClientSettingsResponse(BaseModel):
    """Schema for Client settings response."""
    id: UUID
    client_id: UUID
    settings_json: Dict[str, Any]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ClientSettingsUpdate(BaseModel):
    """Schema for updating Client settings."""
    settings_json: Dict[str, Any]
