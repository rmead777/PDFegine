"""SyncRecord model - track pushes into QuickBooks."""
from typing import TYPE_CHECKING, Optional
import uuid
from sqlalchemy import String, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID, JSONB, ENUM

from app.db.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.merged_invoice import MergedInvoice
    from app.models.client import Client


class SyncRecord(Base, UUIDMixin, TimestampMixin):
    """Record of sync to QuickBooks or similar system."""

    __tablename__ = "sync_records"

    merged_invoice_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("merged_invoices.id", ondelete="CASCADE"),
        unique=True,
        nullable=False
    )
    client_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("clients.id", ondelete="CASCADE"),
        nullable=False
    )
    target_system: Mapped[str] = mapped_column(
        ENUM('quickbooks_online', 'quickbooks_desktop', name='target_system_enum', create_type=False),
        nullable=False
    )
    status: Mapped[str] = mapped_column(
        ENUM('pending', 'success', 'failed', name='sync_status_enum', create_type=False),
        default='pending',
        nullable=False
    )
    request_payload_json: Mapped[dict] = mapped_column(JSONB, nullable=False)
    response_payload_json: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    target_txn_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    merged_invoice: Mapped["MergedInvoice"] = relationship(
        "MergedInvoice",
        back_populates="sync_record"
    )
    client: Mapped["Client"] = relationship("Client", back_populates="sync_records")

    def __repr__(self) -> str:
        return f"<SyncRecord(id={self.id}, status={self.status}, target={self.target_system})>"
