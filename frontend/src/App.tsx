// Main Application Component
import { useState, useEffect } from 'react';
import { JobUpload } from './components/JobUpload';
import { JobList } from './components/JobList';
import { ReviewPanel } from './components/ReviewPanel';
import { useJobs } from './hooks/useJobs';
import { useReview } from './hooks/useReview';
import { clientsApi } from './api';
import type { Client, Job } from './types';

function App() {
  const [clients, setClients] = useState<Client[]>([]);
  const [selectedClientId, setSelectedClientId] = useState<string>('');
  const [selectedJob, setSelectedJob] = useState<Job | null>(null);
  const [activeTab, setActiveTab] = useState<'jobs' | 'review'>('jobs');
  const [showNewClient, setShowNewClient] = useState(false);
  const [newClientName, setNewClientName] = useState('');
  const [creatingClient, setCreatingClient] = useState(false);

  const {
    jobs,
    loading: jobsLoading,
    createJob,
    processJob,
    deleteJob,
    refresh: refreshJobs,
  } = useJobs({
    clientId: selectedClientId || undefined,
    autoFetch: !!selectedClientId,
  });

  const {
    pendingReviews,
    selectedInvoice,
    loading: reviewLoading,
    selectInvoice,
    approveInvoice,
    rejectInvoice,
    updateField,
    dismissIssue,
    clearSelection,
    refresh: refreshReviews,
  } = useReview({
    clientId: selectedClientId || undefined,
    autoFetch: activeTab === 'review' && !!selectedClientId,
  });

  useEffect(() => {
    const fetchClients = async () => {
      try {
        const data = await clientsApi.list();
        setClients(data);
        if (data.length > 0 && !selectedClientId) {
          setSelectedClientId(data[0].id);
        }
      } catch (err) {
        console.error('Failed to fetch clients:', err);
      }
    };

    fetchClients();
  }, []);

  const handleUpload = async (clientId: string, file: File) => {
    await createJob(clientId, file);
  };

  const handleSelectReview = async (item: { id: string }) => {
    await selectInvoice(item.id);
  };

  const handleApprove = async (data?: { canonical_json?: Record<string, unknown>; vendor_id?: string }) => {
    if (selectedInvoice) {
      await approveInvoice(selectedInvoice.id, data);
    }
  };

  const handleReject = async () => {
    if (selectedInvoice) {
      await rejectInvoice(selectedInvoice.id);
    }
  };

  const handleUpdateField = async (fieldPath: string, value: unknown) => {
    if (selectedInvoice) {
      await updateField(selectedInvoice.id, fieldPath, value);
    }
  };

  const handleDismissIssue = async (issueId: string) => {
    if (selectedInvoice) {
      await dismissIssue(selectedInvoice.id, issueId);
    }
  };

  const handleCreateClient = async () => {
    if (!newClientName.trim()) return;

    setCreatingClient(true);
    try {
      const newClient = await clientsApi.create({ name: newClientName.trim() });
      setClients((prev) => [...prev, newClient]);
      setSelectedClientId(newClient.id);
      setNewClientName('');
      setShowNewClient(false);
    } catch (err) {
      console.error('Failed to create client:', err);
    } finally {
      setCreatingClient(false);
    }
  };

  return (
    <div className="app">
      <header className="app-header">
        <h1>Invoice Ingestion</h1>
        <div className="header-controls">
          <select
            value={selectedClientId}
            onChange={(e) => setSelectedClientId(e.target.value)}
            className="client-selector"
          >
            <option value="">All Clients</option>
            {clients.map((client) => (
              <option key={client.id} value={client.id}>
                {client.name}
              </option>
            ))}
          </select>
          {!showNewClient ? (
            <button
              className="btn-new-client"
              onClick={() => setShowNewClient(true)}
            >
              + New Client
            </button>
          ) : (
            <div className="new-client-form">
              <input
                type="text"
                placeholder="Client name"
                value={newClientName}
                onChange={(e) => setNewClientName(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && handleCreateClient()}
                disabled={creatingClient}
                autoFocus
              />
              <button
                className="btn-create"
                onClick={handleCreateClient}
                disabled={creatingClient || !newClientName.trim()}
              >
                {creatingClient ? 'Creating...' : 'Create'}
              </button>
              <button
                className="btn-cancel"
                onClick={() => {
                  setShowNewClient(false);
                  setNewClientName('');
                }}
                disabled={creatingClient}
              >
                Cancel
              </button>
            </div>
          )}
        </div>
      </header>

      <nav className="app-nav">
        <button
          className={activeTab === 'jobs' ? 'active' : ''}
          onClick={() => setActiveTab('jobs')}
        >
          Jobs ({jobs.length})
        </button>
        <button
          className={activeTab === 'review' ? 'active' : ''}
          onClick={() => setActiveTab('review')}
        >
          Review ({pendingReviews.length})
        </button>
      </nav>

      <main className="app-main">
        {activeTab === 'jobs' && (
          <>
            <JobUpload
              clients={clients}
              onUpload={handleUpload}
              loading={jobsLoading}
            />
            <div className="section-header">
              <h2>Recent Jobs</h2>
              <button className="btn-refresh" onClick={refreshJobs}>
                Refresh
              </button>
            </div>
            <JobList
              jobs={jobs}
              loading={jobsLoading}
              onSelectJob={setSelectedJob}
              onProcessJob={processJob}
              onDeleteJob={deleteJob}
              selectedJobId={selectedJob?.id}
            />
          </>
        )}

        {activeTab === 'review' && (
          <>
            <div className="section-header">
              <h2>Pending Reviews</h2>
              <button className="btn-refresh" onClick={refreshReviews}>
                Refresh
              </button>
            </div>
            <div className="review-list">
              {pendingReviews.length === 0 ? (
                <div className="empty-state">
                  <p>No invoices pending review</p>
                </div>
              ) : (
                pendingReviews.map((item) => (
                  <div
                    key={item.id}
                    className={`review-item ${selectedInvoice?.id === item.id ? 'selected' : ''}`}
                    onClick={() => handleSelectReview(item)}
                  >
                    <div className="review-item-header">
                      <span className="filename">{item.source_filename}</span>
                      <span className="issues-count">
                        {item.validation_issues.length} issue(s)
                      </span>
                    </div>
                    <div className="review-item-details">
                      <span>Vendor: {item.canonical_json.vendor.name || 'Unknown'}</span>
                      <span>Total: ${item.canonical_json.invoice.total?.toFixed(2) || '0.00'}</span>
                    </div>
                  </div>
                ))
              )}
            </div>
          </>
        )}
      </main>

      {selectedInvoice && (
        <ReviewPanel
          invoice={selectedInvoice}
          onApprove={handleApprove}
          onReject={handleReject}
          onUpdateField={handleUpdateField}
          onDismissIssue={handleDismissIssue}
          onClose={clearSelection}
          loading={reviewLoading}
        />
      )}

      <style>{`
        * {
          box-sizing: border-box;
        }

        body {
          margin: 0;
          font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
          background: #f1f5f9;
        }

        .app {
          min-height: 100vh;
        }

        .app-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          padding: 16px 32px;
          background: white;
          border-bottom: 1px solid #e5e7eb;
        }

        .app-header h1 {
          margin: 0;
          font-size: 24px;
          color: #1f2937;
        }

        .header-controls {
          display: flex;
          gap: 12px;
          align-items: center;
        }

        .client-selector {
          padding: 8px 12px;
          border: 1px solid #e5e7eb;
          border-radius: 6px;
          font-size: 14px;
          min-width: 200px;
        }

        .btn-new-client {
          padding: 8px 16px;
          background: #0066cc;
          color: white;
          border: none;
          border-radius: 6px;
          font-size: 14px;
          font-weight: 500;
          cursor: pointer;
          transition: background 0.15s ease;
        }

        .btn-new-client:hover {
          background: #0052a3;
        }

        .new-client-form {
          display: flex;
          gap: 8px;
          align-items: center;
        }

        .new-client-form input {
          padding: 8px 12px;
          border: 1px solid #e5e7eb;
          border-radius: 6px;
          font-size: 14px;
          min-width: 200px;
        }

        .new-client-form input:focus {
          outline: none;
          border-color: #0066cc;
          box-shadow: 0 0 0 3px rgba(0, 102, 204, 0.1);
        }

        .btn-create {
          padding: 8px 16px;
          background: #10b981;
          color: white;
          border: none;
          border-radius: 6px;
          font-size: 14px;
          font-weight: 500;
          cursor: pointer;
          transition: background 0.15s ease;
        }

        .btn-create:hover:not(:disabled) {
          background: #059669;
        }

        .btn-create:disabled {
          background: #9ca3af;
          cursor: not-allowed;
        }

        .btn-cancel {
          padding: 8px 16px;
          background: white;
          color: #6b7280;
          border: 1px solid #e5e7eb;
          border-radius: 6px;
          font-size: 14px;
          cursor: pointer;
          transition: all 0.15s ease;
        }

        .btn-cancel:hover:not(:disabled) {
          background: #f3f4f6;
          border-color: #d1d5db;
        }

        .btn-cancel:disabled {
          cursor: not-allowed;
          opacity: 0.5;
        }

        .app-nav {
          display: flex;
          gap: 0;
          padding: 0 32px;
          background: white;
          border-bottom: 1px solid #e5e7eb;
        }

        .app-nav button {
          padding: 16px 24px;
          border: none;
          background: none;
          font-size: 14px;
          font-weight: 500;
          color: #6b7280;
          cursor: pointer;
          border-bottom: 2px solid transparent;
          transition: all 0.15s ease;
        }

        .app-nav button:hover {
          color: #374151;
        }

        .app-nav button.active {
          color: #0066cc;
          border-bottom-color: #0066cc;
        }

        .app-main {
          max-width: 1200px;
          margin: 0 auto;
          padding: 32px;
        }

        .section-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin: 24px 0 16px;
        }

        .section-header h2 {
          margin: 0;
          font-size: 18px;
          color: #374151;
        }

        .btn-refresh {
          padding: 8px 16px;
          background: white;
          border: 1px solid #e5e7eb;
          border-radius: 6px;
          font-size: 14px;
          cursor: pointer;
          transition: all 0.15s ease;
        }

        .btn-refresh:hover {
          background: #f8fafc;
          border-color: #d1d5db;
        }

        .review-list {
          display: flex;
          flex-direction: column;
          gap: 12px;
        }

        .review-item {
          padding: 16px;
          background: white;
          border: 1px solid #e5e7eb;
          border-radius: 8px;
          cursor: pointer;
          transition: all 0.15s ease;
        }

        .review-item:hover {
          border-color: #0066cc;
          box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        }

        .review-item.selected {
          border-color: #0066cc;
          background: #f0f9ff;
        }

        .review-item-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: 8px;
        }

        .review-item-header .filename {
          font-weight: 500;
        }

        .issues-count {
          font-size: 12px;
          padding: 4px 8px;
          background: #fef3c7;
          color: #92400e;
          border-radius: 4px;
        }

        .review-item-details {
          display: flex;
          gap: 24px;
          font-size: 14px;
          color: #6b7280;
        }

        .empty-state {
          padding: 48px;
          text-align: center;
          background: white;
          border-radius: 8px;
          color: #6b7280;
        }
      `}</style>
    </div>
  );
}

export default App;
