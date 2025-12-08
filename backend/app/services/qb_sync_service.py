"""QuickBooks Sync Service - handles sync to QuickBooks."""
from typing import Optional
from uuid import UUID
import httpx

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models import (
    MergedInvoice, SyncRecord, Client, Job,
    SyncStatus, TargetSystem, JobStatus
)
from app.services.qb_mapping_service import QuickBooksMappingService
from app.core.config import settings
from app.core.exceptions import QuickBooksError


class QuickBooksSyncService:
    """Service for syncing invoices to QuickBooks."""

    QBO_BASE_URL = "https://quickbooks.api.intuit.com"

    def __init__(self, db: AsyncSession):
        self.db = db
        self.mapping_service = QuickBooksMappingService(db)

    async def sync_invoice(
        self,
        merged_invoice_id: UUID,
        access_token: str
    ) -> SyncRecord:
        """
        Sync a merged invoice to QuickBooks.

        Creates a Bill in QuickBooks and records the sync.
        """
        result = await self.db.execute(
            select(MergedInvoice).where(MergedInvoice.id == merged_invoice_id)
        )
        invoice = result.scalar_one()

        client_result = await self.db.execute(
            select(Client).where(Client.id == invoice.client_id)
        )
        client = client_result.scalar_one()

        validation_errors = await self.mapping_service.validate_qb_mapping(merged_invoice_id)
        if validation_errors:
            raise QuickBooksError(
                message="; ".join(validation_errors),
                code="QB_VALIDATION_FAILED",
                details={"errors": validation_errors}
            )

        qb_payload = await self.mapping_service.map_to_qb_bill(merged_invoice_id)

        target_system = (
            TargetSystem.QUICKBOOKS_ONLINE
            if client.quickbooks_type.value == "qbo"
            else TargetSystem.QUICKBOOKS_DESKTOP
        )

        sync_record = SyncRecord(
            merged_invoice_id=merged_invoice_id,
            client_id=invoice.client_id,
            target_system=target_system,
            status=SyncStatus.PENDING,
            request_payload_json=qb_payload
        )
        self.db.add(sync_record)
        await self.db.flush()

        try:
            if target_system == TargetSystem.QUICKBOOKS_ONLINE:
                response = await self._send_to_qbo(
                    qb_payload,
                    client.quickbooks_company_id,
                    access_token
                )
            else:
                response = await self._send_to_desktop(qb_payload)

            sync_record.status = SyncStatus.SUCCESS
            sync_record.response_payload_json = response
            sync_record.target_txn_id = response.get("Bill", {}).get("Id")

            job_result = await self.db.execute(
                select(Job).where(Job.id == invoice.job_id)
            )
            job = job_result.scalar_one()
            job.status = JobStatus.SYNCED

        except Exception as e:
            sync_record.status = SyncStatus.FAILED
            sync_record.error_message = str(e)

            raise QuickBooksError(
                message=f"QuickBooks sync failed: {str(e)}",
                code="QB_SYNC_FAILED"
            )

        await self.db.flush()
        await self.db.refresh(sync_record)
        return sync_record

    async def _send_to_qbo(
        self,
        payload: dict,
        company_id: str,
        access_token: str
    ) -> dict:
        """Send bill to QuickBooks Online API."""
        url = f"{self.QBO_BASE_URL}/v3/company/{company_id}/bill"

        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
            "Accept": "application/json"
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                json=payload,
                headers=headers,
                timeout=30.0
            )

            if response.status_code not in (200, 201):
                error_body = response.text
                raise QuickBooksError(
                    message=f"QBO API error: {response.status_code}",
                    code="QBO_API_ERROR",
                    details={"status": response.status_code, "body": error_body}
                )

            return response.json()

    async def _send_to_desktop(self, payload: dict) -> dict:
        """
        Send bill to QuickBooks Desktop via Web Connector.

        This is a placeholder - actual implementation would queue
        the request for the Web Connector to pick up.
        """
        return {
            "Bill": {
                "Id": "DESKTOP-QUEUED",
                "status": "queued_for_web_connector"
            }
        }

    async def get_sync_status(
        self,
        merged_invoice_id: UUID
    ) -> Optional[SyncRecord]:
        """Get sync status for an invoice."""
        result = await self.db.execute(
            select(SyncRecord).where(SyncRecord.merged_invoice_id == merged_invoice_id)
        )
        return result.scalar_one_or_none()

    async def retry_sync(
        self,
        sync_record_id: UUID,
        access_token: str
    ) -> SyncRecord:
        """Retry a failed sync."""
        result = await self.db.execute(
            select(SyncRecord).where(SyncRecord.id == sync_record_id)
        )
        sync_record = result.scalar_one()

        if sync_record.status == SyncStatus.SUCCESS:
            raise QuickBooksError(
                message="Sync already succeeded",
                code="SYNC_ALREADY_SUCCESS"
            )

        return await self.sync_invoice(
            sync_record.merged_invoice_id,
            access_token
        )
