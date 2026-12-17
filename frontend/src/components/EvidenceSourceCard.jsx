import React, { useState } from 'react';

export default function EvidenceSourceCard({ evidence, relation = 'supporting' }) {
  const [expanded, setExpanded] = useState(false);

  if (!evidence) return null;

  const {
    source_id,
    source_title,
    source_domain,
    source_url,
    excerpt,
    published_at,
    retrieved_at,
    is_mock,
    accessibility_status = 'unverified',
  } = evidence;

  const isLong = excerpt && excerpt.length > 220;
  const displayText = isLong && !expanded ? `${excerpt.slice(0, 220)}...` : excerpt;

  const relationClass =
    relation === 'supporting'
      ? 'relation-sup'
      : relation === 'contradicting'
      ? 'relation-con'
      : 'relation-neutral';

  const accessBadgeConfig = {
    accessible: {
      label: 'Link Active',
      icon: '✓',
      className: 'badge-access-accessible',
      tooltip: 'Automated HTTP check succeeded. Note: Technical link accessibility does not verify factual veracity.',
    },
    inaccessible: {
      label: 'Link Inaccessible',
      icon: '✕',
      className: 'badge-access-inaccessible',
      tooltip: 'Automated check received 404 or connection error. Source page may have moved or gone offline.',
    },
    unverified: {
      label: 'Link Unverified',
      icon: 'ℹ',
      className: 'badge-access-unverified',
      tooltip: 'Automated check inconclusive or blocked by website anti-bot protection. Manual verification recommended.',
    },
  };

  const accessCfg = accessBadgeConfig[accessibility_status] || accessBadgeConfig.unverified;

  return (
    <div className={`evidence-card ${relationClass}`}>
      <div className="evidence-card-header">
        <div className="evidence-badges">
          {source_id && <span className="badge-source-id">[{source_id.toUpperCase()}]</span>}
          <span className="badge-domain">{source_domain || 'Web Source'}</span>

          {/* Technical Accessibility Status Pill */}
          <span className={`badge-access ${accessCfg.className}`} title={accessCfg.tooltip}>
            <span className="badge-access-icon">{accessCfg.icon}</span>
            <span>{accessCfg.label}</span>
          </span>

          {/* Demo Item Indicator if synthetic */}
          {is_mock && (
            <span
              className="badge-demo-item"
              title="Synthetic demonstration item generated in offline simulation mode"
            >
              DEMO ITEM
            </span>
          )}

          {published_at && (
            <span className="badge-date" title={`Published: ${published_at}`}>
              📅 {published_at.slice(0, 10)}
            </span>
          )}
        </div>

        <a
          href={source_url}
          target="_blank"
          rel="noopener noreferrer"
          className="evidence-link"
          title="Open exact stored source URL in new tab"
        >
          <span>Open source</span>
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="icon-ext">
            <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" />
            <polyline points="15 3 21 3 21 9" />
            <line x1="10" y1="14" x2="21" y2="3" />
          </svg>
        </a>
      </div>

      <h4 className="evidence-title">
        <a href={source_url} target="_blank" rel="noopener noreferrer" title="Open source in new tab">
          {source_title || 'Untitled Source Report'}
        </a>
      </h4>

      <p className="evidence-excerpt">
        "{displayText}"
      </p>

      {isLong && (
        <button
          type="button"
          className="btn-expand"
          onClick={() => setExpanded(!expanded)}
        >
          {expanded ? 'Show less' : 'Read full excerpt'}
        </button>
      )}

      {/* Helpful notices */}
      {accessibility_status === 'inaccessible' && (
        <div className="source-notice inaccessible-notice">
          <span>⚠ If this source cannot be opened, you can copy the URL or search for the title directly in a web archive.</span>
        </div>
      )}

      {is_mock && (
        <div className="source-notice demo-notice">
          <span>ℹ Demonstration item: Passage generated in offline simulation mode without live search API keys.</span>
        </div>
      )}

      <div className="evidence-footer-meta">
        <span className="source-url-preview" title={source_url}>
          Target: {source_url}
        </span>
        {retrieved_at && (
          <span className="evidence-retrieval-time">
            Retrieved: {new Date(retrieved_at).toLocaleTimeString()}
          </span>
        )}
      </div>
    </div>
  );
}
