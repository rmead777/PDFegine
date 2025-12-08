"""Enumeration types for the database models."""
import enum


class QuickBooksType(str, enum.Enum):
    """QuickBooks integration type."""
    QBO = "qbo"
    DESKTOP = "desktop"
    NONE = "none"


class UserRole(str, enum.Enum):
    """User access roles."""
    ADMIN = "admin"
    REVIEWER = "reviewer"
    VIEWER = "viewer"


class JobStatus(str, enum.Enum):
    """Job processing status."""
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    EXTRACTED = "extracted"
    VALIDATED = "validated"
    NEEDS_REVIEW = "needs_review"
    READY_TO_SYNC = "ready_to_sync"
    SYNCED = "synced"
    FAILED = "failed"


class ReviewStatus(str, enum.Enum):
    """Review status for merged invoices."""
    NOT_REQUIRED = "not_required"
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class TargetSystem(str, enum.Enum):
    """Target sync system."""
    QUICKBOOKS_ONLINE = "quickbooks_online"
    QUICKBOOKS_DESKTOP = "quickbooks_desktop"


class SyncStatus(str, enum.Enum):
    """Sync record status."""
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"


class IssueCode(str, enum.Enum):
    """Validation issue codes."""
    MISSING_REQUIRED_FIELD = "MISSING_REQUIRED_FIELD"
    FAILED_MATH_CHECK = "FAILED_MATH_CHECK"
    VENDOR_UNRESOLVED = "VENDOR_UNRESOLVED"
    DUPLICATE_POSSIBLE = "DUPLICATE_POSSIBLE"
    LOW_CONFIDENCE = "LOW_CONFIDENCE"
    MODEL_DISAGREEMENT = "MODEL_DISAGREEMENT"
    INVALID_DATE = "INVALID_DATE"
    INVALID_AMOUNT = "INVALID_AMOUNT"
