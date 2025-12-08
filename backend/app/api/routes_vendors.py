"""API routes for Vendor management."""
import math
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.api.deps import get_db
from app.models import Vendor, VendorAlias, normalize_vendor_name
from app.schemas import (
    VendorCreate,
    VendorUpdate,
    VendorResponse,
    VendorListResponse,
    VendorAliasCreate,
    VendorAliasResponse,
    VendorMatchRequest,
    VendorMatchResponse,
)

router = APIRouter(prefix="/vendors", tags=["vendors"])


@router.post("/", response_model=VendorResponse, status_code=status.HTTP_201_CREATED)
async def create_vendor(
    vendor_data: VendorCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new vendor."""
    vendor = Vendor(
        client_id=vendor_data.client_id,
        name=vendor_data.name,
        normalized_name=normalize_vendor_name(vendor_data.name),
        quickbooks_vendor_ref_json=vendor_data.quickbooks_vendor_ref_json,
        default_account_ref_json=vendor_data.default_account_ref_json,
    )
    db.add(vendor)
    await db.flush()

    if vendor_data.aliases:
        for alias_name in vendor_data.aliases:
            alias = VendorAlias(
                vendor_id=vendor.id,
                alias_name=alias_name,
                normalized_alias_name=normalize_vendor_name(alias_name)
            )
            db.add(alias)

    await db.refresh(vendor)

    result = await db.execute(
        select(Vendor)
        .options(selectinload(Vendor.aliases))
        .where(Vendor.id == vendor.id)
    )
    return result.scalar_one()


@router.get("/", response_model=VendorListResponse)
async def list_vendors(
    client_id: Optional[UUID] = None,
    search: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
    db: AsyncSession = Depends(get_db)
):
    """List vendors with pagination and search."""
    query = select(Vendor).options(selectinload(Vendor.aliases))

    if client_id:
        query = query.where(Vendor.client_id == client_id)
    if search:
        normalized_search = normalize_vendor_name(search)
        query = query.where(
            Vendor.normalized_name.ilike(f"%{normalized_search}%")
        )

    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    query = query.order_by(Vendor.name)
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    vendors = result.scalars().all()

    return VendorListResponse(
        items=vendors,
        total=total,
        page=page,
        page_size=page_size,
        pages=math.ceil(total / page_size) if total > 0 else 1
    )


@router.get("/{vendor_id}", response_model=VendorResponse)
async def get_vendor(
    vendor_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get a vendor by ID."""
    result = await db.execute(
        select(Vendor)
        .options(selectinload(Vendor.aliases))
        .where(Vendor.id == vendor_id)
    )
    vendor = result.scalar_one_or_none()
    if not vendor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Vendor {vendor_id} not found"
        )
    return vendor


@router.put("/{vendor_id}", response_model=VendorResponse)
async def update_vendor(
    vendor_id: UUID,
    vendor_data: VendorUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update a vendor."""
    result = await db.execute(
        select(Vendor)
        .options(selectinload(Vendor.aliases))
        .where(Vendor.id == vendor_id)
    )
    vendor = result.scalar_one_or_none()
    if not vendor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Vendor {vendor_id} not found"
        )

    update_data = vendor_data.model_dump(exclude_unset=True)
    if "name" in update_data:
        update_data["normalized_name"] = normalize_vendor_name(update_data["name"])

    for field, value in update_data.items():
        setattr(vendor, field, value)

    await db.flush()
    await db.refresh(vendor)
    return vendor


@router.delete("/{vendor_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_vendor(
    vendor_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Delete a vendor."""
    result = await db.execute(
        select(Vendor).where(Vendor.id == vendor_id)
    )
    vendor = result.scalar_one_or_none()
    if not vendor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Vendor {vendor_id} not found"
        )
    await db.delete(vendor)
    await db.flush()


@router.post("/{vendor_id}/aliases", response_model=VendorAliasResponse, status_code=status.HTTP_201_CREATED)
async def add_vendor_alias(
    vendor_id: UUID,
    alias_data: VendorAliasCreate,
    db: AsyncSession = Depends(get_db)
):
    """Add an alias to a vendor."""
    result = await db.execute(
        select(Vendor).where(Vendor.id == vendor_id)
    )
    vendor = result.scalar_one_or_none()
    if not vendor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Vendor {vendor_id} not found"
        )

    alias = VendorAlias(
        vendor_id=vendor_id,
        alias_name=alias_data.alias_name,
        normalized_alias_name=normalize_vendor_name(alias_data.alias_name)
    )
    db.add(alias)
    await db.flush()
    await db.refresh(alias)
    return alias


@router.delete("/{vendor_id}/aliases/{alias_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_vendor_alias(
    vendor_id: UUID,
    alias_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Delete a vendor alias."""
    result = await db.execute(
        select(VendorAlias)
        .where(VendorAlias.id == alias_id)
        .where(VendorAlias.vendor_id == vendor_id)
    )
    alias = result.scalar_one_or_none()
    if not alias:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alias {alias_id} not found"
        )
    await db.delete(alias)
    await db.flush()


@router.post("/match", response_model=VendorMatchResponse)
async def match_vendor(
    match_data: VendorMatchRequest,
    db: AsyncSession = Depends(get_db)
):
    """Match a vendor name to existing vendors."""
    from app.services.vendor_service import VendorService

    vendor_service = VendorService(db)
    result = await vendor_service.match_vendor(
        match_data.vendor_name,
        match_data.client_id
    )
    return result
