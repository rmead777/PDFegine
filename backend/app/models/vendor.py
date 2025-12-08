"""Vendor model - canonical vendors per client."""
from typing import TYPE_CHECKING, List, Optional
import uuid
from sqlalchemy import String, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID, JSONB

from app.db.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.client import Client
    from app.models.vendor_alias import VendorAlias
    from app.models.merged_invoice import MergedInvoice


class Vendor(Base, UUIDMixin, TimestampMixin):
    """Canonical vendor per client."""

    __tablename__ = "vendors"

    client_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("clients.id", ondelete="CASCADE"),
        nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(255), nullable=False)
    quickbooks_vendor_ref_json: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    default_account_ref_json: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    # Relationships
    client: Mapped["Client"] = relationship("Client", back_populates="vendors")
    aliases: Mapped[List["VendorAlias"]] = relationship(
        "VendorAlias",
        back_populates="vendor",
        cascade="all, delete-orphan"
    )
    invoices: Mapped[List["MergedInvoice"]] = relationship(
        "MergedInvoice",
        back_populates="vendor"
    )

    def __repr__(self) -> str:
        return f"<Vendor(id={self.id}, name={self.name})>"


def normalize_vendor_name(name: str) -> str:
    """Normalize vendor name for matching."""
    import re
    normalized = name.upper().strip()
    normalized = re.sub(r'[^\w\s]', '', normalized)
    normalized = re.sub(r'\s+', ' ', normalized)
    return normalized
