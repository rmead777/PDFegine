"""Job Processor - orchestrates the full invoice processing pipeline."""
import logging
from uuid import UUID
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models import Job, Document, Page
from app.services.pdf_service import pdf_service
from app.services.storage_service import storage_service
from app.services.extraction import ExtractionService
from app.services.reconciliation_service import ReconciliationService
from app.services.validation_service import ValidationService
from app.core.config import settings

logger = logging.getLogger(__name__)


class JobProcessor:
    """Orchestrates the full invoice processing pipeline."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.extraction_service = ExtractionService(db)
        self.reconciliation_service = ReconciliationService(db)
        self.validation_service = ValidationService(db)

    async def process(self, job_id: UUID) -> None:
        """
        Process a job through the full pipeline:
        1. Extract text/images from PDF
        2. Run dual-model AI extraction
        3. Reconcile extraction results
        4. Validate the merged invoice

        Args:
            job_id: The job ID to process
        """
        try:
            # Load job with documents
            job = await self._load_job(job_id)
            if not job:
                raise ValueError(f"Job {job_id} not found")

            logger.info(f"Starting processing for job {job_id}")

            # Step 1: Process PDF and create pages
            job.status = 'processing'
            await self.db.flush()

            await self._process_document(job)

            # Step 2: Run extraction
            logger.info(f"Running extraction for job {job_id}")
            job.status = 'processing'
            await self.db.flush()

            try:
                # Use Claude Sonnet 4.5 (latest)
                extraction_results = await self.extraction_service.run_single_extraction(
                    job_id,
                    "claude-sonnet-4-5-20250929"
                )
                logger.info(f"Extraction completed for job {job_id}")
            except Exception as e:
                logger.error(f"Extraction failed for job {job_id}: {e}")
                job.status = 'failed'
                job.error_code = 'EXTRACTION_FAILED'
                job.error_details = str(e)
                await self.db.flush()
                raise

            job.status = 'extracted'
            await self.db.flush()

            # Step 3: Reconcile (merge extraction results)
            logger.info(f"Reconciling extraction for job {job_id}")
            try:
                merged_invoice = await self.reconciliation_service.reconcile(job_id)
                logger.info(f"Reconciliation completed for job {job_id}")
            except Exception as e:
                logger.error(f"Reconciliation failed for job {job_id}: {e}")
                job.status = 'failed'
                job.error_code = 'RECONCILIATION_FAILED'
                job.error_details = str(e)
                await self.db.flush()
                raise

            # Step 4: Validate
            logger.info(f"Validating merged invoice for job {job_id}")
            try:
                issues = await self.validation_service.validate(merged_invoice.id)
                logger.info(f"Validation completed for job {job_id}: {len(issues)} issues found")
            except Exception as e:
                logger.error(f"Validation failed for job {job_id}: {e}")
                job.status = 'failed'
                job.error_code = 'VALIDATION_FAILED'
                job.error_details = str(e)
                await self.db.flush()
                raise

            # Update final status based on validation
            if merged_invoice.requires_review:
                job.status = 'needs_review'
            else:
                job.status = 'ready_to_sync'

            await self.db.flush()
            await self.db.commit()

            logger.info(f"Job {job_id} processing completed with status: {job.status}")

        except Exception as e:
            logger.exception(f"Job {job_id} processing failed: {e}")
            await self.db.rollback()
            raise

    async def _load_job(self, job_id: UUID) -> Optional[Job]:
        """Load a job with its documents."""
        result = await self.db.execute(
            select(Job)
            .options(selectinload(Job.documents))
            .where(Job.id == job_id)
        )
        return result.scalar_one_or_none()

    async def _process_document(self, job: Job) -> None:
        """Process the uploaded document and create page records."""
        if not job.documents:
            raise ValueError(f"No documents found for job {job.id}")

        document = job.documents[0]  # Primary document

        # Get the actual file path
        storage_path = document.storage_path
        if not storage_path:
            raise ValueError(f"No storage path for document {document.id}")

        # Check if it's a PDF or image
        filename_lower = job.source_filename.lower()
        is_pdf = filename_lower.endswith('.pdf')

        if is_pdf:
            pages = await pdf_service.process_pdf(job.id, storage_path)
        else:
            pages = await pdf_service.process_image(job.id, storage_path)

        # Update job page count
        job.page_count = len(pages)

        # Create page records
        for page_data in pages:
            page = Page(
                document_id=document.id,
                page_number=page_data.page_number,
                image_path=page_data.image_path,
                text_raw=page_data.text
            )
            self.db.add(page)

        await self.db.flush()
        logger.info(f"Processed {len(pages)} pages for job {job.id}")


async def process_job_background(job_id: UUID, db: AsyncSession) -> None:
    """
    Background task entry point for job processing.

    This function is designed to be called from FastAPI's BackgroundTasks.
    """
    processor = JobProcessor(db)
    await processor.process(job_id)
