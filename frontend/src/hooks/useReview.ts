// Hook for managing invoice review
import { useState, useCallback, useEffect } from 'react';
import { reviewApi } from '../api';
import type { MergedInvoice, PendingReviewItem, ReviewUpdateRequest, CanonicalInvoice } from '../types';

interface UseReviewOptions {
  clientId?: string;
  autoFetch?: boolean;
}

interface UseReviewReturn {
  pendingReviews: PendingReviewItem[];
  selectedInvoice: MergedInvoice | null;
  loading: boolean;
  error: Error | null;
  fetchPending: () => Promise<void>;
  selectInvoice: (invoiceId: string) => Promise<void>;
  approveInvoice: (invoiceId: string, data?: Partial<ReviewUpdateRequest>) => Promise<void>;
  rejectInvoice: (invoiceId: string) => Promise<void>;
  updateField: (invoiceId: string, fieldPath: string, value: unknown) => Promise<void>;
  dismissIssue: (invoiceId: string, issueId: string) => Promise<void>;
  clearSelection: () => void;
  refresh: () => Promise<void>;
}

export function useReview(options: UseReviewOptions = {}): UseReviewReturn {
  const { clientId, autoFetch = true } = options;

  const [pendingReviews, setPendingReviews] = useState<PendingReviewItem[]>([]);
  const [selectedInvoice, setSelectedInvoice] = useState<MergedInvoice | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  const fetchPending = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const reviews = await reviewApi.getPending({ client_id: clientId });
      setPendingReviews(reviews);
    } catch (err) {
      setError(err instanceof Error ? err : new Error('Failed to fetch pending reviews'));
    } finally {
      setLoading(false);
    }
  }, [clientId]);

  const selectInvoice = useCallback(async (invoiceId: string) => {
    setLoading(true);
    setError(null);
    try {
      const invoice = await reviewApi.get(invoiceId);
      setSelectedInvoice(invoice);
    } catch (err) {
      setError(err instanceof Error ? err : new Error('Failed to fetch invoice'));
    } finally {
      setLoading(false);
    }
  }, []);

  const approveInvoice = useCallback(async (
    invoiceId: string,
    data?: Partial<ReviewUpdateRequest>
  ) => {
    setLoading(true);
    setError(null);
    try {
      await reviewApi.approve(invoiceId, {
        approved: true,
        ...data,
      });
      await fetchPending();
      setSelectedInvoice(null);
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Failed to approve invoice');
      setError(error);
      throw error;
    } finally {
      setLoading(false);
    }
  }, [fetchPending]);

  const rejectInvoice = useCallback(async (invoiceId: string) => {
    setLoading(true);
    setError(null);
    try {
      await reviewApi.approve(invoiceId, { approved: false });
      await fetchPending();
      setSelectedInvoice(null);
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Failed to reject invoice');
      setError(error);
      throw error;
    } finally {
      setLoading(false);
    }
  }, [fetchPending]);

  const updateField = useCallback(async (
    invoiceId: string,
    fieldPath: string,
    value: unknown
  ) => {
    setLoading(true);
    setError(null);
    try {
      await reviewApi.updateField(invoiceId, fieldPath, value);
      if (selectedInvoice?.id === invoiceId) {
        const updated = await reviewApi.get(invoiceId);
        setSelectedInvoice(updated);
      }
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Failed to update field');
      setError(error);
      throw error;
    } finally {
      setLoading(false);
    }
  }, [selectedInvoice]);

  const dismissIssue = useCallback(async (invoiceId: string, issueId: string) => {
    setLoading(true);
    setError(null);
    try {
      await reviewApi.dismissIssue(invoiceId, issueId);
      if (selectedInvoice?.id === invoiceId) {
        const updated = await reviewApi.get(invoiceId);
        setSelectedInvoice(updated);
      }
      await fetchPending();
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Failed to dismiss issue');
      setError(error);
      throw error;
    } finally {
      setLoading(false);
    }
  }, [selectedInvoice, fetchPending]);

  const clearSelection = useCallback(() => {
    setSelectedInvoice(null);
  }, []);

  useEffect(() => {
    if (autoFetch) {
      fetchPending();
    }
  }, [autoFetch, fetchPending]);

  return {
    pendingReviews,
    selectedInvoice,
    loading,
    error,
    fetchPending,
    selectInvoice,
    approveInvoice,
    rejectInvoice,
    updateField,
    dismissIssue,
    clearSelection,
    refresh: fetchPending,
  };
}
