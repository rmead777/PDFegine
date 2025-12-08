// Validation Issues Component
import type { ValidationIssue, IssueCode } from '../types';

interface ValidationIssuesProps {
  issues: ValidationIssue[];
  onDismiss: (issueId: string) => void;
}

const issueLabels: Record<IssueCode, string> = {
  MISSING_REQUIRED_FIELD: 'Missing Required Field',
  FAILED_MATH_CHECK: 'Math Check Failed',
  VENDOR_UNRESOLVED: 'Vendor Not Matched',
  DUPLICATE_POSSIBLE: 'Possible Duplicate',
  LOW_CONFIDENCE: 'Low Confidence',
  MODEL_DISAGREEMENT: 'Model Disagreement',
  INVALID_DATE: 'Invalid Date',
  INVALID_AMOUNT: 'Invalid Amount',
};

const issueColors: Record<IssueCode, string> = {
  MISSING_REQUIRED_FIELD: '#ef4444',
  FAILED_MATH_CHECK: '#f59e0b',
  VENDOR_UNRESOLVED: '#3b82f6',
  DUPLICATE_POSSIBLE: '#8b5cf6',
  LOW_CONFIDENCE: '#f59e0b',
  MODEL_DISAGREEMENT: '#f59e0b',
  INVALID_DATE: '#ef4444',
  INVALID_AMOUNT: '#ef4444',
};

export function ValidationIssues({ issues, onDismiss }: ValidationIssuesProps) {
  if (issues.length === 0) {
    return (
      <div className="no-issues">
        No validation issues
      </div>
    );
  }

  return (
    <div className="validation-issues">
      {issues.map((issue) => (
        <div key={issue.id} className="issue-card">
          <div className="issue-header">
            <span
              className="issue-badge"
              style={{ backgroundColor: issueColors[issue.issue_code] }}
            >
              {issueLabels[issue.issue_code] || issue.issue_code}
            </span>
            <button
              className="btn-dismiss"
              onClick={() => onDismiss(issue.id)}
              title="Dismiss issue"
            >
              Dismiss
            </button>
          </div>
          <div className="issue-details">
            {issue.field_path && (
              <span className="field-path">{issue.field_path}</span>
            )}
            <p>{issue.details}</p>
          </div>
        </div>
      ))}

      <style>{`
        .validation-issues {
          display: flex;
          flex-direction: column;
          gap: 12px;
        }

        .no-issues {
          padding: 16px;
          text-align: center;
          color: #22c55e;
          background: #f0fdf4;
          border-radius: 4px;
        }

        .issue-card {
          background: #fff;
          border: 1px solid #e5e7eb;
          border-radius: 6px;
          overflow: hidden;
        }

        .issue-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          padding: 8px 12px;
          background: #f8fafc;
          border-bottom: 1px solid #e5e7eb;
        }

        .issue-badge {
          font-size: 12px;
          padding: 4px 8px;
          border-radius: 4px;
          color: white;
          font-weight: 500;
        }

        .btn-dismiss {
          padding: 4px 8px;
          border: 1px solid #e5e7eb;
          background: white;
          border-radius: 4px;
          font-size: 12px;
          color: #6b7280;
          cursor: pointer;
          transition: all 0.15s ease;
        }

        .btn-dismiss:hover {
          background: #f1f5f9;
          color: #374151;
        }

        .issue-details {
          padding: 12px;
        }

        .field-path {
          display: inline-block;
          font-family: monospace;
          font-size: 12px;
          background: #e5e7eb;
          padding: 2px 6px;
          border-radius: 3px;
          margin-bottom: 8px;
        }

        .issue-details p {
          margin: 0;
          font-size: 14px;
          color: #374151;
        }
      `}</style>
    </div>
  );
}
