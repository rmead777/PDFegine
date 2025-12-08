1. Entity and data model

Think of the system as a small accounting-flavored SaaS:

Multi tenant (per client / portfolio company).

Jobs flow through states.

Each job has documents, extractions, a merged invoice, and an optional QuickBooks sync record.

Below is an ER-style description plus table-level detail.

1.1. Core entities and relationships

High level:

Client has many Users, Jobs, Vendors, Settings.

Job belongs to one Client, has one or more Documents and Pages, many ExtractionResults, one MergedInvoice, one or more ValidationIssues, optional SyncRecord.

Vendor is canonical per Client, linked to multiple Invoices and QuickBooks refs.

MergedInvoice is your canonical invoice record, ready to either sync or go to review.

Text ER diagram:

Client 1 - N User

Client 1 - N Job

Job 1 - N Document

Document 1 - N Page

Job 1 - N ExtractionResult

Job 1 - 1 MergedInvoice

MergedInvoice 1 - N ValidationIssue

MergedInvoice 1 - 0..1 SyncRecord

Client 1 - N Vendor

Vendor 1 - N VendorAlias

Vendor 1 - N MergedInvoice

You can treat MergedInvoice as both "draft invoice" and "final invoice", with a status inside it.

1.2. Tables

I will give you names, fields, and relationships. Types are generic SQL. Adjust for Postgres or whatever.

1.2.1. clients

Purpose: Tenant boundary. Represents a company like Incoa, Sharp, etc.

Fields:

id (UUID, PK)

name (text, unique)

quickbooks_type (enum: qbo, desktop, none)

quickbooks_company_id (text, nullable)

config_json (jsonb) - holds per client settings, like default accounts.

created_at (timestamp)

updated_at (timestamp)

1.2.2. users

Purpose: Human users with access control.

Fields:

id (UUID, PK)

client_id (UUID, FK -> clients.id)

email (text, unique within system)

name (text)

role (enum: admin, reviewer, viewer)

created_at

updated_at

1.2.3. jobs

Purpose: One ingestion run for one invoice document set.

Fields:

id (UUID, PK)

client_id (UUID, FK -> clients.id)

status (enum: uploaded, processing, extracted, validated, needs_review, ready_to_sync, synced, failed)

source_filename (text)

page_count (int)

error_code (text, nullable)

error_details (text, nullable)

created_by_user_id (UUID, FK -> users.id, nullable)

created_at

updated_at

Indexes:

(client_id, status) for dashboard filters.

1.2.4. documents

Purpose: Physical documents per job. Often 1 per job, but design for more.

Fields:

id (UUID, PK)

job_id (UUID, FK -> jobs.id)

storage_path (text) - S3 URL or similar.

mime_type (text)

is_primary (boolean)

created_at

updated_at

1.2.5. pages

Purpose: Page level metadata and references to rendered images and raw text.

Fields:

id (UUID, PK)

document_id (UUID, FK -> documents.id)

page_number (int)

image_path (text) - rendered PNG/JPEG.

text_raw (text, nullable) - extracted via PDF text tools.

layout_json (jsonb, nullable) - tokens with coordinates, etc.

created_at

updated_at

1.2.6. extraction_results

Purpose: Raw outputs from each model per job.

Fields:

id (UUID, PK)

job_id (UUID, FK -> jobs.id)

model_name (text) - e.g. gpt-5.1-vision, claude-3.7-sonnet-vision.

version (text) - to track prompt version, model revision.

payload_json (jsonb) - full response containing data and rationale.

tokens_used_prompt (int, nullable)

tokens_used_completion (int, nullable)

api_latency_ms (int, nullable)

created_at

Uniqueness:

Enforce (job_id, model_name) unique to avoid duplicates.

1.2.7. merged_invoices

Purpose: Canonical "merged" invoice for a job, after reconciliation.

Fields:

id (UUID, PK)

job_id (UUID, FK -> jobs.id, unique)

client_id (UUID, FK -> clients.id)

vendor_id (UUID, FK -> vendors.id, nullable)

canonical_json (jsonb) - full canonical invoice object.

field_confidence_json (jsonb) - map of "field_path" -> confidence float.

has_conflicts (boolean)

requires_review (boolean)

review_status (enum: not_required, pending, approved, rejected)

reviewed_by_user_id (UUID, FK -> users.id, nullable)

reviewed_at (timestamp, nullable)

created_at

updated_at

1.2.8. validation_issues

Purpose: Record why a merged invoice was not auto approved.

Fields:

id (UUID, PK)

merged_invoice_id (UUID, FK -> merged_invoices.id)

issue_code (text) - e.g. MISSING_REQUIRED_FIELD, FAILED_MATH_CHECK, VENDOR_UNRESOLVED, DUPLICATE_POSSIBLE.

field_path (text, nullable) - e.g. invoice.due_date or lines[0].line_total.

details (text)

created_at

1.2.9. sync_records

Purpose: Track pushes into QuickBooks (or similar).

Fields:

id (UUID, PK)

merged_invoice_id (UUID, FK -> merged_invoices.id, unique)

client_id (UUID, FK -> clients.id)

target_system (enum: quickbooks_online, quickbooks_desktop)

status (enum: pending, success, failed)

request_payload_json (jsonb)

response_payload_json (jsonb, nullable)

target_txn_id (text, nullable)

error_message (text, nullable)

created_at

updated_at

1.2.10. vendors

Purpose: Canonical vendors per client.

Fields:

id (UUID, PK)

client_id (UUID, FK -> clients.id)

name (text)

normalized_name (text) - for case-insensitive matching.

quickbooks_vendor_ref_json (jsonb, nullable) - e.g. { "value": "123", "name": "Novolex-Hilex Polymers" }.

default_account_ref_json (jsonb, nullable) - default expense account.

created_at

updated_at

1.2.11. vendor_aliases

Purpose: Map invoice vendor names to canonical vendors.

Fields:

id (UUID, PK)

vendor_id (UUID, FK -> vendors.id)

alias_name (text) - e.g. "Novolex Hilex", "NOVOLEX-HILEX POLYMERS LLC".

normalized_alias_name (text)

created_at

You can use this to auto attach vendor_id to new invoices when the name matches.

1.2.12. client_settings

If you prefer not to put config in clients.config_json, have a separate settings table.

Fields:

id (UUID, PK)

client_id (UUID, FK -> clients.id, unique)

settings_json (jsonb)

created_at

updated_at

Typical fields inside settings_json:

currency default

default GL accounts

thresholds for auto approval (confidence, etc.)

duplicate detection lookback windows.

That covers the data model.

Next, the thing that actually reads invoices.

2. Dual Model Extraction Service - Developer Spec

This is the core "brains" you can modularize.

Goal: Given a job_id, load pages, call two vision models, and store extraction_results for both models in a consistent JSON schema.

2.1. Service responsibilities

This service:

Accepts extraction jobs for a job_id.

Reads pages and document summary from DB / storage.

Calls Model A and Model B with consistent prompts.

Normalizes responses into a unified JSON structure.

Writes to extraction_results.

Returns success / failure.

It does not:

Perform reconciliation.

Perform validation or QuickBooks mapping.

Talk to QuickBooks.

You can deploy this as a separate microservice or as a module inside a monolith.

2.2. Internal API

Assume a REST style internal interface.

Endpoint: POST /internal/extraction/run

Description: Run dual model extraction for a job.

Request body:

{
  "job_id": "b0f9c52c-4cde-4b4f-9d5b-5c0e1c77e890",
  "models": [
    "gpt-5.1-vision",
    "claude-3.7-sonnet-vision"
  ],
  "force": false
}


force = true re-runs extraction even if results already exist.

Response body (success):

{
  "job_id": "b0f9c52c-4cde-4b4f-9d5b-5c0e1c77e890",
  "status": "ok",
  "results": [
    { "model_name": "gpt-5.1-vision", "extraction_result_id": "..." },
    { "model_name": "claude-3.7-sonnet-vision", "extraction_result_id": "..." }
  ]
}


Response body (failure):

{
  "job_id": "b0f9c52c-4cde-4b4f-9d5b-5c0e1c77e890",
  "status": "error",
  "error_code": "MODEL_TIMEOUT",
  "error_message": "Claude did not respond in time"
}


Orchestrator then updates jobs.status accordingly.

2.3. Input object passed to the models

Inside the service, you construct a DocumentSummary object.

Example TypeScript type:

type TokenBox = {
  text: string;
  x: number;
  y: number;
  width: number;
  height: number;
};

type PageSummary = {
  page_number: number;
  image_url: string;
  text_raw?: string;
  tokens?: TokenBox[];
};

type DocumentSummary = {
  job_id: string;
  client_id: string;
  pages: PageSummary[];
  source_filename: string;
};


This is not stored as a table, just constructed from pages and documents.

2.4. Canonical extraction JSON schema

This is what each model should return.

Top level:

{
  "data": { ...canonicalInvoice... },
  "rationale": {
    "fields": {
      "invoice.number": {
        "page": 1,
        "snippet": "Invoice # NOV-0071",
        "explanation": "Found top right corner next to 'Invoice #' label"
      },
      "invoice.issue_date": {
        "page": 1,
        "snippet": "Invoice Date: 11/10/2025",
        "explanation": "Parsed as ISO date 2025-11-10"
      }
    },
    "line_items": [
      {
        "index": 0,
        "page": 1,
        "snippet": "InCal 3T FG    20.0    250.00    5,000.00",
        "explanation": "Row 1 in line item table"
      }
    ]
  }
}


Canonical invoice structure to enforce:

{
  "vendor": {
    "name": "Novolex-Hilex Polymers",
    "address": "123 Main St, City, ST 12345",
    "tax_id": null,
    "phone": null,
    "email": null
  },
  "invoice": {
    "number": "NOV-0071",
    "issue_date": "2025-11-10",
    "due_date": "2025-12-10",
    "currency": "USD",
    "po_number": null,
    "payment_terms": "Net 30",
    "subtotal": 5000.0,
    "tax": 491.2,
    "shipping": 0.0,
    "total": 5491.2
  },
  "lines": [
    {
      "description": "InCal 3T FG calcium carbonate",
      "quantity": 20.0,
      "unit_price": 250.0,
      "line_total": 5000.0,
      "sku": null,
      "uom": null
    }
  ],
  "meta": {
    "page_count": 1,
    "source_filename": "NOV-0071.pdf"
  }
}


You can define this as JSON Schema if you want strict validation, but as long as the models output this exact shape consistently, you are in good shape.

2.5. Concrete prompt template

You will have one template, then adapt it slightly per model.

System style prompt (for GPT-5 Vision):

You are an expert invoice extraction engine for accounting automation.
You receive images and text of an invoice in any layout or format.
Your job is to extract the key invoice fields into a strict JSON structure that matches the provided schema.

Rules:

Only output valid JSON, with no additional commentary.

If a field is not present, set it to null.

Do not invent values that are not clearly present.

Dates must be converted to ISO format YYYY-MM-DD.

Numbers must be plain numbers (no currency symbols or commas).

If you are uncertain about a field, leave it null and explain why in the rationale.

Use the "rationale" object to explain where you found each field in the invoice.

User prompt content structure:

High level instructions.

Schema definition.

Document summary.

Example user prompt (abridged):

Extract invoice data from the following document into the JSON schema below.

JSON schema:

{
  "data": {
    "vendor": {
      "name": string or null,
      "address": string or null,
      "tax_id": string or null,
      "phone": string or null,
      "email": string or null
    },
    "invoice": {
      "number": string or null,
      "issue_date": string (YYYY-MM-DD) or null,
      "due_date": string (YYYY-MM-DD) or null,
      "currency": string or null,
      "po_number": string or null,
      "payment_terms": string or null,
      "subtotal": number or null,
      "tax": number or null,
      "shipping": number or null,
      "total": number or null
    },
    "lines": [
      {
        "description": string,
        "quantity": number or null,
        "unit_price": number or null,
        "line_total": number or null,
        "sku": string or null,
        "uom": string or null
      }
    ],
    "meta": {
      "page_count": integer,
      "source_filename": string
    }
  },
  "rationale": {
    "fields": {
      "<field_path>": {
        "page": integer,
        "snippet": string,
        "explanation": string
      }
    },
    "line_items": [
      {
        "index": integer,
        "page": integer,
        "snippet": string,
        "explanation": string
      }
    ]
  }
}

Document:

Source filename: {{source_filename}}
Page count: {{page_count}}

For each page, you will receive text and a description of its content:

{{for each page}}
Page {{page_number}} text:
"""{{text_raw}}"""
{{end}}

Now output only the JSON.


For GPT Vision, you also attach images via the API alongside this text.

Claude or Gemini equivalent will get the same text plus the images in their own formats.

2.6. Model adapter pattern

Implement a class per model.

Example in pseudocode:

class ExtractionModelAdapter:
    def extract(self, doc_summary: DocumentSummary) -> dict:
        raise NotImplementedError

class OpenAIAdapter(ExtractionModelAdapter):
    def __init__(self, model_name: str, api_key: str):
        self.model_name = model_name

    def extract(self, doc_summary: DocumentSummary) -> dict:
        prompt = build_prompt(doc_summary)
        images = [page.image_url for page in doc_summary.pages]
        response = call_openai_vision(self.model_name, prompt, images)
        json_payload = parse_and_validate_json(response)
        return json_payload

class AnthropicAdapter(ExtractionModelAdapter):
    ...


The Dual Model Extraction Service uses something like:

adapters = {
    "gpt-5.1-vision": OpenAIAdapter(...),
    "claude-3.7-sonnet-vision": AnthropicAdapter(...)
}

def run_dual_extraction(job_id: str, model_names: list[str]):
    doc_summary = load_document_summary(job_id)
    results = []
    for name in model_names:
        adapter = adapters[name]
        payload = adapter.extract(doc_summary)
        result_id = persist_extraction_result(job_id, name, payload)
        results.append((name, result_id))
    return results

2.7. Error handling and resilience

You want explicit error classes:

MODEL_TIMEOUT

MODEL_RATE_LIMIT

MODEL_INVALID_JSON

MODEL_PARTIAL_OUTPUT

Strategies:

Automatic retry with backoff for timeouts and rate limits.

If JSON is invalid:

Attempt a second pass where you ask the model: "Here is what you returned, please correct to valid JSON only."

If both models fail, job status goes to failed with error_code and details.

If one model succeeds and the other fails, still persist the success and mark in the job that only one extraction is available. Reconciliation layer can handle "single model extraction" as a degraded mode, or queue for re-run.