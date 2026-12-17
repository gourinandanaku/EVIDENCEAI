import React from 'react';

export default function Navbar({ health, onToggleHistory, showHistory, activeCount }) {
  const isMock = health?.mock_mode_active;
  const storageEngine = health?.storage_engine || 'Connecting...';

  return (
    <header className="navbar">
      <div className="navbar-container">
        <div className="navbar-brand">
          <div className="brand-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
              <path d="M9 12l2 2 4-4" />
            </svg>
          </div>
          <div className="brand-text">
            <span className="brand-title">Evidence AI</span>
            <span className="brand-tagline">Fact Verification & Evidence Synthesis</span>
          </div>
        </div>

        <div className="navbar-actions">
          <div className="status-pills">
            <span className="status-pill storage" title={`Database Engine: ${storageEngine}`}>
              <span className="dot dot-green"></span>
              {storageEngine.includes('MongoDB') ? 'MongoDB Atlas' : 'Local SQLite'}
            </span>
            <span className={`status-pill ${isMock ? 'mode-mock' : 'mode-live'}`} title={isMock ? 'Using deterministic offline simulation' : `Connected to ${health?.claude_model}`}>
              <span className={`dot ${isMock ? 'dot-amber' : 'dot-blue'}`}></span>
              {isMock ? 'Dev / Mock Mode' : health?.claude_model?.split('-')[0].toUpperCase() || 'Claude Active'}
            </span>
          </div>

          <button
            type="button"
            className={`btn-history-toggle ${showHistory ? 'active' : ''}`}
            onClick={onToggleHistory}
            aria-label="Toggle Analysis History"
          >
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="icon-history">
              <circle cx="12" cy="12" r="10" />
              <polyline points="12 6 12 12 16 14" />
            </svg>
            <span>History</span>
            {activeCount > 0 && <span className="history-badge">{activeCount}</span>}
          </button>
        </div>
      </div>
    </header>
  );
}
