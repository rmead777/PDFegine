"""Client model - tenant boundary."""
from typing import TYPE_CHECKING, List, Optional
import uuid
from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID, ENUM

from app.db.base import Base, TimestampMixin, UUIDMixin
from app.models.enums import QuickBooksType

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.job import Job
    from app.models.vendor import Vendor
    from app.models.merged_invoice import MergedInvoice
    from app.models.sync_record import SyncRecord


class Client(Base, UUIDMixin, TimestampMixin):
    """Client model representing a tenant (company)."""

    __tablename__ = "clients"

    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    quickbooks_type: Mapped[str] = mapped_column(
        ENUM('qbo', 'desktop', 'none', name='quickbooks_type_enum', create_type=False),
        default='none',
        nullable=False
    )
    quickbooks_company_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    config_json: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True, default=dict)

    # Relationships
    users: Mapped[List["User"]] = relationship("User", back_populates="client", cascade="all, delete-orphan")
    jobs: Mapped[List["Job"]] = relationship("Job", back_populates="client", cascade="all, delete-orphan")
    vendors: Mapped[List["Vendor"]] = relationship("Vendor", back_populates="client", cascade="all, delete-orphan")
    merged_invoices: Mapped[List["MergedInvoice"]] = relationship("MergedInvoice", back_populates="client")
    sync_records: Mapped[List["SyncRecord"]] = relationship("SyncRecord", back_populates="client")

    def __repr__(self) -> str:
        return f"<Client(id={self.id}, name={self.name})>"


class ClientSettings(Base, UUIDMixin, TimestampMixin):
    """Separate settings table for clients."""

    __tablename__ = "client_settings"

    client_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        nullable=False,
        unique=True
    )
    settings_json: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    def __repr__(self) -> str:
        return f"<ClientSettings(client_id={self.client_id})>"
