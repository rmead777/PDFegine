"""OpenAI Vision API adapter for extraction."""
import time
import asyncio
from typing import Dict, Any, Tuple, Optional, List

import openai
from openai import AsyncOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.services.extraction.adapters.base import ExtractionModelAdapter, ExtractionMetrics
from app.services.extraction.prompt_builder import PromptBuilder
from app.services.extraction.schema_validator import SchemaValidator
from app.schemas.extraction import DocumentSummary
from app.core.config import settings
from app.core.exceptions import (
    ModelTimeoutError,
    ModelRateLimitError,
    ModelInvalidJsonError,
)


class OpenAIAdapter(ExtractionModelAdapter):
    """Adapter for OpenAI Vision models."""

    def __init__(self, model_name: str = "gpt-4-vision-preview", api_key: str = None):
        super().__init__(model_name, api_key or settings.openai_api_key)
        self.client = AsyncOpenAI(api_key=self.api_key)
        self.prompt_builder = PromptBuilder()
        self.schema_validator = SchemaValidator()
        self.timeout = settings.model_timeout_seconds

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        retry=retry_if_exception_type((openai.RateLimitError, openai.APITimeoutError))
    )
    async def _call_api(
        self,
        messages: List[dict],
        max_tokens: int = 4096
    ) -> Tuple[str, ExtractionMetrics]:
        """Make API call with retry logic."""
        start_time = time.time()

        try:
            response = await asyncio.wait_for(
                self.client.chat.completions.create(
                    model=self.model_name,
                    messages=messages,
                    max_tokens=max_tokens,
                    temperature=0,
                ),
                timeout=self.timeout
            )

            latency_ms = int((time.time() - start_time) * 1000)

            metrics = ExtractionMetrics(
                tokens_used_prompt=response.usage.prompt_tokens if response.usage else None,
                tokens_used_completion=response.usage.completion_tokens if response.usage else None,
                api_latency_ms=latency_ms
            )

            content = response.choices[0].message.content
            return content, metrics

        except asyncio.TimeoutError:
            raise ModelTimeoutError(self.model_name, self.timeout)
        except openai.RateLimitError as e:
            raise ModelRateLimitError(self.model_name, retry_after=60)
        except openai.APITimeoutError:
            raise ModelTimeoutError(self.model_name, self.timeout)

    async def extract(
        self,
        doc_summary: DocumentSummary,
        image_data: Optional[list] = None
    ) -> Tuple[Dict[str, Any], ExtractionMetrics]:
        """Extract invoice data using OpenAI Vision."""
        image_urls = None
        if image_data:
            image_urls = [
                f"data:{img.get('media_type', 'image/png')};base64,{img['data']}"
                for img in image_data
            ]

        messages = self.prompt_builder.build_messages_for_openai(
            doc_summary,
            image_urls=image_urls
        )

        raw_output, metrics = await self._call_api(messages)

        payload, errors = self.schema_validator.parse_and_validate(raw_output)

        if errors:
            payload, retry_metrics = await self.retry_with_correction(
                raw_output,
                "; ".join(errors)
            )
            metrics.tokens_used_prompt = (metrics.tokens_used_prompt or 0) + (retry_metrics.tokens_used_prompt or 0)
            metrics.tokens_used_completion = (metrics.tokens_used_completion or 0) + (retry_metrics.tokens_used_completion or 0)
            metrics.api_latency_ms = (metrics.api_latency_ms or 0) + (retry_metrics.api_latency_ms or 0)

        if payload is None:
            raise ModelInvalidJsonError(self.model_name, raw_output)

        return payload, metrics

    async def retry_with_correction(
        self,
        invalid_json: str,
        error_message: str
    ) -> Tuple[Dict[str, Any], ExtractionMetrics]:
        """Retry with correction prompt."""
        retry_prompt = self.prompt_builder.build_retry_prompt(invalid_json, error_message)

        messages = [
            {"role": "system", "content": self.prompt_builder.build_system_prompt()},
            {"role": "user", "content": retry_prompt}
        ]

        raw_output, metrics = await self._call_api(messages)

        payload, errors = self.schema_validator.parse_and_validate(raw_output)

        if errors:
            raise ModelInvalidJsonError(self.model_name, raw_output)

        return payload, metrics
