import React, { useState } from 'react';
import EvidenceSourceCard from './EvidenceSourceCard';

const BADGE_CONFIG = {
  Supported: {
    label: 'Supported',
    icon: '✓',
    className: 'badge-supported',
    cardBorderClass: 'claim-supported',
    desc: 'Credible retrieved evidence directly corroborates this claim.',
  },
  Contradicted: {
    label: 'Contradicted',
    icon: '✕',
    className: 'badge-contradicted',
    cardBorderClass: 'claim-contradicted',
    desc: 'Credible retrieved evidence directly refutes this claim.',
  },
  'Mixed Evidence': {
    label: 'Mixed Evidence',
    icon: '⚖',
    className: 'badge-mixed',
    cardBorderClass: 'claim-mixed',
    desc: 'Retrieved evidence is divided, disputing or qualifying key assertions.',
  },
  'Insufficient Evidence': {
    label: 'Insufficient Evidence',
    icon: '?',
    className: 'badge-insufficient',
    cardBorderClass: 'claim-insufficient',
    desc: 'Available public evidence is inadequate to make a definitive determination.',
  },
};

export default function ClaimCard({ claim, index }) {
  const [activeEvidenceTab, setActiveEvidenceTab] = useState('supporting');

  if (!claim) return null;

  const assessment = claim.assessment || 'Insufficient Evidence';
  const cfg = BADGE_CONFIG[assessment] || BADGE_CONFIG['Insufficient Evidence'];

  const supportingSources = claim.supporting_evidence || [];
  const contradictingSources = claim.contradicting_evidence || [];
  const limitations = claim.limitations || [];
  const flagged = claim.flagged_source_ids || [];

  return (
    <article className={`card claim-card ${cfg.cardBorderClass}`}>
      <div className="claim-card-top">
        <div className="claim-badge-group">
          <span className={`assessment-badge ${cfg.className}`} title={cfg.desc}>
            <span className="badge-icon-symbol" aria-hidden="true">{cfg.icon}</span>
            <span className="badge-text">{cfg.label}</span>
          </span>

          <span className="claim-number">Claim #{index + 1}</span>

          {claim.is_mock && (
            <span className="badge-demo-pill" title="Claim assessed using synthetic simulation fixtures">
              DEMO DATA
            </span>
          )}

          {claim.claim_type && (
            <span className="claim-type-tag">
              {claim.claim_type.toUpperCase()}
            </span>
          )}
        </div>
      </div>

      <h3 className="claim-quote">
        "{claim.claim_text}"
      </h3>

      <div className="claim-analysis-section">
        <h4 className="analysis-heading">Evidence Synthesis & Assessment</h4>
        <p className="analysis-text">{claim.explanation}</p>
      </div>

      {/* Flagged Hallucination Notice */}
      {flagged.length > 0 && (
        <div className="alert alert-warning" role="alert">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="alert-icon">
            <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" />
            <line x1="12" y1="9" x2="12" y2="13" />
            <line x1="12" y1="17" x2="12.01" y2="17" />
          </svg>
          <div>
            <strong>Citation Audit Notice:</strong> {flagged.length} unverified source reference(s) [{flagged.join(', ')}] were excluded to maintain citation integrity.
          </div>
        </div>
      )}

      {/* Evidence Sources Section */}
      <div className="evidence-section">
        <div className="evidence-nav-tabs">
          <button
            type="button"
            className={`ev-tab-btn ${activeEvidenceTab === 'supporting' ? 'active' : ''}`}
            onClick={() => setActiveEvidenceTab('supporting')}
          >
            Supporting Sources ({supportingSources.length})
          </button>

          <button
            type="button"
            className={`ev-tab-btn ${activeEvidenceTab === 'contradicting' ? 'active' : ''}`}
            onClick={() => setActiveEvidenceTab('contradicting')}
          >
            Contradicting Sources ({contradictingSources.length})
          </button>
        </div>

        <div className="evidence-content-container">
          {activeEvidenceTab === 'supporting' && (
            <div className="evidence-list">
              {supportingSources.length > 0 ? (
                supportingSources.map((ev, i) => (
                  <EvidenceSourceCard key={ev.id || ev._id || i} evidence={ev} relation="supporting" />
                ))
              ) : (
                <div className="empty-evidence-notice">
                  <span>No corroborating evidence passages retrieved for this claim.</span>
                </div>
              )}
            </div>
          )}

          {activeEvidenceTab === 'contradicting' && (
            <div className="evidence-list">
              {contradictingSources.length > 0 ? (
                contradictingSources.map((ev, i) => (
                  <EvidenceSourceCard key={ev.id || ev._id || i} evidence={ev} relation="contradicting" />
                ))
              ) : (
                <div className="empty-evidence-notice">
                  <span>No direct contradicting or refuting passages identified in retrieved sources.</span>
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Limitations and Caveats */}
      {limitations.length > 0 && (
        <div className="limitations-box">
          <h5 className="limitations-title">Known Limitations & Contextual Caveats:</h5>
          <ul className="limitations-list">
            {limitations.map((lim, idx) => (
              <li key={idx}>{lim}</li>
            ))}
          </ul>
        </div>
      )}
    </article>
  );
}
