"""QuickBooks Mapping Service - maps invoice data to QB format."""
from typing import Dict, Any, Optional, List
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models import Vendor, Client, MergedInvoice, ClientSettings
from app.models.enums import QuickBooksType


class QuickBooksMappingService:
    """Service for mapping canonical invoices to QuickBooks format."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def map_to_qb_bill(
        self,
        merged_invoice_id: UUID
    ) -> Dict[str, Any]:
        """
        Map a merged invoice to QuickBooks Bill format.

        Returns a dict ready to send to QuickBooks API.
        """
        result = await self.db.execute(
            select(MergedInvoice).where(MergedInvoice.id == merged_invoice_id)
        )
        invoice = result.scalar_one()
        canonical = invoice.canonical_json

        client_result = await self.db.execute(
            select(Client).where(Client.id == invoice.client_id)
        )
        client = client_result.scalar_one()

        settings = await self._get_client_settings(invoice.client_id)

        vendor_ref = await self._get_vendor_ref(invoice.vendor_id)

        if client.quickbooks_type == QuickBooksType.QBO:
            return self._map_to_qbo_bill(canonical, vendor_ref, settings)
        else:
            return self._map_to_desktop_bill(canonical, vendor_ref, settings)

    async def _get_client_settings(self, client_id: UUID) -> dict:
        """Get client settings for QB mapping."""
        result = await self.db.execute(
            select(ClientSettings).where(ClientSettings.client_id == client_id)
        )
        settings = result.scalar_one_or_none()
        return settings.settings_json if settings else {}

    async def _get_vendor_ref(self, vendor_id: Optional[UUID]) -> Optional[dict]:
        """Get QuickBooks vendor reference."""
        if not vendor_id:
            return None

        result = await self.db.execute(
            select(Vendor).where(Vendor.id == vendor_id)
        )
        vendor = result.scalar_one_or_none()

        if vendor and vendor.quickbooks_vendor_ref_json:
            return vendor.quickbooks_vendor_ref_json

        return None

    def _map_to_qbo_bill(
        self,
        canonical: dict,
        vendor_ref: Optional[dict],
        settings: dict
    ) -> Dict[str, Any]:
        """Map to QuickBooks Online Bill format."""
        invoice_data = canonical.get("invoice", {})
        lines = canonical.get("lines", [])

        default_account = settings.get("default_expense_account", {
            "value": "1",
            "name": "Expenses"
        })

        qb_lines = []
        for i, line in enumerate(lines):
            qb_line = {
                "Id": str(i + 1),
                "LineNum": i + 1,
                "Description": line.get("description", ""),
                "Amount": line.get("line_total") or 0,
                "DetailType": "AccountBasedExpenseLineDetail",
                "AccountBasedExpenseLineDetail": {
                    "AccountRef": default_account
                }
            }
            qb_lines.append(qb_line)

        bill = {
            "DocNumber": invoice_data.get("number"),
            "TxnDate": invoice_data.get("issue_date"),
            "DueDate": invoice_data.get("due_date"),
            "TotalAmt": invoice_data.get("total"),
            "Line": qb_lines,
            "CurrencyRef": {
                "value": invoice_data.get("currency", "USD")
            }
        }

        if vendor_ref:
            bill["VendorRef"] = vendor_ref

        if invoice_data.get("po_number"):
            bill["PrivateNote"] = f"PO: {invoice_data.get('po_number')}"

        return bill

    def _map_to_desktop_bill(
        self,
        canonical: dict,
        vendor_ref: Optional[dict],
        settings: dict
    ) -> Dict[str, Any]:
        """Map to QuickBooks Desktop Bill format (QBXML)."""
        invoice_data = canonical.get("invoice", {})
        lines = canonical.get("lines", [])

        default_account = settings.get("default_expense_account_fullname", "Expenses")

        expense_lines = []
        for line in lines:
            expense_line = {
                "AccountRef": {
                    "FullName": default_account
                },
                "Amount": str(line.get("line_total") or 0),
                "Memo": line.get("description", "")
            }
            expense_lines.append(expense_line)

        bill = {
            "RefNumber": invoice_data.get("number"),
            "TxnDate": invoice_data.get("issue_date"),
            "DueDate": invoice_data.get("due_date"),
            "ExpenseLineAdd": expense_lines
        }

        if vendor_ref:
            bill["VendorRef"] = {
                "FullName": vendor_ref.get("name", "")
            }

        return {"BillAdd": bill}

    async def validate_qb_mapping(
        self,
        merged_invoice_id: UUID
    ) -> List[str]:
        """
        Validate that invoice can be mapped to QuickBooks.

        Returns list of validation errors.
        """
        errors = []

        result = await self.db.execute(
            select(MergedInvoice).where(MergedInvoice.id == merged_invoice_id)
        )
        invoice = result.scalar_one()
        canonical = invoice.canonical_json

        if not invoice.vendor_id:
            errors.append("Vendor not resolved - cannot create QuickBooks bill")

        invoice_data = canonical.get("invoice", {})
        if not invoice_data.get("number"):
            errors.append("Invoice number required for QuickBooks")
        if not invoice_data.get("total"):
            errors.append("Invoice total required for QuickBooks")

        lines = canonical.get("lines", [])
        if not lines:
            errors.append("At least one line item required for QuickBooks")

        return errors
