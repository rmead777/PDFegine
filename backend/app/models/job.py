"""Job model - one ingestion run for an invoice document set."""
from typing import TYPE_CHECKING, List, Optional
import uuid
from sqlalchemy import String, Integer, ForeignKey, Index, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID, ENUM

from app.db.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.client import Client
    from app.models.user import User
    from app.models.document import Document
    from app.models.extraction_result import ExtractionResult
    from app.models.merged_invoice import MergedInvoice


class Job(Base, UUIDMixin, TimestampMixin):
    """Job model representing one invoice ingestion run."""

    __tablename__ = "jobs"
    __table_args__ = (
        Index("ix_jobs_client_status", "client_id", "status"),
    )

    client_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("clients.id", ondelete="CASCADE"),
        nullable=False
    )
    status: Mapped[str] = mapped_column(
        ENUM('uploaded', 'processing', 'extracted', 'validated', 'needs_review', 'ready_to_sync', 'synced', 'failed', name='job_status_enum', create_type=False),
        default='uploaded',
        nullable=False
    )
    source_filename: Mapped[str] = mapped_column(String(512), nullable=False)
    page_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    error_code: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    error_details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_by_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True
    )

    # Relationships
    client: Mapped["Client"] = relationship("Client", back_populates="jobs")
    created_by_user: Mapped[Optional["User"]] = relationship(
        "User",
        back_populates="created_jobs",
        foreign_keys=[created_by_user_id]
    )
    documents: Mapped[List["Document"]] = relationship(
        "Document",
        back_populates="job",
        cascade="all, delete-orphan"
    )
    extraction_results: Mapped[List["ExtractionResult"]] = relationship(
        "ExtractionResult",
        back_populates="job",
        cascade="all, delete-orphan"
    )
    merged_invoice: Mapped[Optional["MergedInvoice"]] = relationship(
        "MergedInvoice",
        back_populates="job",
        uselist=False,
        cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Job(id={self.id}, status={self.status}, filename={self.source_filename})>"
