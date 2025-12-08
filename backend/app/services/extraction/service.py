"""Dual Model Extraction Service."""
import base64
from typing import List, Tuple, Optional, Dict, Any
from uuid import UUID
import asyncio

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models import Job, Document, Page, ExtractionResult
from app.schemas.extraction import DocumentSummary, PageSummary
from app.services.extraction.adapters.base import ExtractionModelAdapter
from app.services.extraction.adapters.openai_adapter import OpenAIAdapter
from app.services.extraction.adapters.anthropic_adapter import AnthropicAdapter
from app.core.config import settings
from app.core.exceptions import ExtractionError


class ExtractionService:
    """Service for running dual model extraction on invoices."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.adapters: Dict[str, ExtractionModelAdapter] = {
            # OpenAI models
            "gpt-5.1-2025-11-13": OpenAIAdapter("gpt-5.1-2025-11-13"),
            "gpt-4.1-2025-04-14": OpenAIAdapter("gpt-4.1-2025-04-14"),
            "gpt-4o-2024-08-06": OpenAIAdapter("gpt-4o-2024-08-06"),
            # Anthropic models
            "claude-sonnet-4-5-20250929": AnthropicAdapter("claude-sonnet-4-5-20250929"),
            "claude-opus-4-5-20251101": AnthropicAdapter("claude-opus-4-5-20251101"),
            "claude-haiku-4-5": AnthropicAdapter("claude-haiku-4-5"),
        }

    async def _load_document_summary(self, job_id: UUID) -> Tuple[DocumentSummary, List[dict]]:
        """Load document summary and image data for a job."""
        result = await self.db.execute(
            select(Job)
            .options(
                selectinload(Job.documents).selectinload(Document.pages)
            )
            .where(Job.id == job_id)
        )
        job = result.scalar_one_or_none()
        if not job:
            raise ExtractionError(
                message=f"Job {job_id} not found",
                code="JOB_NOT_FOUND"
            )

        pages: List[PageSummary] = []
        image_data: List[dict] = []

        for document in job.documents:
            for page in sorted(document.pages, key=lambda p: p.page_number):
                pages.append(PageSummary(
                    page_number=page.page_number,
                    image_url=page.image_path,
                    text_raw=page.text_raw
                ))

                if page.image_path:
                    try:
                        img_data = await self._load_image_data(page.image_path)
                        if img_data:
                            image_data.append(img_data)
                    except Exception:
                        pass

        doc_summary = DocumentSummary(
            job_id=str(job_id),
            client_id=str(job.client_id),
            pages=pages,
            source_filename=job.source_filename
        )

        return doc_summary, image_data

    async def _load_image_data(self, image_path: str) -> Optional[dict]:
        """Load image data from storage path."""
        try:
            with open(image_path, "rb") as f:
                data = base64.b64encode(f.read()).decode("utf-8")

            media_type = "image/png"
            if image_path.lower().endswith(".jpg") or image_path.lower().endswith(".jpeg"):
                media_type = "image/jpeg"

            return {"data": data, "media_type": media_type}
        except FileNotFoundError:
            return None

    async def _persist_extraction_result(
        self,
        job_id: UUID,
        model_name: str,
        payload: dict,
        tokens_prompt: Optional[int],
        tokens_completion: Optional[int],
        latency_ms: Optional[int]
    ) -> UUID:
        """Save extraction result to database."""
        existing = await self.db.execute(
            select(ExtractionResult)
            .where(ExtractionResult.job_id == job_id)
            .where(ExtractionResult.model_name == model_name)
        )
        if existing.scalar_one_or_none():
            await self.db.execute(
                ExtractionResult.__table__.delete().where(
                    ExtractionResult.job_id == job_id,
                    ExtractionResult.model_name == model_name
                )
            )

        result = ExtractionResult(
            job_id=job_id,
            model_name=model_name,
            version="1.0",
            payload_json=payload,
            tokens_used_prompt=tokens_prompt,
            tokens_used_completion=tokens_completion,
            api_latency_ms=latency_ms
        )
        self.db.add(result)
        await self.db.flush()
        return result.id

    async def run_single_extraction(
        self,
        job_id: UUID,
        model_name: str
    ) -> Tuple[str, UUID]:
        """Run extraction for a single model."""
        if model_name not in self.adapters:
            raise ExtractionError(
                message=f"Unknown model: {model_name}",
                code="UNKNOWN_MODEL"
            )

        doc_summary, image_data = await self._load_document_summary(job_id)
        adapter = self.adapters[model_name]

        payload, metrics = await adapter.extract(doc_summary, image_data)

        result_id = await self._persist_extraction_result(
            job_id=job_id,
            model_name=model_name,
            payload=payload,
            tokens_prompt=metrics.tokens_used_prompt,
            tokens_completion=metrics.tokens_used_completion,
            latency_ms=metrics.api_latency_ms
        )

        return model_name, result_id

    async def run_dual_extraction(
        self,
        job_id: UUID,
        model_names: Optional[List[str]] = None
    ) -> List[Tuple[str, UUID]]:
        """
        Run dual model extraction for a job.

        Args:
            job_id: The job ID to extract
            model_names: List of model names to use (defaults to configured models)

        Returns:
            List of (model_name, extraction_result_id) tuples
        """
        if model_names is None:
            model_names = settings.default_extraction_models

        tasks = [
            self.run_single_extraction(job_id, model_name)
            for model_name in model_names
        ]

        results = await asyncio.gather(*tasks, return_exceptions=True)

        successful_results = []
        errors = []

        for result in results:
            if isinstance(result, Exception):
                errors.append(result)
            else:
                successful_results.append(result)

        if not successful_results:
            if errors:
                raise errors[0]
            raise ExtractionError(
                message="No extraction results produced",
                code="NO_RESULTS"
            )

        return successful_results
