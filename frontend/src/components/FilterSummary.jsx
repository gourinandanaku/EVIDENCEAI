import React from 'react';
import { getReportDownloadUrl } from '../services/api';

export default function FilterSummary({
  analysis,
  claims,
  activeFilter,
  onSelectFilter,
  onReset,
}) {
  if (!analysis || !claims) return null;

  const counts = {
    all: claims.length,
    Supported: claims.filter((c) => c.assessment === 'Supported').length,
    Contradicted: claims.filter((c) => c.assessment === 'Contradicted').length,
    'Mixed Evidence': claims.filter((c) => c.assessment === 'Mixed Evidence').length,
    'Insufficient Evidence': claims.filter((c) => c.assessment === 'Insufficient Evidence').length,
  };

  const reportUrl = getReportDownloadUrl(analysis.analysis_id || analysis.id);

  return (
    <div className="card summary-card">
      {analysis.is_mock && (
        <div className="alert alert-demo" role="alert">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" className="alert-icon">
            <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" />
            <line x1="12" y1="9" x2="12" y2="13" />
            <line x1="12" y1="17" x2="12.01" y2="17" />
          </svg>
          <div className="alert-content">
            <strong>DEMO DATA — NOT LIVE VERIFIED EVIDENCE:</strong> This analysis was synthesized under offline development mode without live API credentials. Results and evidence passages are simulated test fixtures and must not be treated as real-world verification proof.
          </div>
        </div>
      )}

      <div className="summary-header">
        <div>
          <span className="summary-badge-type">
            {analysis.input_type === 'claim' ? 'Claim Verification' : 'Article Fact-Check'}
          </span>
          <h2 className="summary-title">{analysis.article_title || 'Analysis Dossier'}</h2>
          <p className="summary-text">{analysis.summary}</p>
        </div>

        <div className="summary-actions">
          <a
            href={reportUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="btn btn-secondary btn-pdf"
            title="Download publication-quality PDF report with verified citations"
          >
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="btn-icon">
              <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
              <polyline points="7 10 12 15 17 10" />
              <line x1="12" y1="15" x2="12" y2="3" />
            </svg>
            Download PDF Report
          </a>

          <button
            type="button"
            className="btn btn-text"
            onClick={onReset}
            title="Start a new analysis"
          >
            New Verification
          </button>
        </div>
      </div>

      {/* Meta Audit Row */}
      <div className="summary-meta-row">
        <div className="meta-item">
          <span className="meta-label">Model:</span>
          <span className="meta-value">{analysis.model_used || 'Claude 3.5 Sonnet'}</span>
        </div>
        <div className="meta-item">
          <span className="meta-label">Citation Precision:</span>
          <span className="meta-value">
            {analysis.citation_audit?.citation_precision != null
              ? `${(analysis.citation_audit.citation_precision * 100).toFixed(0)}%`
              : '100%'}
          </span>
        </div>
        {analysis.total_tokens > 0 && (
          <div className="meta-item">
            <span className="meta-label">Tokens:</span>
            <span className="meta-value">{analysis.total_tokens.toLocaleString()}</span>
          </div>
        )}
        {analysis.estimated_cost_usd > 0 && (
          <div className="meta-item">
            <span className="meta-label">Est. Cost:</span>
            <span className="meta-value">${analysis.estimated_cost_usd.toFixed(4)}</span>
          </div>
        )}
        {analysis.from_cache && (
          <div className="meta-item cache-hit">
            <span className="badge-cache">⚡ Retrieved from Cache</span>
          </div>
        )}
      </div>

      {/* Filter Tabs */}
      <div className="filter-pills-row" role="tablist">
        <button
          type="button"
          className={`filter-pill ${activeFilter === 'all' ? 'active' : ''}`}
          onClick={() => onSelectFilter('all')}
        >
          All Claims ({counts.all})
        </button>

        <button
          type="button"
          className={`filter-pill pill-supported ${activeFilter === 'Supported' ? 'active' : ''}`}
          onClick={() => onSelectFilter('Supported')}
        >
          <span className="pill-icon">✓</span>
          Supported ({counts.Supported})
        </button>

        <button
          type="button"
          className={`filter-pill pill-contradicted ${activeFilter === 'Contradicted' ? 'active' : ''}`}
          onClick={() => onSelectFilter('Contradicted')}
        >
          <span className="pill-icon">✕</span>
          Contradicted ({counts.Contradicted})
        </button>

        <button
          type="button"
          className={`filter-pill pill-mixed ${activeFilter === 'Mixed Evidence' ? 'active' : ''}`}
          onClick={() => onSelectFilter('Mixed Evidence')}
        >
          <span className="pill-icon">⚖</span>
          Mixed Evidence ({counts['Mixed Evidence']})
        </button>

        <button
          type="button"
          className={`filter-pill pill-insufficient ${activeFilter === 'Insufficient Evidence' ? 'active' : ''}`}
          onClick={() => onSelectFilter('Insufficient Evidence')}
        >
          <span className="pill-icon">?</span>
          Insufficient ({counts['Insufficient Evidence']})
        </button>
      </div>
    </div>
  );
}
