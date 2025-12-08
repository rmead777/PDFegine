// Field Editor Component with confidence indicator
import { useState } from 'react';

interface FieldEditorProps {
  label: string;
  value: string | number | null | undefined;
  fieldPath: string;
  confidence?: number;
  onChange: (fieldPath: string, value: unknown) => Promise<void>;
  type?: 'text' | 'number' | 'date';
}

export function FieldEditor({
  label,
  value,
  fieldPath,
  confidence,
  onChange,
  type = 'text',
}: FieldEditorProps) {
  const [isEditing, setIsEditing] = useState(false);
  const [editValue, setEditValue] = useState(value?.toString() || '');
  const [saving, setSaving] = useState(false);

  const getConfidenceColor = (conf: number | undefined) => {
    if (conf === undefined) return '#9ca3af';
    if (conf >= 0.95) return '#22c55e';
    if (conf >= 0.8) return '#84cc16';
    if (conf >= 0.6) return '#f59e0b';
    return '#ef4444';
  };

  const getConfidenceLabel = (conf: number | undefined) => {
    if (conf === undefined) return 'Unknown';
    return `${Math.round(conf * 100)}%`;
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      let newValue: unknown = editValue;
      if (type === 'number' && editValue) {
        newValue = parseFloat(editValue);
      }
      await onChange(fieldPath, newValue || null);
      setIsEditing(false);
    } finally {
      setSaving(false);
    }
  };

  const handleCancel = () => {
    setEditValue(value?.toString() || '');
    setIsEditing(false);
  };

  const displayValue = value ?? '-';

  return (
    <div className="field-editor">
      <div className="field-header">
        <label>{label}</label>
        {confidence !== undefined && (
          <span
            className="confidence-badge"
            style={{ backgroundColor: getConfidenceColor(confidence) }}
            title={`Extraction confidence: ${getConfidenceLabel(confidence)}`}
          >
            {getConfidenceLabel(confidence)}
          </span>
        )}
      </div>

      {isEditing ? (
        <div className="field-input-group">
          <input
            type={type}
            value={editValue}
            onChange={(e) => setEditValue(e.target.value)}
            className="field-input"
            autoFocus
          />
          <button
            className="btn-save"
            onClick={handleSave}
            disabled={saving}
          >
            {saving ? '...' : 'Save'}
          </button>
          <button className="btn-cancel" onClick={handleCancel}>
            Cancel
          </button>
        </div>
      ) : (
        <div className="field-value" onClick={() => setIsEditing(true)}>
          <span className={value === null || value === undefined ? 'empty' : ''}>
            {type === 'number' && typeof value === 'number'
              ? `$${value.toFixed(2)}`
              : displayValue}
          </span>
          <span className="edit-icon">Edit</span>
        </div>
      )}

      <style>{`
        .field-editor {
          margin-bottom: 12px;
        }

        .field-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: 4px;
        }

        .field-header label {
          font-size: 12px;
          font-weight: 600;
          color: #6b7280;
          text-transform: uppercase;
        }

        .confidence-badge {
          font-size: 11px;
          padding: 2px 6px;
          border-radius: 10px;
          color: white;
          font-weight: 500;
        }

        .field-value {
          display: flex;
          justify-content: space-between;
          align-items: center;
          padding: 8px 12px;
          background: #f8fafc;
          border: 1px solid #e5e7eb;
          border-radius: 4px;
          cursor: pointer;
          transition: all 0.15s ease;
        }

        .field-value:hover {
          background: #f1f5f9;
          border-color: #0066cc;
        }

        .field-value span.empty {
          color: #9ca3af;
          font-style: italic;
        }

        .edit-icon {
          font-size: 12px;
          color: #0066cc;
          opacity: 0;
          transition: opacity 0.15s ease;
        }

        .field-value:hover .edit-icon {
          opacity: 1;
        }

        .field-input-group {
          display: flex;
          gap: 8px;
        }

        .field-input {
          flex: 1;
          padding: 8px 12px;
          border: 1px solid #0066cc;
          border-radius: 4px;
          font-size: 14px;
        }

        .btn-save,
        .btn-cancel {
          padding: 8px 12px;
          border: none;
          border-radius: 4px;
          font-size: 12px;
          cursor: pointer;
        }

        .btn-save {
          background: #0066cc;
          color: white;
        }

        .btn-cancel {
          background: #e5e7eb;
          color: #374151;
        }
      `}</style>
    </div>
  );
}
