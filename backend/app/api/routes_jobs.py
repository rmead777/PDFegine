"""API routes for Job management."""
import logging
import math
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.api.deps import get_db, get_job, get_client
from app.models import Job, Document, Page, ExtractionResult, MergedInvoice, Client
from app.schemas import (
    JobCreate,
    JobUpdate,
    JobResponse,
    JobDetailResponse,
    JobListResponse,
)
from app.core.config import settings
from app.services.storage_service import storage_service
from app.services.job_processor import JobProcessor

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("/", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
async def create_job(
    client_id: UUID = Form(...),
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db)
):
    """Create a new job by uploading an invoice document."""
    client_result = await db.execute(
        select(Client).where(Client.id == client_id)
    )
    client = client_result.scalar_one_or_none()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Client {client_id} not found"
        )

    job = Job(
        client_id=client_id,
        source_filename=file.filename or "unknown.pdf",
        status='uploaded'
    )
    db.add(job)
    await db.flush()

    # Actually save the uploaded file to disk
    filename = file.filename or "unknown.pdf"
    storage_path = await storage_service.save_upload(
        job.id,
        filename,
        file.file
    )
    logger.info(f"Saved uploaded file to {storage_path}")

    document = Document(
        job_id=job.id,
        storage_path=storage_path,
        mime_type=file.content_type or "application/pdf",
        is_primary=True
    )
    db.add(document)

    await db.refresh(job)
    return job


@router.get("/", response_model=JobListResponse)
async def list_jobs(
    client_id: Optional[UUID] = None,
    status_filter: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
    db: AsyncSession = Depends(get_db)
):
    """List jobs with pagination and filtering."""
    query = select(Job)

    if client_id:
        query = query.where(Job.client_id == client_id)
    if status_filter:
        query = query.where(Job.status == status_filter)

    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    query = query.order_by(Job.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    jobs = result.scalars().all()

    return JobListResponse(
        items=jobs,
        total=total,
        page=page,
        page_size=page_size,
        pages=math.ceil(total / page_size) if total > 0 else 1
    )


@router.get("/{job_id}", response_model=JobDetailResponse)
async def get_job_detail(
    job_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get job details including documents, extraction results, and merged invoice."""
    result = await db.execute(
        select(Job)
        .options(
            selectinload(Job.documents).selectinload(Document.pages),
            selectinload(Job.extraction_results),
            selectinload(Job.merged_invoice).selectinload(MergedInvoice.validation_issues)
        )
        .where(Job.id == job_id)
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job {job_id} not found"
        )
    return job


@router.put("/{job_id}", response_model=JobResponse)
async def update_job(
    job_data: JobUpdate,
    job: Job = Depends(get_job),
    db: AsyncSession = Depends(get_db)
):
    """Update job status or error details."""
    update_data = job_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(job, field, value)
    await db.flush()
    await db.refresh(job)
    return job


@router.delete("/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_job(
    job: Job = Depends(get_job),
    db: AsyncSession = Depends(get_db)
):
    """Delete a job."""
    await db.delete(job)
    await db.flush()


@router.post("/{job_id}/process", response_model=JobResponse)
async def process_job(
    job_id: UUID,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """Start processing a job (extraction -> reconciliation -> validation)."""
    result = await db.execute(
        select(Job).where(Job.id == job_id)
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job {job_id} not found"
        )

    if job.status != 'uploaded':
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Job is in status {job.status}, expected 'uploaded'"
        )

    # Run the full processing pipeline
    logger.info(f"Starting processing pipeline for job {job_id}")
    processor = JobProcessor(db)

    try:
        await processor.process(job_id)
    except Exception as e:
        logger.exception(f"Processing failed for job {job_id}: {e}")
        # Re-fetch job to get updated status
        result = await db.execute(select(Job).where(Job.id == job_id))
        job = result.scalar_one_or_none()
        if job and job.status != 'failed':
            job.status = 'failed'
            job.error_code = 'PROCESSING_ERROR'
            job.error_details = str(e)
            await db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Processing failed: {str(e)}"
        )

    # Re-fetch job with updated status
    result = await db.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one()

    return job


@router.get("/{job_id}/pages", response_model=list)
async def get_job_pages(
    job_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get all pages for a job."""
    result = await db.execute(
        select(Job)
        .options(selectinload(Job.documents).selectinload(Document.pages))
        .where(Job.id == job_id)
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job {job_id} not found"
        )

    pages = []
    for doc in job.documents:
        for page in doc.pages:
            pages.append({
                "id": str(page.id),
                "page_number": page.page_number,
                "image_path": page.image_path,
                "text_raw": page.text_raw
            })
    return sorted(pages, key=lambda x: x["page_number"])
