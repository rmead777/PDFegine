"""ExtractionResult model - raw outputs from each model per job."""
from typing import TYPE_CHECKING, Optional
import uuid
from sqlalchemy import String, Integer, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID, JSONB

from app.db.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.job import Job


class ExtractionResult(Base, UUIDMixin, TimestampMixin):
    """Extraction result from a single model for a job."""

    __tablename__ = "extraction_results"
    __table_args__ = (
        UniqueConstraint("job_id", "model_name", name="uq_extraction_job_model"),
    )

    job_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("jobs.id", ondelete="CASCADE"),
        nullable=False
    )
    model_name: Mapped[str] = mapped_column(String(100), nullable=False)
    version: Mapped[str] = mapped_column(String(50), nullable=False, default="1.0")
    payload_json: Mapped[dict] = mapped_column(JSONB, nullable=False)
    tokens_used_prompt: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    tokens_used_completion: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    api_latency_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Relationships
    job: Mapped["Job"] = relationship("Job", back_populates="extraction_results")

    def __repr__(self) -> str:
        return f"<ExtractionResult(id={self.id}, job_id={self.job_id}, model={self.model_name})>"
