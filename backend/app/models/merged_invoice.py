"""MergedInvoice model - canonical merged invoice for a job."""
from datetime import datetime
from typing import TYPE_CHECKING, List, Optional
import uuid
from sqlalchemy import String, Boolean, ForeignKey, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID, JSONB, ENUM

from app.db.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.job import Job
    from app.models.client import Client
    from app.models.vendor import Vendor
    from app.models.user import User
    from app.models.validation_issue import ValidationIssue
    from app.models.sync_record import SyncRecord


class MergedInvoice(Base, UUIDMixin, TimestampMixin):
    """Canonical merged invoice record after reconciliation."""

    __tablename__ = "merged_invoices"

    job_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("jobs.id", ondelete="CASCADE"),
        unique=True,
        nullable=False
    )
    client_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("clients.id", ondelete="CASCADE"),
        nullable=False
    )
    vendor_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("vendors.id", ondelete="SET NULL"),
        nullable=True
    )
    canonical_json: Mapped[dict] = mapped_column(JSONB, nullable=False)
    field_confidence_json: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    has_conflicts: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    requires_review: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    review_status: Mapped[str] = mapped_column(
        ENUM('not_required', 'pending', 'approved', 'rejected', name='review_status_enum', create_type=False),
        default='not_required',
        nullable=False
    )
    reviewed_by_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True
    )
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    job: Mapped["Job"] = relationship("Job", back_populates="merged_invoice")
    client: Mapped["Client"] = relationship("Client", back_populates="merged_invoices")
    vendor: Mapped[Optional["Vendor"]] = relationship("Vendor", back_populates="invoices")
    reviewed_by_user: Mapped[Optional["User"]] = relationship(
        "User",
        back_populates="reviewed_invoices",
        foreign_keys=[reviewed_by_user_id]
    )
    validation_issues: Mapped[List["ValidationIssue"]] = relationship(
        "ValidationIssue",
        back_populates="merged_invoice",
        cascade="all, delete-orphan"
    )
    sync_record: Mapped[Optional["SyncRecord"]] = relationship(
        "SyncRecord",
        back_populates="merged_invoice",
        uselist=False,
        cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<MergedInvoice(id={self.id}, job_id={self.job_id}, review_status={self.review_status})>"
