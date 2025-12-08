"""User model - human users with access control."""
from typing import TYPE_CHECKING, Optional
import uuid
from sqlalchemy import String, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID, ENUM

from app.db.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.client import Client
    from app.models.job import Job
    from app.models.merged_invoice import MergedInvoice


class User(Base, UUIDMixin, TimestampMixin):
    """User model for authentication and access control."""

    __tablename__ = "users"

    client_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("clients.id", ondelete="CASCADE"),
        nullable=False
    )
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(
        ENUM('admin', 'reviewer', 'viewer', name='user_role_enum', create_type=False),
        default='viewer',
        nullable=False
    )

    # Relationships
    client: Mapped["Client"] = relationship("Client", back_populates="users")
    created_jobs: Mapped[list["Job"]] = relationship(
        "Job",
        back_populates="created_by_user",
        foreign_keys="Job.created_by_user_id"
    )
    reviewed_invoices: Mapped[list["MergedInvoice"]] = relationship(
        "MergedInvoice",
        back_populates="reviewed_by_user",
        foreign_keys="MergedInvoice.reviewed_by_user_id"
    )

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email={self.email}, role={self.role})>"
