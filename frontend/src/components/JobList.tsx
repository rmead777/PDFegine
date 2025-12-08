// Job List Component
import type { Job, JobStatus } from '../types';

interface JobListProps {
  jobs: Job[];
  loading?: boolean;
  onSelectJob?: (job: Job) => void;
  onProcessJob?: (jobId: string) => void;
  onDeleteJob?: (jobId: string) => void;
  selectedJobId?: string;
}

const statusColors: Record<JobStatus, string> = {
  uploaded: '#6b7280',
  processing: '#3b82f6',
  extracted: '#8b5cf6',
  validated: '#10b981',
  needs_review: '#f59e0b',
  ready_to_sync: '#06b6d4',
  synced: '#22c55e',
  failed: '#ef4444',
};

const statusLabels: Record<JobStatus, string> = {
  uploaded: 'Uploaded',
  processing: 'Processing',
  extracted: 'Extracted',
  validated: 'Validated',
  needs_review: 'Needs Review',
  ready_to_sync: 'Ready to Sync',
  synced: 'Synced',
  failed: 'Failed',
};

export function JobList({
  jobs,
  loading = false,
  onSelectJob,
  onProcessJob,
  onDeleteJob,
  selectedJobId,
}: JobListProps) {
  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString();
  };

  if (loading && jobs.length === 0) {
    return (
      <div className="job-list-loading">
        <span className="spinner"></span>
        <p>Loading jobs...</p>
      </div>
    );
  }

  if (jobs.length === 0) {
    return (
      <div className="job-list-empty">
        <p>No jobs found</p>
        <p className="hint">Upload an invoice to get started</p>
      </div>
    );
  }

  return (
    <div className="job-list">
      <table>
        <thead>
          <tr>
            <th>Filename</th>
            <th>Status</th>
            <th>Pages</th>
            <th>Created</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {jobs.map((job) => (
            <tr
              key={job.id}
              className={selectedJobId === job.id ? 'selected' : ''}
              onClick={() => onSelectJob?.(job)}
            >
              <td className="filename">
                <span title={job.source_filename}>
                  {job.source_filename.length > 40
                    ? `${job.source_filename.slice(0, 40)}...`
                    : job.source_filename}
                </span>
              </td>
              <td>
                <span
                  className="status-badge"
                  style={{ backgroundColor: statusColors[job.status] }}
                >
                  {statusLabels[job.status]}
                </span>
              </td>
              <td>{job.page_count || '-'}</td>
              <td className="date">{formatDate(job.created_at)}</td>
              <td className="actions">
                {job.status === 'uploaded' && onProcessJob && (
                  <button
                    className="btn-process"
                    onClick={(e) => {
                      e.stopPropagation();
                      onProcessJob(job.id);
                    }}
                  >
                    Process
                  </button>
                )}
                {onDeleteJob && (
                  <button
                    className="btn-delete"
                    onClick={(e) => {
                      e.stopPropagation();
                      if (confirm('Delete this job?')) {
                        onDeleteJob(job.id);
                      }
                    }}
                  >
                    Delete
                  </button>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      <style>{`
        .job-list {
          background: #fff;
          border-radius: 8px;
          overflow: hidden;
          box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }

        .job-list table {
          width: 100%;
          border-collapse: collapse;
        }

        .job-list th,
        .job-list td {
          padding: 12px 16px;
          text-align: left;
          border-bottom: 1px solid #eee;
        }

        .job-list th {
          background: #f8fafc;
          font-weight: 600;
          color: #374151;
          font-size: 13px;
          text-transform: uppercase;
        }

        .job-list tr {
          cursor: pointer;
          transition: background 0.15s ease;
        }

        .job-list tr:hover {
          background: #f8fafc;
        }

        .job-list tr.selected {
          background: #e0f2fe;
        }

        .filename {
          font-family: monospace;
          font-size: 13px;
        }

        .status-badge {
          display: inline-block;
          padding: 4px 8px;
          border-radius: 4px;
          color: white;
          font-size: 12px;
          font-weight: 500;
        }

        .date {
          font-size: 13px;
          color: #666;
        }

        .actions {
          display: flex;
          gap: 8px;
        }

        .btn-process,
        .btn-delete {
          padding: 4px 12px;
          border: none;
          border-radius: 4px;
          font-size: 12px;
          cursor: pointer;
          transition: all 0.15s ease;
        }

        .btn-process {
          background: #0066cc;
          color: white;
        }

        .btn-process:hover {
          background: #0052a3;
        }

        .btn-delete {
          background: #fee;
          color: #c00;
        }

        .btn-delete:hover {
          background: #fcc;
        }

        .job-list-loading,
        .job-list-empty {
          padding: 48px;
          text-align: center;
          color: #666;
        }

        .job-list-loading .spinner {
          width: 32px;
          height: 32px;
          border: 3px solid #eee;
          border-top-color: #0066cc;
          border-radius: 50%;
          animation: spin 1s linear infinite;
          margin: 0 auto 16px;
        }

        @keyframes spin {
          to { transform: rotate(360deg); }
        }

        .hint {
          font-size: 14px;
          color: #888;
          margin-top: 8px;
        }
      `}</style>
    </div>
  );
}
