"""API routes for Review operations."""
from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.api.deps import get_db
from app.models import (
    Job, MergedInvoice, ValidationIssue, JobStatus, ReviewStatus
)
from app.schemas import (
    MergedInvoiceResponse,
    ReviewUpdateRequest,
    InvoiceFieldUpdate,
)

router = APIRouter(prefix="/review", tags=["review"])


@router.get("/pending")
async def get_pending_reviews(
    client_id: UUID = None,
    page: int = 1,
    page_size: int = 20,
    db: AsyncSession = Depends(get_db)
):
    """Get invoices pending review."""
    query = select(MergedInvoice).options(
        selectinload(MergedInvoice.validation_issues),
        selectinload(MergedInvoice.job),
        selectinload(MergedInvoice.vendor)
    ).where(
        MergedInvoice.review_status == ReviewStatus.PENDING
    )

    if client_id:
        query = query.where(MergedInvoice.client_id == client_id)

    query = query.order_by(MergedInvoice.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    invoices = result.scalars().all()

    return [
        {
            "id": str(inv.id),
            "job_id": str(inv.job_id),
            "client_id": str(inv.client_id),
            "vendor_id": str(inv.vendor_id) if inv.vendor_id else None,
            "canonical_json": inv.canonical_json,
            "field_confidence_json": inv.field_confidence_json,
            "has_conflicts": inv.has_conflicts,
            "validation_issues": [
                {
                    "id": str(issue.id),
                    "issue_code": issue.issue_code,
                    "field_path": issue.field_path,
                    "details": issue.details
                }
                for issue in inv.validation_issues
            ],
            "source_filename": inv.job.source_filename if inv.job else None,
            "created_at": inv.created_at.isoformat()
        }
        for inv in invoices
    ]


@router.get("/{invoice_id}", response_model=MergedInvoiceResponse)
async def get_invoice_for_review(
    invoice_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get a merged invoice for review."""
    result = await db.execute(
        select(MergedInvoice)
        .options(selectinload(MergedInvoice.validation_issues))
        .where(MergedInvoice.id == invoice_id)
    )
    invoice = result.scalar_one_or_none()
    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Invoice {invoice_id} not found"
        )
    return invoice


@router.post("/{invoice_id}/approve")
async def approve_invoice(
    invoice_id: UUID,
    request: ReviewUpdateRequest,
    user_id: UUID = None,
    db: AsyncSession = Depends(get_db)
):
    """Approve or reject a merged invoice."""
    result = await db.execute(
        select(MergedInvoice)
        .options(selectinload(MergedInvoice.job))
        .where(MergedInvoice.id == invoice_id)
    )
    invoice = result.scalar_one_or_none()
    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Invoice {invoice_id} not found"
        )

    if request.approved:
        invoice.review_status = ReviewStatus.APPROVED
        if request.canonical_json:
            invoice.canonical_json = request.canonical_json
        if request.vendor_id:
            invoice.vendor_id = UUID(request.vendor_id)
        invoice.requires_review = False

        if invoice.job:
            invoice.job.status = JobStatus.READY_TO_SYNC
    else:
        invoice.review_status = ReviewStatus.REJECTED
        if invoice.job:
            invoice.job.status = JobStatus.FAILED

    invoice.reviewed_at = datetime.utcnow()
    invoice.reviewed_by_user_id = user_id

    await db.flush()
    await db.refresh(invoice)

    return {
        "id": str(invoice.id),
        "review_status": invoice.review_status.value,
        "job_status": invoice.job.status.value if invoice.job else None
    }


@router.put("/{invoice_id}/field")
async def update_invoice_field(
    invoice_id: UUID,
    update: InvoiceFieldUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update a specific field in the canonical invoice."""
    result = await db.execute(
        select(MergedInvoice).where(MergedInvoice.id == invoice_id)
    )
    invoice = result.scalar_one_or_none()
    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Invoice {invoice_id} not found"
        )

    canonical = invoice.canonical_json.copy()
    path_parts = update.field_path.split(".")

    target = canonical
    for part in path_parts[:-1]:
        if "[" in part:
            key, idx = part.rstrip("]").split("[")
            target = target[key][int(idx)]
        else:
            target = target[part]

    final_key = path_parts[-1]
    if "[" in final_key:
        key, idx = final_key.rstrip("]").split("[")
        target[key][int(idx)] = update.value
    else:
        target[final_key] = update.value

    invoice.canonical_json = canonical
    await db.flush()
    await db.refresh(invoice)

    return {"status": "updated", "field_path": update.field_path}


@router.delete("/{invoice_id}/issues/{issue_id}")
async def dismiss_validation_issue(
    invoice_id: UUID,
    issue_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Dismiss a validation issue."""
    result = await db.execute(
        select(ValidationIssue)
        .where(ValidationIssue.id == issue_id)
        .where(ValidationIssue.merged_invoice_id == invoice_id)
    )
    issue = result.scalar_one_or_none()
    if not issue:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Issue {issue_id} not found"
        )

    await db.delete(issue)
    await db.flush()

    remaining = await db.execute(
        select(ValidationIssue).where(ValidationIssue.merged_invoice_id == invoice_id)
    )
    if not remaining.scalars().first():
        invoice_result = await db.execute(
            select(MergedInvoice).where(MergedInvoice.id == invoice_id)
        )
        invoice = invoice_result.scalar_one()
        invoice.requires_review = False
        await db.flush()

    return {"status": "dismissed"}
