"""Custom exception classes for the application."""
from typing import Optional, Dict, Any


class InvoiceIngestionError(Exception):
    """Base exception for all application errors."""

    def __init__(self, message: str, code: str, details: Optional[Dict[str, Any]] = None):
        self.message = message
        self.code = code
        self.details = details or {}
        super().__init__(message)


class ExtractionError(InvoiceIngestionError):
    """Errors during invoice extraction."""
    pass


class ModelTimeoutError(ExtractionError):
    """Model API timeout."""

    def __init__(self, model_name: str, timeout_seconds: int):
        super().__init__(
            message=f"Model {model_name} did not respond within {timeout_seconds}s",
            code="MODEL_TIMEOUT",
            details={"model_name": model_name, "timeout_seconds": timeout_seconds}
        )


class ModelRateLimitError(ExtractionError):
    """Model API rate limit exceeded."""

    def __init__(self, model_name: str, retry_after: Optional[int] = None):
        super().__init__(
            message=f"Rate limit exceeded for {model_name}",
            code="MODEL_RATE_LIMIT",
            details={"model_name": model_name, "retry_after": retry_after}
        )


class ModelInvalidJsonError(ExtractionError):
    """Model returned invalid JSON."""

    def __init__(self, model_name: str, raw_output: str):
        super().__init__(
            message=f"Model {model_name} returned invalid JSON",
            code="MODEL_INVALID_JSON",
            details={"model_name": model_name, "raw_output": raw_output[:500]}
        )


class ModelPartialOutputError(ExtractionError):
    """Model returned incomplete output."""

    def __init__(self, model_name: str, missing_fields: list):
        super().__init__(
            message=f"Model {model_name} returned incomplete data",
            code="MODEL_PARTIAL_OUTPUT",
            details={"model_name": model_name, "missing_fields": missing_fields}
        )


class ValidationError(InvoiceIngestionError):
    """Errors during invoice validation."""
    pass


class ReconciliationError(InvoiceIngestionError):
    """Errors during model output reconciliation."""
    pass


class QuickBooksError(InvoiceIngestionError):
    """Errors during QuickBooks sync."""
    pass


class VendorNotFoundError(InvoiceIngestionError):
    """Vendor could not be resolved."""

    def __init__(self, vendor_name: str):
        super().__init__(
            message=f"Could not resolve vendor: {vendor_name}",
            code="VENDOR_UNRESOLVED",
            details={"vendor_name": vendor_name}
        )


class DuplicateInvoiceError(InvoiceIngestionError):
    """Possible duplicate invoice detected."""

    def __init__(self, invoice_number: str, existing_job_id: str):
        super().__init__(
            message=f"Possible duplicate invoice: {invoice_number}",
            code="DUPLICATE_POSSIBLE",
            details={"invoice_number": invoice_number, "existing_job_id": existing_job_id}
        )
