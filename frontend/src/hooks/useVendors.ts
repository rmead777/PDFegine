// Hook for managing vendors
import { useState, useCallback, useEffect } from 'react';
import { vendorsApi } from '../api';
import type { Vendor, VendorListResponse, VendorMatchResponse } from '../types';

interface UseVendorsOptions {
  clientId?: string;
  search?: string;
  page?: number;
  pageSize?: number;
  autoFetch?: boolean;
}

interface UseVendorsReturn {
  vendors: Vendor[];
  total: number;
  page: number;
  pages: number;
  loading: boolean;
  error: Error | null;
  fetchVendors: () => Promise<void>;
  createVendor: (data: {
    client_id: string;
    name: string;
    aliases?: string[];
  }) => Promise<Vendor>;
  updateVendor: (id: string, data: Partial<Vendor>) => Promise<Vendor>;
  deleteVendor: (id: string) => Promise<void>;
  matchVendor: (vendorName: string, clientId: string) => Promise<VendorMatchResponse>;
  addAlias: (vendorId: string, aliasName: string) => Promise<void>;
  refresh: () => Promise<void>;
}

export function useVendors(options: UseVendorsOptions = {}): UseVendorsReturn {
  const { clientId, search, page = 1, pageSize = 20, autoFetch = true } = options;

  const [vendors, setVendors] = useState<Vendor[]>([]);
  const [total, setTotal] = useState(0);
  const [pages, setPages] = useState(1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  const fetchVendors = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await vendorsApi.list({
        client_id: clientId,
        search,
        page,
        page_size: pageSize,
      });
      setVendors(response.items);
      setTotal(response.total);
      setPages(response.pages);
    } catch (err) {
      setError(err instanceof Error ? err : new Error('Failed to fetch vendors'));
    } finally {
      setLoading(false);
    }
  }, [clientId, search, page, pageSize]);

  const createVendor = useCallback(async (data: {
    client_id: string;
    name: string;
    aliases?: string[];
  }) => {
    setLoading(true);
    setError(null);
    try {
      const vendor = await vendorsApi.create(data);
      await fetchVendors();
      return vendor;
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Failed to create vendor');
      setError(error);
      throw error;
    } finally {
      setLoading(false);
    }
  }, [fetchVendors]);

  const updateVendor = useCallback(async (id: string, data: Partial<Vendor>) => {
    setLoading(true);
    setError(null);
    try {
      const vendor = await vendorsApi.update(id, data);
      await fetchVendors();
      return vendor;
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Failed to update vendor');
      setError(error);
      throw error;
    } finally {
      setLoading(false);
    }
  }, [fetchVendors]);

  const deleteVendor = useCallback(async (id: string) => {
    setLoading(true);
    setError(null);
    try {
      await vendorsApi.delete(id);
      await fetchVendors();
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Failed to delete vendor');
      setError(error);
      throw error;
    } finally {
      setLoading(false);
    }
  }, [fetchVendors]);

  const matchVendor = useCallback(async (vendorName: string, clientId: string) => {
    setLoading(true);
    setError(null);
    try {
      return await vendorsApi.match(vendorName, clientId);
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Failed to match vendor');
      setError(error);
      throw error;
    } finally {
      setLoading(false);
    }
  }, []);

  const addAlias = useCallback(async (vendorId: string, aliasName: string) => {
    setLoading(true);
    setError(null);
    try {
      await vendorsApi.addAlias(vendorId, aliasName);
      await fetchVendors();
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Failed to add alias');
      setError(error);
      throw error;
    } finally {
      setLoading(false);
    }
  }, [fetchVendors]);

  useEffect(() => {
    if (autoFetch) {
      fetchVendors();
    }
  }, [autoFetch, fetchVendors]);

  return {
    vendors,
    total,
    page,
    pages,
    loading,
    error,
    fetchVendors,
    createVendor,
    updateVendor,
    deleteVendor,
    matchVendor,
    addAlias,
    refresh: fetchVendors,
  };
}
