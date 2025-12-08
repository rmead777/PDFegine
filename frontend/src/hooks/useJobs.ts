// Hook for managing jobs
import { useState, useCallback, useEffect } from 'react';
import { jobsApi } from '../api';
import type { Job, JobListResponse } from '../types';

interface UseJobsOptions {
  clientId?: string;
  status?: string;
  page?: number;
  pageSize?: number;
  autoFetch?: boolean;
}

interface UseJobsReturn {
  jobs: Job[];
  total: number;
  page: number;
  pages: number;
  loading: boolean;
  error: Error | null;
  fetchJobs: () => Promise<void>;
  createJob: (clientId: string, file: File) => Promise<Job>;
  processJob: (jobId: string) => Promise<Job>;
  deleteJob: (jobId: string) => Promise<void>;
  refresh: () => Promise<void>;
}

export function useJobs(options: UseJobsOptions = {}): UseJobsReturn {
  const { clientId, status, page = 1, pageSize = 20, autoFetch = true } = options;

  const [jobs, setJobs] = useState<Job[]>([]);
  const [total, setTotal] = useState(0);
  const [pages, setPages] = useState(1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  const fetchJobs = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await jobsApi.list({
        client_id: clientId,
        status,
        page,
        page_size: pageSize,
      });
      setJobs(response.items);
      setTotal(response.total);
      setPages(response.pages);
    } catch (err) {
      setError(err instanceof Error ? err : new Error('Failed to fetch jobs'));
    } finally {
      setLoading(false);
    }
  }, [clientId, status, page, pageSize]);

  const createJob = useCallback(async (clientId: string, file: File) => {
    setLoading(true);
    setError(null);
    try {
      const job = await jobsApi.create(clientId, file);
      await fetchJobs();
      return job;
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Failed to create job');
      setError(error);
      throw error;
    } finally {
      setLoading(false);
    }
  }, [fetchJobs]);

  const processJob = useCallback(async (jobId: string) => {
    setLoading(true);
    setError(null);
    try {
      const job = await jobsApi.process(jobId);
      await fetchJobs();
      return job;
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Failed to process job');
      setError(error);
      throw error;
    } finally {
      setLoading(false);
    }
  }, [fetchJobs]);

  const deleteJob = useCallback(async (jobId: string) => {
    setLoading(true);
    setError(null);
    try {
      await jobsApi.delete(jobId);
      await fetchJobs();
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Failed to delete job');
      setError(error);
      throw error;
    } finally {
      setLoading(false);
    }
  }, [fetchJobs]);

  useEffect(() => {
    if (autoFetch) {
      fetchJobs();
    }
  }, [autoFetch, fetchJobs]);

  return {
    jobs,
    total,
    page,
    pages,
    loading,
    error,
    fetchJobs,
    createJob,
    processJob,
    deleteJob,
    refresh: fetchJobs,
  };
}
