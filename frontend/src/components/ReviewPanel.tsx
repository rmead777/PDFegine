// Review Panel Component
import { useState } from 'react';
import type { MergedInvoice, ValidationIssue, CanonicalInvoice } from '../types';
import { FieldEditor } from './FieldEditor';
import { ValidationIssues } from './ValidationIssues';
import { VendorMatcher } from './VendorMatcher';

interface ReviewPanelProps {
  invoice: MergedInvoice;
  onApprove: (data?: { canonical_json?: Record<string, unknown>; vendor_id?: string }) => Promise<void>;
  onReject: () => Promise<void>;
  onUpdateField: (fieldPath: string, value: unknown) => Promise<void>;
  onDismissIssue: (issueId: string) => Promise<void>;
  onClose: () => void;
  loading?: boolean;
}

export function ReviewPanel({
  invoice,
  onApprove,
  onReject,
  onUpdateField,
  onDismissIssue,
  onClose,
  loading = false,
}: ReviewPanelProps) {
  const [editedData, setEditedData] = useState<CanonicalInvoice>(invoice.canonical_json);
  const [selectedVendorId, setSelectedVendorId] = useState<string | null>(
    invoice.vendor_id || null
  );
  const [showVendorMatcher, setShowVendorMatcher] = useState(false);

  const handleFieldChange = async (fieldPath: string, value: unknown) => {
    const updateNestedValue = (obj: unknown, path: string[], val: unknown): unknown => {
      if (path.length === 1) {
        return { ...(obj as Record<string, unknown>), [path[0]]: val };
      }
      const [head, ...tail] = path;
      const current = obj as Record<string, unknown>;
      return {
        ...current,
        [head]: updateNestedValue(current[head], tail, val),
      };
    };

    const parts = fieldPath.split('.');
    const newData = updateNestedValue(editedData, parts, value) as CanonicalInvoice;
    setEditedData(newData);
    await onUpdateField(fieldPath, value);
  };

  const handleApprove = async () => {
    await onApprove({
      canonical_json: editedData as unknown as Record<string, unknown>,
      vendor_id: selectedVendorId || undefined,
    });
  };

  const { vendor, invoice: invoiceData, lines } = editedData;
  const { field_confidence_json, validation_issues } = invoice;

  return (
    <div className="review-panel">
      <div className="review-header">
        <h2>Review Invoice</h2>
        <button className="btn-close" onClick={onClose}>x</button>
      </div>

      <div className="review-content">
        <div className="review-section">
          <h3>Vendor Information</h3>
          <div className="vendor-info">
            <FieldEditor
              label="Vendor Name"
              value={vendor.name}
              fieldPath="vendor.name"
              confidence={field_confidence_json['vendor.name']}
              onChange={handleFieldChange}
            />
            <FieldEditor
              label="Address"
              value={vendor.address}
              fieldPath="vendor.address"
              confidence={field_confidence_json['vendor.address']}
              onChange={handleFieldChange}
            />
            {!invoice.vendor_id && (
              <button
                className="btn-match-vendor"
                onClick={() => setShowVendorMatcher(true)}
              >
                Match to Vendor
              </button>
            )}
            {invoice.vendor_id && (
              <div className="vendor-matched">Matched to vendor</div>
            )}
          </div>
        </div>

        <div className="review-section">
          <h3>Invoice Details</h3>
          <div className="invoice-grid">
            <FieldEditor
              label="Invoice Number"
              value={invoiceData.number}
              fieldPath="invoice.number"
              confidence={field_confidence_json['invoice.number']}
              onChange={handleFieldChange}
            />
            <FieldEditor
              label="Issue Date"
              value={invoiceData.issue_date}
              fieldPath="invoice.issue_date"
              confidence={field_confidence_json['invoice.issue_date']}
              onChange={handleFieldChange}
              type="date"
            />
            <FieldEditor
              label="Due Date"
              value={invoiceData.due_date}
              fieldPath="invoice.due_date"
              confidence={field_confidence_json['invoice.due_date']}
              onChange={handleFieldChange}
              type="date"
            />
            <FieldEditor
              label="PO Number"
              value={invoiceData.po_number}
              fieldPath="invoice.po_number"
              confidence={field_confidence_json['invoice.po_number']}
              onChange={handleFieldChange}
            />
          </div>
        </div>

        <div className="review-section">
          <h3>Line Items ({lines.length})</h3>
          <div className="line-items">
            <table>
              <thead>
                <tr>
                  <th>Description</th>
                  <th>Qty</th>
                  <th>Unit Price</th>
                  <th>Total</th>
                </tr>
              </thead>
              <tbody>
                {lines.map((line, i) => (
                  <tr key={i}>
                    <td>{line.description}</td>
                    <td>{line.quantity}</td>
                    <td>${line.unit_price?.toFixed(2)}</td>
                    <td>${line.line_total?.toFixed(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="review-section">
          <h3>Totals</h3>
          <div className="totals-grid">
            <FieldEditor
              label="Subtotal"
              value={invoiceData.subtotal}
              fieldPath="invoice.subtotal"
              confidence={field_confidence_json['invoice.subtotal']}
              onChange={handleFieldChange}
              type="number"
            />
            <FieldEditor
              label="Tax"
              value={invoiceData.tax}
              fieldPath="invoice.tax"
              confidence={field_confidence_json['invoice.tax']}
              onChange={handleFieldChange}
              type="number"
            />
            <FieldEditor
              label="Shipping"
              value={invoiceData.shipping}
              fieldPath="invoice.shipping"
              confidence={field_confidence_json['invoice.shipping']}
              onChange={handleFieldChange}
              type="number"
            />
            <FieldEditor
              label="Total"
              value={invoiceData.total}
              fieldPath="invoice.total"
              confidence={field_confidence_json['invoice.total']}
              onChange={handleFieldChange}
              type="number"
            />
          </div>
        </div>

        {validation_issues.length > 0 && (
          <div className="review-section">
            <h3>Validation Issues</h3>
            <ValidationIssues
              issues={validation_issues}
              onDismiss={onDismissIssue}
            />
          </div>
        )}
      </div>

      <div className="review-actions">
        <button className="btn-reject" onClick={onReject} disabled={loading}>
          Reject
        </button>
        <button className="btn-approve" onClick={handleApprove} disabled={loading}>
          {loading ? 'Processing...' : 'Approve'}
        </button>
      </div>

      {showVendorMatcher && (
        <VendorMatcher
          vendorName={vendor.name || ''}
          clientId={invoice.client_id}
          onSelect={(vendorId) => {
            setSelectedVendorId(vendorId);
            setShowVendorMatcher(false);
          }}
          onClose={() => setShowVendorMatcher(false)}
        />
      )}
    </div>
  );
}
