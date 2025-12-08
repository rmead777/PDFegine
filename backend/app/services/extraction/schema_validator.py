"""JSON Schema validator for extraction output."""
import json
from typing import Tuple, List, Optional
from jsonschema import validate, ValidationError, Draft7Validator


class SchemaValidator:
    """Validates extraction output against the canonical schema."""

    EXTRACTION_SCHEMA = {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "type": "object",
        "required": ["data", "rationale"],
        "properties": {
            "data": {
                "type": "object",
                "required": ["vendor", "invoice", "lines", "meta"],
                "properties": {
                    "vendor": {
                        "type": "object",
                        "properties": {
                            "name": {"type": ["string", "null"]},
                            "address": {"type": ["string", "null"]},
                            "tax_id": {"type": ["string", "null"]},
                            "phone": {"type": ["string", "null"]},
                            "email": {"type": ["string", "null"]}
                        }
                    },
                    "invoice": {
                        "type": "object",
                        "properties": {
                            "number": {"type": ["string", "null"]},
                            "issue_date": {"type": ["string", "null"]},
                            "due_date": {"type": ["string", "null"]},
                            "currency": {"type": ["string", "null"]},
                            "po_number": {"type": ["string", "null"]},
                            "payment_terms": {"type": ["string", "null"]},
                            "subtotal": {"type": ["number", "null"]},
                            "tax": {"type": ["number", "null"]},
                            "shipping": {"type": ["number", "null"]},
                            "total": {"type": ["number", "null"]}
                        }
                    },
                    "lines": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "required": ["description"],
                            "properties": {
                                "description": {"type": "string"},
                                "quantity": {"type": ["number", "null"]},
                                "unit_price": {"type": ["number", "null"]},
                                "line_total": {"type": ["number", "null"]},
                                "sku": {"type": ["string", "null"]},
                                "uom": {"type": ["string", "null"]}
                            }
                        }
                    },
                    "meta": {
                        "type": "object",
                        "required": ["page_count", "source_filename"],
                        "properties": {
                            "page_count": {"type": "integer"},
                            "source_filename": {"type": "string"}
                        }
                    }
                }
            },
            "rationale": {
                "type": "object",
                "properties": {
                    "fields": {
                        "type": "object",
                        "additionalProperties": {
                            "type": "object",
                            "properties": {
                                "page": {"type": "integer"},
                                "snippet": {"type": "string"},
                                "explanation": {"type": "string"}
                            }
                        }
                    },
                    "line_items": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "index": {"type": "integer"},
                                "page": {"type": "integer"},
                                "snippet": {"type": "string"},
                                "explanation": {"type": "string"}
                            }
                        }
                    }
                }
            }
        }
    }

    def __init__(self):
        self.validator = Draft7Validator(self.EXTRACTION_SCHEMA)

    def validate(self, data: dict) -> Tuple[bool, List[str]]:
        """
        Validate extraction output against schema.

        Returns:
            Tuple of (is_valid, list of error messages)
        """
        errors = list(self.validator.iter_errors(data))
        if not errors:
            return True, []

        error_messages = []
        for error in errors:
            path = ".".join(str(p) for p in error.absolute_path)
            if path:
                error_messages.append(f"{path}: {error.message}")
            else:
                error_messages.append(error.message)

        return False, error_messages

    def parse_and_validate(self, raw_json: str) -> Tuple[Optional[dict], List[str]]:
        """
        Parse JSON string and validate against schema.

        Returns:
            Tuple of (parsed dict or None, list of error messages)
        """
        try:
            raw_json = raw_json.strip()
            if raw_json.startswith("```json"):
                raw_json = raw_json[7:]
            if raw_json.startswith("```"):
                raw_json = raw_json[3:]
            if raw_json.endswith("```"):
                raw_json = raw_json[:-3]
            raw_json = raw_json.strip()

            data = json.loads(raw_json)
        except json.JSONDecodeError as e:
            return None, [f"Invalid JSON: {str(e)}"]

        is_valid, errors = self.validate(data)
        if not is_valid:
            return None, errors

        return data, []

    def get_missing_required_fields(self, data: dict) -> List[str]:
        """Get list of missing required fields from canonical invoice."""
        missing = []
        invoice_data = data.get("data", {}).get("invoice", {})

        required_fields = ["number", "total"]
        for field in required_fields:
            if invoice_data.get(field) is None:
                missing.append(f"invoice.{field}")

        vendor_data = data.get("data", {}).get("vendor", {})
        if vendor_data.get("name") is None:
            missing.append("vendor.name")

        return missing
