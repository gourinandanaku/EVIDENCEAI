import React, { useState } from 'react';

const EXAMPLE_CLAIMS = [
  {
    label: "Exoplanet K2-18 b",
    type: "claim",
    value: "NASA's James Webb Space Telescope detected carbon-bearing molecules including methane and carbon dioxide in the atmosphere of exoplanet K2-18 b.",
  },
  {
    label: "Apollo 11 Moon Landing",
    type: "claim",
    value: "The Apollo 11 mission successfully landed human astronauts on the Moon in July 1969.",
  },
  {
    label: "MMR Vaccines Claim",
    type: "claim",
    value: "Childhood MMR vaccines cause autism.",
  },
  {
    label: "Red Wine & Health",
    type: "claim",
    value: "Moderate daily consumption of red wine provides net preventative cardiovascular health benefits.",
  },
];

export default function ClaimInputTabs({ onAnalyze, isLoading }) {
  const [activeTab, setActiveTab] = useState('claim'); // 'claim' | 'url' | 'text'
  const [claimText, setClaimText] = useState('');
  const [articleUrl, setArticleUrl] = useState('');
  const [articleText, setArticleText] = useState('');
  const [refreshCache, setRefreshCache] = useState(false);

  const handleSubmit = (e) => {
    if (e) e.preventDefault();
    if (isLoading) return;

    if (activeTab === 'claim' && !claimText.trim()) return;
    if (activeTab === 'url' && !articleUrl.trim()) return;
    if (activeTab === 'text' && !articleText.trim()) return;

    onAnalyze({
      input_type: activeTab,
      claim: claimText,
      article_url: articleUrl,
      article_text: articleText,
      refresh_cache: refreshCache,
    });
  };

  const handleKeyDown = (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
      handleSubmit(e);
    }
  };

  const loadExample = (ex) => {
    setActiveTab(ex.type);
    if (ex.type === 'claim') setClaimText(ex.value);
    if (ex.type === 'url') setArticleUrl(ex.value);
    if (ex.type === 'text') setArticleText(ex.value);
  };

  return (
    <section className="hero-section">
      <div className="hero-header">
        <h1 className="hero-title">Look Beyond the Headline</h1>
        <p className="hero-subtitle">
          Extract factual assertions, cross-examine opposing web evidence, and verify claims with zero hallucinated citations.
        </p>
      </div>

      <div className="card input-card">
        {/* Navigation Tabs */}
        <div className="tabs-nav" role="tablist">
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === 'claim'}
            className={`tab-btn ${activeTab === 'claim' ? 'active' : ''}`}
            onClick={() => setActiveTab('claim')}
          >
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="tab-icon">
              <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
              <polyline points="14 2 14 8 20 8" />
              <line x1="16" y1="13" x2="8" y2="13" />
              <line x1="16" y1="17" x2="8" y2="17" />
              <polyline points="10 9 9 9 8 9" />
            </svg>
            Verify a Claim
          </button>

          <button
            type="button"
            role="tab"
            aria-selected={activeTab === 'url'}
            className={`tab-btn ${activeTab === 'url' ? 'active' : ''}`}
            onClick={() => setActiveTab('url')}
          >
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="tab-icon">
              <circle cx="12" cy="12" r="10" />
              <line x1="2" y1="12" x2="22" y2="12" />
              <path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z" />
            </svg>
            Analyze an Article URL
          </button>

          <button
            type="button"
            role="tab"
            aria-selected={activeTab === 'text'}
            className={`tab-btn ${activeTab === 'text' ? 'active' : ''}`}
            onClick={() => setActiveTab('text')}
          >
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="tab-icon">
              <line x1="8" y1="6" x2="21" y2="6" />
              <line x1="8" y1="12" x2="21" y2="12" />
              <line x1="8" y1="18" x2="21" y2="18" />
              <line x1="3" y1="6" x2="3.01" y2="6" />
              <line x1="3" y1="12" x2="3.01" y2="12" />
              <line x1="3" y1="18" x2="3.01" y2="18" />
            </svg>
            Paste Article Text
          </button>
        </div>

        {/* Tab Forms */}
        <form onSubmit={handleSubmit} className="tab-form">
          {activeTab === 'claim' && (
            <div className="form-group">
              <label htmlFor="claim-input" className="form-label">
                Enter a specific factual assertion to investigate:
              </label>
              <textarea
                id="claim-input"
                className="form-textarea"
                rows="3"
                placeholder="e.g. NASA's James Webb Space Telescope detected carbon-bearing molecules on exoplanet K2-18 b."
                value={claimText}
                onChange={(e) => setClaimText(e.target.value)}
                onKeyDown={handleKeyDown}
                disabled={isLoading}
              />
            </div>
          )}

          {activeTab === 'url' && (
            <div className="form-group">
              <label htmlFor="url-input" className="form-label">
                Public News Article or Report URL:
              </label>
              <input
                id="url-input"
                type="url"
                className="form-input"
                placeholder="https://example.com/news/article-headline"
                value={articleUrl}
                onChange={(e) => setArticleUrl(e.target.value)}
                onKeyDown={handleKeyDown}
                disabled={isLoading}
              />
              <span className="form-helper">
                Our parser enforces strict SSRF protections against private addresses and downloads readable article text.
              </span>
            </div>
          )}

          {activeTab === 'text' && (
            <div className="form-group">
              <label htmlFor="text-input" className="form-label">
                Paste complete news article, press release, or document text:
              </label>
              <textarea
                id="text-input"
                className="form-textarea"
                rows="5"
                placeholder="Paste the raw text of the article here. Evidence AI will extract key verifiable claims."
                value={articleText}
                onChange={(e) => setArticleText(e.target.value)}
                onKeyDown={handleKeyDown}
                disabled={isLoading}
              />
            </div>
          )}

          {/* Form Controls & Action */}
          <div className="form-actions">
            <label className="checkbox-label" title="Bypasses local cache to query Tavily and Claude freshly">
              <input
                type="checkbox"
                checked={refreshCache}
                onChange={(e) => setRefreshCache(e.target.checked)}
                disabled={isLoading}
              />
              <span>Force live re-verification (bypass cache)</span>
            </label>

            <button
              type="submit"
              className="btn btn-primary"
              disabled={isLoading || (activeTab === 'claim' && !claimText.trim()) || (activeTab === 'url' && !articleUrl.trim()) || (activeTab === 'text' && !articleText.trim())}
            >
              {isLoading ? (
                <>
                  <span className="spinner"></span>
                  <span>Analyzing Evidence...</span>
                </>
              ) : (
                <>
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" className="btn-icon">
                    <circle cx="11" cy="11" r="8" />
                    <line x1="21" y1="21" x2="16.65" y2="16.65" />
                  </svg>
                  <span>Analyze Evidence</span>
                </>
              )}
            </button>
          </div>
        </form>

        {/* Examples Section */}
        <div className="examples-container">
          <span className="examples-label">Try an example:</span>
          <div className="examples-pills">
            {EXAMPLE_CLAIMS.map((ex, idx) => (
              <button
                key={idx}
                type="button"
                className="example-pill"
                onClick={() => loadExample(ex)}
                disabled={isLoading}
              >
                {ex.label}
              </button>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
