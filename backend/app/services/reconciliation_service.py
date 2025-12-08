"""Reconciliation Service - merges outputs from multiple extraction models."""
from typing import Dict, Any, List, Optional, Tuple
from uuid import UUID
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models import (
    Job, ExtractionResult, MergedInvoice, ValidationIssue,
    JobStatus, ReviewStatus, IssueCode
)
from app.core.config import settings


class ReconciliationService:
    """Service for reconciling extraction results from multiple models."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.confidence_threshold = settings.auto_approve_confidence_threshold

    async def reconcile(self, job_id: UUID) -> MergedInvoice:
        """
        Reconcile extraction results for a job into a merged invoice.

        This compares outputs from multiple models and creates a consensus
        canonical invoice, tracking confidence and conflicts.
        """
        results = await self._load_extraction_results(job_id)

        if len(results) == 0:
            raise ValueError(f"No extraction results found for job {job_id}")

        if len(results) == 1:
            merged_data, confidence, has_conflicts = self._single_model_merge(results[0])
        else:
            merged_data, confidence, has_conflicts = self._dual_model_merge(results)

        job_result = await self.db.execute(
            select(Job).where(Job.id == job_id)
        )
        job = job_result.scalar_one()

        merged_invoice = MergedInvoice(
            job_id=job_id,
            client_id=job.client_id,
            canonical_json=merged_data,
            field_confidence_json=confidence,
            has_conflicts=has_conflicts,
            requires_review=has_conflicts or self._needs_review(confidence),
            review_status=ReviewStatus.PENDING if has_conflicts else ReviewStatus.NOT_REQUIRED
        )

        self.db.add(merged_invoice)
        await self.db.flush()

        job.status = JobStatus.VALIDATED if not merged_invoice.requires_review else JobStatus.NEEDS_REVIEW
        await self.db.flush()

        await self.db.refresh(merged_invoice)
        return merged_invoice

    async def _load_extraction_results(self, job_id: UUID) -> List[dict]:
        """Load extraction results for a job."""
        result = await self.db.execute(
            select(ExtractionResult).where(ExtractionResult.job_id == job_id)
        )
        extraction_results = result.scalars().all()
        return [r.payload_json for r in extraction_results]

    def _single_model_merge(
        self,
        result: dict
    ) -> Tuple[dict, dict, bool]:
        """Merge from single model output."""
        data = result.get("data", {})
        confidence = {}

        for field_path in self._get_field_paths(data):
            confidence[field_path] = 0.85

        return data, confidence, False

    def _dual_model_merge(
        self,
        results: List[dict]
    ) -> Tuple[dict, dict, bool]:
        """Merge from two model outputs with conflict detection."""
        result_a = results[0].get("data", {})
        result_b = results[1].get("data", {}) if len(results) > 1 else {}

        merged = {}
        confidence = {}
        has_conflicts = False

        merged["vendor"] = self._merge_object(
            result_a.get("vendor", {}),
            result_b.get("vendor", {}),
            confidence,
            "vendor"
        )

        merged["invoice"] = self._merge_object(
            result_a.get("invoice", {}),
            result_b.get("invoice", {}),
            confidence,
            "invoice"
        )

        merged["lines"], lines_conflict = self._merge_lines(
            result_a.get("lines", []),
            result_b.get("lines", []),
            confidence
        )
        has_conflicts = has_conflicts or lines_conflict

        merged["meta"] = result_a.get("meta", result_b.get("meta", {}))

        for path, conf in confidence.items():
            if conf < 0.8:
                has_conflicts = True
                break

        return merged, confidence, has_conflicts

    def _merge_object(
        self,
        obj_a: dict,
        obj_b: dict,
        confidence: dict,
        prefix: str
    ) -> dict:
        """Merge two objects field by field."""
        merged = {}
        all_keys = set(obj_a.keys()) | set(obj_b.keys())

        for key in all_keys:
            val_a = obj_a.get(key)
            val_b = obj_b.get(key)
            path = f"{prefix}.{key}"

            if val_a == val_b:
                merged[key] = val_a
                confidence[path] = 1.0
            elif val_a is None:
                merged[key] = val_b
                confidence[path] = 0.9
            elif val_b is None:
                merged[key] = val_a
                confidence[path] = 0.9
            else:
                if isinstance(val_a, (int, float)) and isinstance(val_b, (int, float)):
                    if abs(val_a - val_b) / max(abs(val_a), abs(val_b), 1) < 0.01:
                        merged[key] = val_a
                        confidence[path] = 0.95
                    else:
                        merged[key] = val_a
                        confidence[path] = 0.5
                else:
                    merged[key] = val_a
                    confidence[path] = 0.6

        return merged

    def _merge_lines(
        self,
        lines_a: List[dict],
        lines_b: List[dict],
        confidence: dict
    ) -> Tuple[List[dict], bool]:
        """Merge line items from two extractions."""
        has_conflict = False

        if len(lines_a) != len(lines_b):
            has_conflict = True

        merged_lines = []
        max_lines = max(len(lines_a), len(lines_b))

        for i in range(max_lines):
            line_a = lines_a[i] if i < len(lines_a) else {}
            line_b = lines_b[i] if i < len(lines_b) else {}

            merged_line = self._merge_object(
                line_a,
                line_b,
                confidence,
                f"lines[{i}]"
            )
            merged_lines.append(merged_line)

        return merged_lines, has_conflict

    def _get_field_paths(self, data: dict, prefix: str = "") -> List[str]:
        """Get all field paths from nested dict."""
        paths = []
        for key, value in data.items():
            path = f"{prefix}.{key}" if prefix else key
            if isinstance(value, dict):
                paths.extend(self._get_field_paths(value, path))
            elif isinstance(value, list):
                for i, item in enumerate(value):
                    if isinstance(item, dict):
                        paths.extend(self._get_field_paths(item, f"{path}[{i}]"))
            else:
                paths.append(path)
        return paths

    def _needs_review(self, confidence: dict) -> bool:
        """Check if any field falls below confidence threshold."""
        for path, conf in confidence.items():
            if conf < self.confidence_threshold:
                return True
        return False
