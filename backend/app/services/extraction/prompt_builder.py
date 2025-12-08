"""Prompt builder for invoice extraction."""
from typing import List, Optional
from app.schemas.extraction import DocumentSummary, PageSummary


class PromptBuilder:
    """Builds prompts for invoice extraction models."""

    SYSTEM_PROMPT = """You are an expert invoice extraction engine for accounting automation.
You receive images and text of an invoice in any layout or format.
Your job is to extract the key invoice fields into a strict JSON structure that matches the provided schema.

Rules:
1. Only output valid JSON, with no additional commentary.
2. If a field is not present, set it to null.
3. Do not invent values that are not clearly present.
4. Dates must be converted to ISO format YYYY-MM-DD.
5. Numbers must be plain numbers (no currency symbols or commas).
6. If you are uncertain about a field, leave it null and explain why in the rationale.
7. Use the "rationale" object to explain where you found each field in the invoice."""

    SCHEMA_DEFINITION = """{
  "data": {
    "vendor": {
      "name": "string or null",
      "address": "string or null",
      "tax_id": "string or null",
      "phone": "string or null",
      "email": "string or null"
    },
    "invoice": {
      "number": "string or null",
      "issue_date": "string (YYYY-MM-DD) or null",
      "due_date": "string (YYYY-MM-DD) or null",
      "currency": "string or null",
      "po_number": "string or null",
      "payment_terms": "string or null",
      "subtotal": "number or null",
      "tax": "number or null",
      "shipping": "number or null",
      "total": "number or null"
    },
    "lines": [
      {
        "description": "string",
        "quantity": "number or null",
        "unit_price": "number or null",
        "line_total": "number or null",
        "sku": "string or null",
        "uom": "string or null"
      }
    ],
    "meta": {
      "page_count": "integer",
      "source_filename": "string"
    }
  },
  "rationale": {
    "fields": {
      "<field_path>": {
        "page": "integer",
        "snippet": "string",
        "explanation": "string"
      }
    },
    "line_items": [
      {
        "index": "integer",
        "page": "integer",
        "snippet": "string",
        "explanation": "string"
      }
    ]
  }
}"""

    def __init__(self):
        pass

    def build_system_prompt(self) -> str:
        """Build the system prompt."""
        return self.SYSTEM_PROMPT

    def build_user_prompt(self, doc_summary: DocumentSummary) -> str:
        """Build the user prompt with document content."""
        prompt_parts = [
            "Extract invoice data from the following document into the JSON schema below.",
            "",
            "JSON schema:",
            self.SCHEMA_DEFINITION,
            "",
            "Document:",
            f"Source filename: {doc_summary.source_filename}",
            f"Page count: {len(doc_summary.pages)}",
            "",
            "For each page, the text content is provided below:",
        ]

        for page in doc_summary.pages:
            prompt_parts.append("")
            prompt_parts.append(f"--- Page {page.page_number} ---")
            if page.text_raw:
                prompt_parts.append(f'"""{page.text_raw}"""')
            else:
                prompt_parts.append("[No text extracted - analyze the image]")

        prompt_parts.append("")
        prompt_parts.append("Now output only the JSON.")

        return "\n".join(prompt_parts)

    def build_retry_prompt(self, invalid_json: str, error_message: str) -> str:
        """Build a retry prompt for invalid JSON."""
        return f"""The previous response was not valid JSON. Here is what you returned:

```
{invalid_json[:2000]}
```

Error: {error_message}

Please output ONLY valid JSON matching the schema, with no additional text or markdown formatting."""

    def build_messages_for_openai(
        self,
        doc_summary: DocumentSummary,
        image_urls: Optional[List[str]] = None
    ) -> List[dict]:
        """Build messages for OpenAI Vision API."""
        messages = [
            {"role": "system", "content": self.build_system_prompt()}
        ]

        user_content = []

        user_content.append({
            "type": "text",
            "text": self.build_user_prompt(doc_summary)
        })

        if image_urls:
            for url in image_urls:
                user_content.append({
                    "type": "image_url",
                    "image_url": {"url": url, "detail": "high"}
                })

        messages.append({"role": "user", "content": user_content})

        return messages

    def build_messages_for_anthropic(
        self,
        doc_summary: DocumentSummary,
        image_data: Optional[List[dict]] = None
    ) -> List[dict]:
        """Build messages for Anthropic Claude API."""
        content = []

        content.append({
            "type": "text",
            "text": self.build_user_prompt(doc_summary)
        })

        if image_data:
            for img in image_data:
                content.append({
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": img.get("media_type", "image/png"),
                        "data": img["data"]
                    }
                })

        return [{"role": "user", "content": content}]
