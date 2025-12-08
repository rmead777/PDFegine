// Vendor Matcher Component
import { useState, useEffect } from 'react';
import { vendorsApi } from '../api';
import type { Vendor, VendorMatchResponse } from '../types';

interface VendorMatcherProps {
  vendorName: string;
  clientId: string;
  onSelect: (vendorId: string) => void;
  onClose: () => void;
}

export function VendorMatcher({
  vendorName,
  clientId,
  onSelect,
  onClose,
}: VendorMatcherProps) {
  const [matchResult, setMatchResult] = useState<VendorMatchResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [newVendorName, setNewVendorName] = useState(vendorName);

  useEffect(() => {
    const fetchMatch = async () => {
      setLoading(true);
      try {
        const result = await vendorsApi.match(vendorName, clientId);
        setMatchResult(result);
      } catch (err) {
        console.error('Failed to match vendor:', err);
      } finally {
        setLoading(false);
      }
    };

    fetchMatch();
  }, [vendorName, clientId]);

  const handleCreateVendor = async () => {
    setCreating(true);
    try {
      const vendor = await vendorsApi.create({
        client_id: clientId,
        name: newVendorName,
        aliases: newVendorName !== vendorName ? [vendorName] : [],
      });
      onSelect(vendor.id);
    } catch (err) {
      console.error('Failed to create vendor:', err);
    } finally {
      setCreating(false);
    }
  };

  return (
    <div className="vendor-matcher-overlay">
      <div className="vendor-matcher">
        <div className="matcher-header">
          <h3>Match Vendor</h3>
          <button className="btn-close" onClick={onClose}>x</button>
        </div>

        <div className="matcher-content">
          <div className="search-name">
            <label>Invoice Vendor Name</label>
            <div className="vendor-name">{vendorName}</div>
          </div>

          {loading ? (
            <div className="loading">
              <span className="spinner"></span>
              <p>Finding matches...</p>
            </div>
          ) : matchResult?.matched ? (
            <div className="match-found">
              <div className="match-badge">Match Found</div>
              <div className="match-card" onClick={() => onSelect(matchResult.vendor!.id)}>
                <div className="match-name">{matchResult.vendor!.name}</div>
                <div className="match-confidence">
                  {Math.round(matchResult.confidence * 100)}% confidence
                </div>
              </div>
            </div>
          ) : (
            <>
              {matchResult?.suggestions && matchResult.suggestions.length > 0 && (
                <div className="suggestions">
                  <label>Possible Matches</label>
                  {matchResult.suggestions.map((vendor) => (
                    <div
                      key={vendor.id}
                      className="suggestion-card"
                      onClick={() => onSelect(vendor.id)}
                    >
                      <div className="suggestion-name">{vendor.name}</div>
                      {vendor.aliases.length > 0 && (
                        <div className="aliases">
                          Aliases: {vendor.aliases.map((a) => a.alias_name).join(', ')}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}

              <div className="create-new">
                <label>Or Create New Vendor</label>
                <input
                  type="text"
                  value={newVendorName}
                  onChange={(e) => setNewVendorName(e.target.value)}
                  placeholder="Vendor name"
                />
                <button
                  className="btn-create"
                  onClick={handleCreateVendor}
                  disabled={creating || !newVendorName}
                >
                  {creating ? 'Creating...' : 'Create Vendor'}
                </button>
              </div>
            </>
          )}
        </div>
      </div>

      <style>{`
        .vendor-matcher-overlay {
          position: fixed;
          top: 0;
          left: 0;
          right: 0;
          bottom: 0;
          background: rgba(0,0,0,0.5);
          display: flex;
          align-items: center;
          justify-content: center;
          z-index: 2000;
        }

        .vendor-matcher {
          background: white;
          border-radius: 8px;
          width: 480px;
          max-height: 80vh;
          overflow: hidden;
          box-shadow: 0 20px 40px rgba(0,0,0,0.2);
        }

        .matcher-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          padding: 16px 20px;
          border-bottom: 1px solid #e5e7eb;
          background: #f8fafc;
        }

        .matcher-header h3 {
          margin: 0;
        }

        .btn-close {
          width: 28px;
          height: 28px;
          border: none;
          background: none;
          font-size: 20px;
          cursor: pointer;
          color: #666;
        }

        .matcher-content {
          padding: 20px;
          max-height: 60vh;
          overflow-y: auto;
        }

        .search-name {
          margin-bottom: 20px;
        }

        .search-name label {
          font-size: 12px;
          color: #6b7280;
          text-transform: uppercase;
          font-weight: 600;
        }

        .vendor-name {
          font-size: 18px;
          font-weight: 500;
          margin-top: 4px;
        }

        .loading {
          text-align: center;
          padding: 32px;
          color: #666;
        }

        .loading .spinner {
          display: inline-block;
          width: 24px;
          height: 24px;
          border: 3px solid #eee;
          border-top-color: #0066cc;
          border-radius: 50%;
          animation: spin 1s linear infinite;
        }

        @keyframes spin {
          to { transform: rotate(360deg); }
        }

        .match-found {
          margin-bottom: 20px;
        }

        .match-badge {
          display: inline-block;
          background: #22c55e;
          color: white;
          padding: 4px 12px;
          border-radius: 4px;
          font-size: 12px;
          font-weight: 500;
          margin-bottom: 12px;
        }

        .match-card {
          padding: 16px;
          background: #f0fdf4;
          border: 2px solid #22c55e;
          border-radius: 8px;
          cursor: pointer;
          transition: all 0.15s ease;
        }

        .match-card:hover {
          background: #dcfce7;
        }

        .match-name {
          font-size: 16px;
          font-weight: 500;
        }

        .match-confidence {
          font-size: 13px;
          color: #16a34a;
          margin-top: 4px;
        }

        .suggestions {
          margin-bottom: 24px;
        }

        .suggestions label {
          display: block;
          font-size: 12px;
          color: #6b7280;
          text-transform: uppercase;
          font-weight: 600;
          margin-bottom: 8px;
        }

        .suggestion-card {
          padding: 12px;
          border: 1px solid #e5e7eb;
          border-radius: 6px;
          cursor: pointer;
          margin-bottom: 8px;
          transition: all 0.15s ease;
        }

        .suggestion-card:hover {
          border-color: #0066cc;
          background: #f8fafc;
        }

        .suggestion-name {
          font-weight: 500;
        }

        .aliases {
          font-size: 12px;
          color: #666;
          margin-top: 4px;
        }

        .create-new {
          padding-top: 16px;
          border-top: 1px solid #e5e7eb;
        }

        .create-new label {
          display: block;
          font-size: 12px;
          color: #6b7280;
          text-transform: uppercase;
          font-weight: 600;
          margin-bottom: 8px;
        }

        .create-new input {
          width: 100%;
          padding: 10px 12px;
          border: 1px solid #e5e7eb;
          border-radius: 4px;
          font-size: 14px;
          margin-bottom: 12px;
        }

        .btn-create {
          width: 100%;
          padding: 12px;
          background: #0066cc;
          color: white;
          border: none;
          border-radius: 6px;
          font-size: 14px;
          font-weight: 500;
          cursor: pointer;
          transition: background 0.15s ease;
        }

        .btn-create:hover {
          background: #0052a3;
        }

        .btn-create:disabled {
          background: #9ca3af;
          cursor: not-allowed;
        }
      `}</style>
    </div>
  );
}
