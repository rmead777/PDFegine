// Job Upload Component
import { useState, useRef, useCallback } from 'react';
import type { Client } from '../types';

interface JobUploadProps {
  clients: Client[];
  onUpload: (clientId: string, file: File) => Promise<void>;
  loading?: boolean;
}

export function JobUpload({ clients, onUpload, loading = false }: JobUploadProps) {
  const [selectedClient, setSelectedClient] = useState<string>('');
  const [dragActive, setDragActive] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [uploadSuccess, setUploadSuccess] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleDrag = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  }, []);

  const handleDrop = useCallback(async (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    setUploadError(null);
    setUploadSuccess(null);

    if (!selectedClient) {
      setUploadError('Please select a client first');
      return;
    }

    const files = e.dataTransfer.files;
    if (files && files.length > 0) {
      const file = files[0];
      if (file.type === 'application/pdf' || file.type.startsWith('image/')) {
        try {
          await onUpload(selectedClient, file);
          setUploadSuccess(`Successfully uploaded "${file.name}"`);
          // Clear success message after 5 seconds
          setTimeout(() => setUploadSuccess(null), 5000);
        } catch (err) {
          setUploadError(err instanceof Error ? err.message : 'Upload failed');
        }
      } else {
        setUploadError('Please upload a PDF or image file');
      }
    }
  }, [selectedClient, onUpload]);

  const handleFileSelect = useCallback(async (e: React.ChangeEvent<HTMLInputElement>) => {
    setUploadError(null);
    setUploadSuccess(null);

    if (!selectedClient) {
      setUploadError('Please select a client first');
      return;
    }

    const files = e.target.files;
    if (files && files.length > 0) {
      const file = files[0];
      try {
        await onUpload(selectedClient, file);
        setUploadSuccess(`Successfully uploaded "${file.name}"`);
        // Clear success message after 5 seconds
        setTimeout(() => setUploadSuccess(null), 5000);
        // Reset file input
        e.target.value = '';
      } catch (err) {
        setUploadError(err instanceof Error ? err.message : 'Upload failed');
      }
    }
  }, [selectedClient, onUpload]);

  const handleButtonClick = () => {
    fileInputRef.current?.click();
  };

  return (
    <div className="job-upload">
      <div className="upload-header">
        <h3>Upload Invoice</h3>
        <select
          value={selectedClient}
          onChange={(e) => setSelectedClient(e.target.value)}
          className="client-select"
        >
          <option value="">Select Client...</option>
          {clients.map((client) => (
            <option key={client.id} value={client.id}>
              {client.name}
            </option>
          ))}
        </select>
      </div>

      <div
        className={`drop-zone ${dragActive ? 'active' : ''} ${loading ? 'loading' : ''}`}
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
        onClick={handleButtonClick}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,image/*"
          onChange={handleFileSelect}
          style={{ display: 'none' }}
        />

        {loading ? (
          <div className="upload-loading">
            <span className="spinner"></span>
            <p>Uploading...</p>
          </div>
        ) : (
          <>
            <div className="upload-icon">=�</div>
            <p>Drag and drop an invoice here</p>
            <p className="upload-hint">or click to browse</p>
            <p className="upload-formats">Supported: PDF, PNG, JPG</p>
          </>
        )}
      </div>

      {uploadSuccess && (
        <div className="upload-success">
          {uploadSuccess}
        </div>
      )}

      {uploadError && (
        <div className="upload-error">
          {uploadError}
        </div>
      )}

      <style>{`
        .job-upload {
          background: #fff;
          border-radius: 8px;
          padding: 24px;
          box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }

        .upload-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: 16px;
        }

        .upload-header h3 {
          margin: 0;
          font-size: 18px;
          color: #333;
        }

        .client-select {
          padding: 8px 12px;
          border: 1px solid #ddd;
          border-radius: 4px;
          font-size: 14px;
          min-width: 200px;
        }

        .drop-zone {
          border: 2px dashed #ccc;
          border-radius: 8px;
          padding: 48px 24px;
          text-align: center;
          cursor: pointer;
          transition: all 0.2s ease;
        }

        .drop-zone:hover {
          border-color: #0066cc;
          background: #f8fafc;
        }

        .drop-zone.active {
          border-color: #0066cc;
          background: #e8f4fc;
        }

        .drop-zone.loading {
          pointer-events: none;
          opacity: 0.7;
        }

        .upload-icon {
          font-size: 48px;
          margin-bottom: 16px;
        }

        .drop-zone p {
          margin: 8px 0;
          color: #666;
        }

        .upload-hint {
          font-size: 14px;
          color: #888;
        }

        .upload-formats {
          font-size: 12px;
          color: #999;
          margin-top: 16px;
        }

        .upload-loading {
          display: flex;
          flex-direction: column;
          align-items: center;
          gap: 12px;
        }

        .spinner {
          width: 32px;
          height: 32px;
          border: 3px solid #eee;
          border-top-color: #0066cc;
          border-radius: 50%;
          animation: spin 1s linear infinite;
        }

        @keyframes spin {
          to { transform: rotate(360deg); }
        }

        .upload-success {
          margin-top: 16px;
          padding: 12px;
          background: #ecfdf5;
          border: 1px solid #a7f3d0;
          border-radius: 4px;
          color: #047857;
          font-size: 14px;
          display: flex;
          align-items: center;
          gap: 8px;
        }

        .upload-success::before {
          content: "\\2713";
          font-weight: bold;
        }

        .upload-error {
          margin-top: 16px;
          padding: 12px;
          background: #fee;
          border: 1px solid #fcc;
          border-radius: 4px;
          color: #c00;
          font-size: 14px;
        }
      `}</style>
    </div>
  );
}
