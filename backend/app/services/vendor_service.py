"""Vendor Service - manages vendor matching and resolution."""
from typing import Optional, List, Tuple
from uuid import UUID
from difflib import SequenceMatcher

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models import Vendor, VendorAlias, normalize_vendor_name
from app.schemas import VendorResponse, VendorMatchResponse


class VendorService:
    """Service for vendor matching and management."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def match_vendor(
        self,
        vendor_name: str,
        client_id: UUID
    ) -> VendorMatchResponse:
        """
        Match a vendor name to existing vendors.

        Uses exact match on aliases first, then fuzzy matching.
        """
        normalized_name = normalize_vendor_name(vendor_name)

        exact_match = await self._exact_match(normalized_name, client_id)
        if exact_match:
            return VendorMatchResponse(
                matched=True,
                vendor=exact_match,
                confidence=1.0,
                suggestions=[]
            )

        suggestions = await self._fuzzy_match(normalized_name, client_id)

        if suggestions and suggestions[0][1] >= 0.9:
            return VendorMatchResponse(
                matched=True,
                vendor=suggestions[0][0],
                confidence=suggestions[0][1],
                suggestions=[s[0] for s in suggestions[1:5]]
            )

        return VendorMatchResponse(
            matched=False,
            vendor=None,
            confidence=0.0,
            suggestions=[s[0] for s in suggestions[:5]]
        )

    async def _exact_match(
        self,
        normalized_name: str,
        client_id: UUID
    ) -> Optional[VendorResponse]:
        """Find exact match on vendor name or alias."""
        result = await self.db.execute(
            select(Vendor)
            .options(selectinload(Vendor.aliases))
            .where(Vendor.client_id == client_id)
            .where(Vendor.normalized_name == normalized_name)
        )
        vendor = result.scalar_one_or_none()
        if vendor:
            return VendorResponse.model_validate(vendor)

        result = await self.db.execute(
            select(VendorAlias)
            .options(selectinload(VendorAlias.vendor).selectinload(Vendor.aliases))
            .join(Vendor)
            .where(Vendor.client_id == client_id)
            .where(VendorAlias.normalized_alias_name == normalized_name)
        )
        alias = result.scalar_one_or_none()
        if alias:
            return VendorResponse.model_validate(alias.vendor)

        return None

    async def _fuzzy_match(
        self,
        normalized_name: str,
        client_id: UUID
    ) -> List[Tuple[VendorResponse, float]]:
        """Find vendors with similar names using fuzzy matching."""
        result = await self.db.execute(
            select(Vendor)
            .options(selectinload(Vendor.aliases))
            .where(Vendor.client_id == client_id)
        )
        vendors = result.scalars().all()

        matches = []
        for vendor in vendors:
            score = SequenceMatcher(
                None,
                normalized_name,
                vendor.normalized_name
            ).ratio()

            for alias in vendor.aliases:
                alias_score = SequenceMatcher(
                    None,
                    normalized_name,
                    alias.normalized_alias_name
                ).ratio()
                score = max(score, alias_score)

            if score > 0.5:
                matches.append((VendorResponse.model_validate(vendor), score))

        matches.sort(key=lambda x: x[1], reverse=True)
        return matches

    async def resolve_vendor_for_invoice(
        self,
        merged_invoice_id: UUID,
        vendor_name: str,
        client_id: UUID
    ) -> Optional[UUID]:
        """
        Resolve vendor for an invoice.

        Returns vendor_id if matched with high confidence, None otherwise.
        """
        match_result = await self.match_vendor(vendor_name, client_id)

        if match_result.matched and match_result.confidence >= 0.9:
            return match_result.vendor.id

        return None

    async def create_vendor_from_invoice(
        self,
        vendor_name: str,
        client_id: UUID,
        vendor_data: Optional[dict] = None
    ) -> Vendor:
        """Create a new vendor from invoice data."""
        vendor = Vendor(
            client_id=client_id,
            name=vendor_name,
            normalized_name=normalize_vendor_name(vendor_name)
        )
        self.db.add(vendor)
        await self.db.flush()

        alias = VendorAlias(
            vendor_id=vendor.id,
            alias_name=vendor_name,
            normalized_alias_name=normalize_vendor_name(vendor_name)
        )
        self.db.add(alias)
        await self.db.flush()
        await self.db.refresh(vendor)

        return vendor
