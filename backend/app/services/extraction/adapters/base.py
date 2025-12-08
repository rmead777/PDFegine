"""Base class for extraction model adapters."""
from abc import ABC, abstractmethod
from typing import Dict, Any, Tuple, Optional
from dataclasses import dataclass

from app.schemas.extraction import DocumentSummary


@dataclass
class ExtractionMetrics:
    """Metrics from an extraction call."""
    tokens_used_prompt: Optional[int] = None
    tokens_used_completion: Optional[int] = None
    api_latency_ms: Optional[int] = None


class ExtractionModelAdapter(ABC):
    """Abstract base class for model adapters."""

    def __init__(self, model_name: str, api_key: str):
        self.model_name = model_name
        self.api_key = api_key

    @abstractmethod
    async def extract(
        self,
        doc_summary: DocumentSummary,
        image_data: Optional[list] = None
    ) -> Tuple[Dict[str, Any], ExtractionMetrics]:
        """
        Extract invoice data from document.

        Args:
            doc_summary: Document summary with pages and text
            image_data: Optional list of image data for vision models

        Returns:
            Tuple of (extracted payload dict, extraction metrics)

        Raises:
            ModelTimeoutError: If API call times out
            ModelRateLimitError: If rate limit exceeded
            ModelInvalidJsonError: If model returns invalid JSON
        """
        raise NotImplementedError

    @abstractmethod
    async def retry_with_correction(
        self,
        invalid_json: str,
        error_message: str
    ) -> Tuple[Dict[str, Any], ExtractionMetrics]:
        """
        Retry extraction after invalid JSON output.

        Args:
            invalid_json: The invalid JSON output from first attempt
            error_message: Error message describing the issue

        Returns:
            Tuple of (corrected payload dict, extraction metrics)
        """
        raise NotImplementedError
