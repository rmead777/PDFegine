// Hook for managing a single job's details
import { useState, useCallback, useEffect } from 'react';
import { jobsApi, extractionApi } from '../api';
import type { JobDetail } from '../types';

interface UseJobDetailOptions {
  jobId: string | null;
  autoFetch?: boolean;
}

interface UseJobDetailReturn {
  job: JobDetail | null;
  loading: boolean;
  error: Error | null;
  fetchJob: () => Promise<void>;
  runExtraction: (models?: string[], force?: boolean) => Promise<void>;
  refresh: () => Promise<void>;
}

export function useJobDetail(options: UseJobDetailOptions): UseJobDetailReturn {
  const { jobId, autoFetch = true } = options;

  const [job, setJob] = useState<JobDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  const fetchJob = useCallback(async () => {
    if (!jobId) {
      setJob(null);
      return;
    }

    setLoading(true);
    setError(null);
    try {
      const jobDetail = await jobsApi.get(jobId);
      setJob(jobDetail);
    } catch (err) {
      setError(err instanceof Error ? err : new Error('Failed to fetch job'));
    } finally {
      setLoading(false);
    }
  }, [jobId]);

  const runExtraction = useCallback(async (models?: string[], force?: boolean) => {
    if (!jobId) {
      throw new Error('No job ID provided');
    }

    setLoading(true);
    setError(null);
    try {
      await extractionApi.run(jobId, models, force);
      await fetchJob();
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Failed to run extraction');
      setError(error);
      throw error;
    } finally {
      setLoading(false);
    }
  }, [jobId, fetchJob]);

  useEffect(() => {
    if (autoFetch && jobId) {
      fetchJob();
    }
  }, [autoFetch, jobId, fetchJob]);

  return {
    job,
    loading,
    error,
    fetchJob,
    runExtraction,
    refresh: fetchJob,
  };
}
