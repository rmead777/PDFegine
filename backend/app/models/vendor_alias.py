"""VendorAlias model - map invoice vendor names to canonical vendors."""
from typing import TYPE_CHECKING
import uuid
from sqlalchemy import String, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

from app.db.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.vendor import Vendor


class VendorAlias(Base, UUIDMixin, TimestampMixin):
    """Alias mapping for vendor name variations."""

    __tablename__ = "vendor_aliases"

    vendor_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("vendors.id", ondelete="CASCADE"),
        nullable=False
    )
    alias_name: Mapped[str] = mapped_column(String(255), nullable=False)
    normalized_alias_name: Mapped[str] = mapped_column(String(255), nullable=False)

    # Relationships
    vendor: Mapped["Vendor"] = relationship("Vendor", back_populates="aliases")

    def __repr__(self) -> str:
        return f"<VendorAlias(id={self.id}, alias={self.alias_name})>"
