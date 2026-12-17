import React from 'react';
import { getReportDownloadUrl } from '../services/api';

export default function AnalysisHistory({
  analyses,
  onSelectAnalysis,
  onDeleteAnalysis,
  onClose,
  isLoading,
}) {
  return (
    <div className="history-drawer-overlay" onClick={onClose}>
      <aside className="history-drawer" onClick={(e) => e.stopPropagation()}>
        <div className="history-drawer-header">
          <div className="drawer-title-group">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="icon-drawer">
              <circle cx="12" cy="12" r="10" />
              <polyline points="12 6 12 12 16 14" />
            </svg>
            <h3 className="drawer-title">Verification History</h3>
          </div>
          <button type="button" className="btn-close" onClick={onClose} aria-label="Close history">
            ✕
          </button>
        </div>

        <div className="history-drawer-body">
          {isLoading && (
            <div className="history-loading">
              <span className="spinner"></span>
              <span>Loading saved analyses...</span>
            </div>
          )}

          {!isLoading && (!analyses || analyses.length === 0) && (
            <div className="history-empty">
              <p>No previous verifications recorded yet.</p>
              <span className="history-empty-hint">Completed analyses will be saved here automatically.</span>
            </div>
          )}

          {!isLoading && analyses && analyses.length > 0 && (
            <div className="history-items-list">
              {analyses.map((item) => {
                const id = item.id || item._id;
                const dateStr = item.created_at ? new Date(item.created_at).toLocaleString() : 'Recent';
                const reportUrl = getReportDownloadUrl(id);

                return (
                  <div key={id} className="history-item-card">
                    <div className="history-item-top">
                      <span className="badge-type-mini">
                        {item.input_type === 'claim' ? 'Claim' : item.input_type === 'url' ? 'URL' : 'Text'}
                      </span>
                      <span className="history-item-date">{dateStr}</span>
                    </div>

                    <h4
                      className="history-item-title"
                      onClick={() => onSelectAnalysis(id)}
                      title="Click to view full dossier"
                    >
                      {item.article_title || item.original_input?.slice(0, 75) || 'Analysis Record'}
                    </h4>

                    <p className="history-item-snippet">
                      {item.summary || 'Completed verification dossier.'}
                    </p>

                    <div className="history-item-actions">
                      <button
                        type="button"
                        className="btn-history-action btn-open"
                        onClick={() => onSelectAnalysis(id)}
                      >
                        View Dossier
                      </button>

                      <a
                        href={reportUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="btn-history-action btn-report"
                        title="Download PDF"
                      >
                        PDF
                      </a>

                      <button
                        type="button"
                        className="btn-history-action btn-delete"
                        onClick={() => onDeleteAnalysis(id)}
                        title="Delete record"
                      >
                        Delete
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </aside>
    </div>
  );
}
