"""Validation Service - validates merged invoices and creates issues."""
from typing import List, Optional, Tuple
from uuid import UUID
from datetime import datetime, timedelta
from decimal import Decimal
import re

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.models import MergedInvoice, ValidationIssue, Job
from app.models.enums import IssueCode
from app.core.config import settings


class ValidationService:
    """Service for validating merged invoices."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.duplicate_lookback_days = settings.duplicate_detection_days

    async def validate(self, merged_invoice_id: UUID) -> List[ValidationIssue]:
        """
        Run all validations on a merged invoice.

        Returns list of validation issues found.
        """
        result = await self.db.execute(
            select(MergedInvoice).where(MergedInvoice.id == merged_invoice_id)
        )
        invoice = result.scalar_one()
        canonical = invoice.canonical_json

        issues = []

        missing_fields = self._check_required_fields(canonical)
        for field in missing_fields:
            issue = ValidationIssue(
                merged_invoice_id=merged_invoice_id,
                issue_code=IssueCode.MISSING_REQUIRED_FIELD.value,
                field_path=field,
                details=f"Required field '{field}' is missing or null"
            )
            issues.append(issue)
            self.db.add(issue)

        math_errors = self._check_math(canonical)
        for field, details in math_errors:
            issue = ValidationIssue(
                merged_invoice_id=merged_invoice_id,
                issue_code=IssueCode.FAILED_MATH_CHECK.value,
                field_path=field,
                details=details
            )
            issues.append(issue)
            self.db.add(issue)

        date_errors = self._check_dates(canonical)
        for field, details in date_errors:
            issue = ValidationIssue(
                merged_invoice_id=merged_invoice_id,
                issue_code=IssueCode.INVALID_DATE.value,
                field_path=field,
                details=details
            )
            issues.append(issue)
            self.db.add(issue)

        duplicate = await self._check_duplicate(invoice)
        if duplicate:
            issue = ValidationIssue(
                merged_invoice_id=merged_invoice_id,
                issue_code=IssueCode.DUPLICATE_POSSIBLE.value,
                field_path="invoice.number",
                details=f"Possible duplicate of job {duplicate}"
            )
            issues.append(issue)
            self.db.add(issue)

        if not invoice.vendor_id:
            vendor_name = canonical.get("vendor", {}).get("name")
            if vendor_name:
                issue = ValidationIssue(
                    merged_invoice_id=merged_invoice_id,
                    issue_code=IssueCode.VENDOR_UNRESOLVED.value,
                    field_path="vendor.name",
                    details=f"Vendor '{vendor_name}' not matched to canonical vendor"
                )
                issues.append(issue)
                self.db.add(issue)

        low_confidence = self._check_confidence(invoice.field_confidence_json)
        for field in low_confidence:
            issue = ValidationIssue(
                merged_invoice_id=merged_invoice_id,
                issue_code=IssueCode.LOW_CONFIDENCE.value,
                field_path=field,
                details=f"Field '{field}' has low extraction confidence"
            )
            issues.append(issue)
            self.db.add(issue)

        if issues:
            invoice.requires_review = True
            invoice.review_status = "pending"

        await self.db.flush()
        return issues

    def _check_required_fields(self, canonical: dict) -> List[str]:
        """Check for missing required fields."""
        missing = []

        invoice_data = canonical.get("invoice", {})
        if not invoice_data.get("number"):
            missing.append("invoice.number")
        if not invoice_data.get("total"):
            missing.append("invoice.total")

        vendor_data = canonical.get("vendor", {})
        if not vendor_data.get("name"):
            missing.append("vendor.name")

        return missing

    def _check_math(self, canonical: dict) -> List[Tuple[str, str]]:
        """Check mathematical consistency."""
        errors = []

        invoice_data = canonical.get("invoice", {})
        lines = canonical.get("lines", [])

        for i, line in enumerate(lines):
            qty = line.get("quantity")
            price = line.get("unit_price")
            total = line.get("line_total")

            if qty and price and total:
                expected = float(qty) * float(price)
                if abs(expected - float(total)) > 0.01:
                    errors.append((
                        f"lines[{i}].line_total",
                        f"Line total {total} doesn't match qty({qty}) x price({price}) = {expected:.2f}"
                    ))

        subtotal = invoice_data.get("subtotal")
        if subtotal and lines:
            line_sum = sum(
                float(line.get("line_total", 0) or 0)
                for line in lines
            )
            if abs(line_sum - float(subtotal)) > 0.01:
                errors.append((
                    "invoice.subtotal",
                    f"Subtotal {subtotal} doesn't match sum of line totals {line_sum:.2f}"
                ))

        subtotal = invoice_data.get("subtotal") or 0
        tax = invoice_data.get("tax") or 0
        shipping = invoice_data.get("shipping") or 0
        total = invoice_data.get("total")

        if total and subtotal:
            expected_total = float(subtotal) + float(tax) + float(shipping)
            if abs(expected_total - float(total)) > 0.01:
                errors.append((
                    "invoice.total",
                    f"Total {total} doesn't match subtotal({subtotal}) + tax({tax}) + shipping({shipping}) = {expected_total:.2f}"
                ))

        return errors

    def _check_dates(self, canonical: dict) -> List[Tuple[str, str]]:
        """Check date validity and consistency."""
        errors = []
        invoice_data = canonical.get("invoice", {})

        date_pattern = re.compile(r"^\d{4}-\d{2}-\d{2}$")

        for field in ["issue_date", "due_date"]:
            value = invoice_data.get(field)
            if value:
                if not date_pattern.match(value):
                    errors.append((
                        f"invoice.{field}",
                        f"Date '{value}' is not in YYYY-MM-DD format"
                    ))
                else:
                    try:
                        datetime.strptime(value, "%Y-%m-%d")
                    except ValueError:
                        errors.append((
                            f"invoice.{field}",
                            f"Date '{value}' is not a valid date"
                        ))

        issue_date = invoice_data.get("issue_date")
        due_date = invoice_data.get("due_date")
        if issue_date and due_date:
            try:
                issue = datetime.strptime(issue_date, "%Y-%m-%d")
                due = datetime.strptime(due_date, "%Y-%m-%d")
                if due < issue:
                    errors.append((
                        "invoice.due_date",
                        f"Due date {due_date} is before issue date {issue_date}"
                    ))
            except ValueError:
                pass

        return errors

    async def _check_duplicate(self, invoice: MergedInvoice) -> Optional[str]:
        """Check for duplicate invoices."""
        canonical = invoice.canonical_json
        invoice_number = canonical.get("invoice", {}).get("number")
        vendor_name = canonical.get("vendor", {}).get("name")

        if not invoice_number:
            return None

        cutoff_date = datetime.utcnow() - timedelta(days=self.duplicate_lookback_days)

        result = await self.db.execute(
            select(MergedInvoice)
            .where(
                and_(
                    MergedInvoice.client_id == invoice.client_id,
                    MergedInvoice.id != invoice.id,
                    MergedInvoice.created_at >= cutoff_date
                )
            )
        )
        existing_invoices = result.scalars().all()

        for existing in existing_invoices:
            existing_number = existing.canonical_json.get("invoice", {}).get("number")
            existing_vendor = existing.canonical_json.get("vendor", {}).get("name")

            if existing_number == invoice_number:
                if not vendor_name or not existing_vendor or vendor_name.upper() == existing_vendor.upper():
                    return str(existing.job_id)

        return None

    def _check_confidence(
        self,
        confidence: dict,
        threshold: float = 0.8
    ) -> List[str]:
        """Get fields with confidence below threshold."""
        low_confidence = []
        for field, conf in confidence.items():
            if conf < threshold:
                low_confidence.append(field)
        return low_confidence
