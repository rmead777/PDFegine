// API client for the Invoice Ingestion backend
import type {
  Client,
  Job,
  JobDetail,
  JobListResponse,
  Vendor,
  VendorListResponse,
  VendorMatchResponse,
  MergedInvoice,
  ReviewUpdateRequest,
  PendingReviewItem,
} from './types';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

class ApiError extends Error {
  status: number;
  body: unknown;

  constructor(message: string, status: number, body?: unknown) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.body = body;
  }
}

async function fetchApi<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const url = `${API_BASE_URL}${endpoint}`;
  const headers = {
    'Content-Type': 'application/json',
    ...options.headers,
  };

  const response = await fetch(url, { ...options, headers });

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new ApiError(
      `API Error: ${response.status} ${response.statusText}`,
      response.status,
      body
    );
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json();
}

// Client API
export const clientsApi = {
  list: () => fetchApi<Client[]>('/clients/'),
  get: (id: string) => fetchApi<Client>(`/clients/${id}`),
  create: (data: Partial<Client>) =>
    fetchApi<Client>('/clients/', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  update: (id: string, data: Partial<Client>) =>
    fetchApi<Client>(`/clients/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  delete: (id: string) =>
    fetchApi<void>(`/clients/${id}`, { method: 'DELETE' }),
};

// Jobs API
export const jobsApi = {
  list: (params?: {
    client_id?: string;
    status?: string;
    page?: number;
    page_size?: number;
  }) => {
    const searchParams = new URLSearchParams();
    if (params?.client_id) searchParams.set('client_id', params.client_id);
    if (params?.status) searchParams.set('status_filter', params.status);
    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.page_size) searchParams.set('page_size', params.page_size.toString());
    const query = searchParams.toString();
    return fetchApi<JobListResponse>(`/jobs/${query ? `?${query}` : ''}`);
  },

  get: (id: string) => fetchApi<JobDetail>(`/jobs/${id}`),

  create: async (clientId: string, file: File): Promise<Job> => {
    const formData = new FormData();
    formData.append('client_id', clientId);
    formData.append('file', file);

    const response = await fetch(`${API_BASE_URL}/jobs/`, {
      method: 'POST',
      body: formData,
    });

    if (!response.ok) {
      throw new ApiError('Failed to create job', response.status);
    }

    return response.json();
  },

  process: (id: string) =>
    fetchApi<Job>(`/jobs/${id}/process`, { method: 'POST' }),

  delete: (id: string) =>
    fetchApi<void>(`/jobs/${id}`, { method: 'DELETE' }),

  getPages: (id: string) =>
    fetchApi<Array<{ id: string; page_number: number; image_path: string; text_raw: string | null }>>(
      `/jobs/${id}/pages`
    ),
};

// Vendors API
export const vendorsApi = {
  list: (params?: {
    client_id?: string;
    search?: string;
    page?: number;
    page_size?: number;
  }) => {
    const searchParams = new URLSearchParams();
    if (params?.client_id) searchParams.set('client_id', params.client_id);
    if (params?.search) searchParams.set('search', params.search);
    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.page_size) searchParams.set('page_size', params.page_size.toString());
    const query = searchParams.toString();
    return fetchApi<VendorListResponse>(`/vendors/${query ? `?${query}` : ''}`);
  },

  get: (id: string) => fetchApi<Vendor>(`/vendors/${id}`),

  create: (data: {
    client_id: string;
    name: string;
    aliases?: string[];
    quickbooks_vendor_ref_json?: Record<string, unknown>;
  }) =>
    fetchApi<Vendor>('/vendors/', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  update: (id: string, data: Partial<Vendor>) =>
    fetchApi<Vendor>(`/vendors/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  delete: (id: string) =>
    fetchApi<void>(`/vendors/${id}`, { method: 'DELETE' }),

  match: (vendorName: string, clientId: string) =>
    fetchApi<VendorMatchResponse>('/vendors/match/', {
      method: 'POST',
      body: JSON.stringify({ vendor_name: vendorName, client_id: clientId }),
    }),

  addAlias: (vendorId: string, aliasName: string) =>
    fetchApi<{ id: string; alias_name: string }>(`/vendors/${vendorId}/aliases`, {
      method: 'POST',
      body: JSON.stringify({ alias_name: aliasName }),
    }),
};

// Review API
export const reviewApi = {
  getPending: (params?: { client_id?: string; page?: number; page_size?: number }) => {
    const searchParams = new URLSearchParams();
    if (params?.client_id) searchParams.set('client_id', params.client_id);
    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.page_size) searchParams.set('page_size', params.page_size.toString());
    const query = searchParams.toString();
    return fetchApi<PendingReviewItem[]>(`/review/pending/${query ? `?${query}` : ''}`);
  },

  get: (invoiceId: string) => fetchApi<MergedInvoice>(`/review/${invoiceId}`),

  approve: (invoiceId: string, data: ReviewUpdateRequest) =>
    fetchApi<{ id: string; review_status: string; job_status: string }>(`/review/${invoiceId}/approve`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  updateField: (invoiceId: string, fieldPath: string, value: unknown) =>
    fetchApi<{ status: string; field_path: string }>(`/review/${invoiceId}/field`, {
      method: 'PUT',
      body: JSON.stringify({ field_path: fieldPath, value }),
    }),

  dismissIssue: (invoiceId: string, issueId: string) =>
    fetchApi<{ status: string }>(`/review/${invoiceId}/issues/${issueId}`, {
      method: 'DELETE',
    }),
};

// Extraction API
export const extractionApi = {
  run: (jobId: string, models?: string[], force?: boolean) =>
    fetchApi<{ job_id: string; status: string; results: Array<{ model_name: string; extraction_result_id: string }> }>(
      '/internal/extraction/run/',
      {
        method: 'POST',
        body: JSON.stringify({ job_id: jobId, models, force }),
      }
    ),

  getResults: (jobId: string) =>
    fetchApi<Array<{
      id: string;
      model_name: string;
      payload_json: unknown;
      tokens_used_prompt: number | null;
      tokens_used_completion: number | null;
      api_latency_ms: number | null;
      created_at: string;
    }>>(`/internal/extraction/${jobId}/results`),
};

export { ApiError };
