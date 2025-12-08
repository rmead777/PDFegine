"""API routes for Extraction service."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.api.deps import get_db
from app.models import Job, JobStatus, ExtractionResult
from app.schemas import (
    ExtractionRequest,
    ExtractionSuccessResponse,
    ExtractionErrorResponse,
    ExtractionResultItem,
)
from app.core.config import settings
from app.core.exceptions import ExtractionError

router = APIRouter(prefix="/internal/extraction", tags=["extraction"])


@router.post("/run", response_model=ExtractionSuccessResponse)
async def run_extraction(
    request: ExtractionRequest,
    db: AsyncSession = Depends(get_db)
):
    """Run dual model extraction for a job."""
    from app.services.extraction.service import ExtractionService

    result = await db.execute(
        select(Job)
        .options(selectinload(Job.documents))
        .where(Job.id == request.job_id)
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job {request.job_id} not found"
        )

    if not request.force:
        existing = await db.execute(
            select(ExtractionResult).where(ExtractionResult.job_id == request.job_id)
        )
        if existing.scalars().first():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Extraction results already exist. Use force=true to re-run."
            )

    models = request.models or settings.default_extraction_models

    try:
        extraction_service = ExtractionService(db)
        results = await extraction_service.run_dual_extraction(
            job_id=request.job_id,
            model_names=models
        )

        job.status = JobStatus.EXTRACTED
        await db.flush()

        return ExtractionSuccessResponse(
            job_id=request.job_id,
            status="ok",
            results=[
                ExtractionResultItem(
                    model_name=model_name,
                    extraction_result_id=result_id
                )
                for model_name, result_id in results
            ]
        )

    except ExtractionError as e:
        job.status = JobStatus.FAILED
        job.error_code = e.code
        job.error_details = e.message
        await db.flush()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "job_id": str(request.job_id),
                "status": "error",
                "error_code": e.code,
                "error_message": e.message
            }
        )


@router.get("/{job_id}/results")
async def get_extraction_results(
    job_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get extraction results for a job."""
    result = await db.execute(
        select(ExtractionResult).where(ExtractionResult.job_id == job_id)
    )
    results = result.scalars().all()
    return [
        {
            "id": str(r.id),
            "model_name": r.model_name,
            "version": r.version,
            "payload_json": r.payload_json,
            "tokens_used_prompt": r.tokens_used_prompt,
            "tokens_used_completion": r.tokens_used_completion,
            "api_latency_ms": r.api_latency_ms,
            "created_at": r.created_at.isoformat()
        }
        for r in results
    ]
