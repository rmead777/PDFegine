"""ValidationIssue model - why a merged invoice was not auto-approved."""
from typing import TYPE_CHECKING, Optional
import uuid
from sqlalchemy import String, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

from app.db.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.merged_invoice import MergedInvoice


class ValidationIssue(Base, UUIDMixin, TimestampMixin):
    """Validation issue for a merged invoice."""

    __tablename__ = "validation_issues"

    merged_invoice_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("merged_invoices.id", ondelete="CASCADE"),
        nullable=False
    )
    issue_code: Mapped[str] = mapped_column(String(100), nullable=False)
    field_path: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    details: Mapped[str] = mapped_column(Text, nullable=False)

    # Relationships
    merged_invoice: Mapped["MergedInvoice"] = relationship(
        "MergedInvoice",
        back_populates="validation_issues"
    )

    def __repr__(self) -> str:
        return f"<ValidationIssue(id={self.id}, code={self.issue_code}, field={self.field_path})>"
