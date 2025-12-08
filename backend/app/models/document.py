"""Document model - physical documents per job."""
from typing import TYPE_CHECKING, List
import uuid
from sqlalchemy import String, Boolean, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

from app.db.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.job import Job
    from app.models.page import Page


class Document(Base, UUIDMixin, TimestampMixin):
    """Document model for physical documents per job."""

    __tablename__ = "documents"

    job_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("jobs.id", ondelete="CASCADE"),
        nullable=False
    )
    storage_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    job: Mapped["Job"] = relationship("Job", back_populates="documents")
    pages: Mapped[List["Page"]] = relationship(
        "Page",
        back_populates="document",
        cascade="all, delete-orphan",
        order_by="Page.page_number"
    )

    def __repr__(self) -> str:
        return f"<Document(id={self.id}, job_id={self.job_id}, mime_type={self.mime_type})>"
