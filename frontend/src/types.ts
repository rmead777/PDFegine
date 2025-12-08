// Type definitions for the Invoice Ingestion system

export type JobStatus =
  | 'uploaded'
  | 'processing'
  | 'extracted'
  | 'validated'
  | 'needs_review'
  | 'ready_to_sync'
  | 'synced'
  | 'failed';

export type ReviewStatus = 'not_required' | 'pending' | 'approved' | 'rejected';

export type IssueCode =
  | 'MISSING_REQUIRED_FIELD'
  | 'FAILED_MATH_CHECK'
  | 'VENDOR_UNRESOLVED'
  | 'DUPLICATE_POSSIBLE'
  | 'LOW_CONFIDENCE'
  | 'MODEL_DISAGREEMENT'
  | 'INVALID_DATE'
  | 'INVALID_AMOUNT';

export interface Client {
  id: string;
  name: string;
  quickbooks_type: 'qbo' | 'desktop' | 'none';
  quickbooks_company_id: string | null;
  config_json: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
}

export interface Job {
  id: string;
  client_id: string;
  status: JobStatus;
  source_filename: string;
  page_count: number | null;
  error_code: string | null;
  error_details: string | null;
  created_by_user_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface Document {
  id: string;
  job_id: string;
  storage_path: string;
  mime_type: string;
  is_primary: boolean;
  created_at: string;
}

export interface Page {
  id: string;
  document_id: string;
  page_number: number;
  image_path: string;
  text_raw: string | null;
  created_at: string;
}

export interface ExtractionResult {
  id: string;
  job_id: string;
  model_name: string;
  version: string;
  payload_json: ExtractionPayload;
  tokens_used_prompt: number | null;
  tokens_used_completion: number | null;
  api_latency_ms: number | null;
  created_at: string;
}

export interface ValidationIssue {
  id: string;
  merged_invoice_id: string;
  issue_code: IssueCode;
  field_path: string | null;
  details: string;
  created_at: string;
}

export interface MergedInvoice {
  id: string;
  job_id: string;
  client_id: string;
  vendor_id: string | null;
  canonical_json: CanonicalInvoice;
  field_confidence_json: Record<string, number>;
  has_conflicts: boolean;
  requires_review: boolean;
  review_status: ReviewStatus;
  reviewed_by_user_id: string | null;
  reviewed_at: string | null;
  validation_issues: ValidationIssue[];
  created_at: string;
  updated_at: string;
}

export interface JobDetail extends Job {
  documents: Document[];
  extraction_results: ExtractionResult[];
  merged_invoice: MergedInvoice | null;
}

export interface Vendor {
  id: string;
  client_id: string;
  name: string;
  normalized_name: string;
  quickbooks_vendor_ref_json: Record<string, unknown> | null;
  default_account_ref_json: Record<string, unknown> | null;
  aliases: VendorAlias[];
  created_at: string;
  updated_at: string;
}

export interface VendorAlias {
  id: string;
  vendor_id: string;
  alias_name: string;
  normalized_alias_name: string;
  created_at: string;
}

// Canonical Invoice Types
export interface VendorData {
  name: string | null;
  address: string | null;
  tax_id: string | null;
  phone: string | null;
  email: string | null;
}

export interface InvoiceData {
  number: string | null;
  issue_date: string | null;
  due_date: string | null;
  currency: string | null;
  po_number: string | null;
  payment_terms: string | null;
  subtotal: number | null;
  tax: number | null;
  shipping: number | null;
  total: number | null;
}

export interface LineItem {
  description: string;
  quantity: number | null;
  unit_price: number | null;
  line_total: number | null;
  sku: string | null;
  uom: string | null;
}

export interface InvoiceMeta {
  page_count: number;
  source_filename: string;
}

export interface CanonicalInvoice {
  vendor: VendorData;
  invoice: InvoiceData;
  lines: LineItem[];
  meta: InvoiceMeta;
}

export interface FieldRationale {
  page: number;
  snippet: string;
  explanation: string;
}

export interface LineItemRationale {
  index: number;
  page: number;
  snippet: string;
  explanation: string;
}

export interface ExtractionRationale {
  fields: Record<string, FieldRationale>;
  line_items: LineItemRationale[];
}

export interface ExtractionPayload {
  data: CanonicalInvoice;
  rationale: ExtractionRationale;
}

// API Response Types
export interface JobListResponse {
  items: Job[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface VendorListResponse {
  items: Vendor[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface VendorMatchResponse {
  matched: boolean;
  vendor: Vendor | null;
  confidence: number;
  suggestions: Vendor[];
}

export interface ReviewUpdateRequest {
  approved: boolean;
  canonical_json?: Record<string, unknown>;
  vendor_id?: string;
}

export interface PendingReviewItem {
  id: string;
  job_id: string;
  client_id: string;
  vendor_id: string | null;
  canonical_json: CanonicalInvoice;
  field_confidence_json: Record<string, number>;
  has_conflicts: boolean;
  validation_issues: ValidationIssue[];
  source_filename: string | null;
  created_at: string;
}
