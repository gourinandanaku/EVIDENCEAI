import React, { useEffect, useState } from 'react';
import Navbar from './components/Navbar';
import ClaimInputTabs from './components/ClaimInputTabs';
import LoadingProgress from './components/LoadingProgress';
import FilterSummary from './components/FilterSummary';
import ClaimCard from './components/ClaimCard';
import AnalysisHistory from './components/AnalysisHistory';
import {
  fetchHealth,
  submitAnalysis,
  fetchAnalyses,
  fetchAnalysisDetail,
  deleteAnalysis,
} from './services/api';
import './App.css';

export default function App() {
  const [health, setHealth] = useState(null);
  const [activeAnalysis, setActiveAnalysis] = useState(null);
  const [activeFilter, setActiveFilter] = useState('all');
  const [isLoading, setIsLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');
  const [historyList, setHistoryList] = useState([]);
  const [showHistory, setShowHistory] = useState(false);
  const [historyLoading, setHistoryLoading] = useState(false);

  // Load initial health and recent history
  useEffect(() => {
    loadHealth();
    loadHistory();
  }, []);

  const loadHealth = async () => {
    try {
      const data = await fetchHealth();
      setHealth(data);
    } catch (err) {
      console.warn('Backend not responding to health check:', err);
    }
  };

  const loadHistory = async () => {
    setHistoryLoading(true);
    try {
      const res = await fetchAnalyses(20, 0);
      setHistoryList(res.analyses || []);
    } catch (err) {
      console.warn('Could not load history:', err);
    } finally {
      setHistoryLoading(false);
    }
  };

  const handleAnalyze = async (params) => {
    setIsLoading(true);
    setErrorMessage('');
    try {
      const result = await submitAnalysis(params);
      setActiveAnalysis(result);
      setActiveFilter('all');
      loadHistory();
      // Scroll smoothly to results
      window.scrollTo({ top: 0, behavior: 'smooth' });
    } catch (err) {
      setErrorMessage(err.message || 'Verification failed. Please review input and retry.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleSelectAnalysis = async (id) => {
    setIsLoading(true);
    setErrorMessage('');
    setShowHistory(false);
    try {
      const detail = await fetchAnalysisDetail(id);
      setActiveAnalysis(detail);
      setActiveFilter('all');
      window.scrollTo({ top: 0, behavior: 'smooth' });
    } catch (err) {
      setErrorMessage(err.message || 'Failed to retrieve analysis.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleDeleteAnalysis = async (id) => {
    if (!window.confirm('Are you sure you want to delete this analysis record?')) {
      return;
    }
    try {
      await deleteAnalysis(id);
      setHistoryList((prev) => prev.filter((item) => (item.id || item._id) !== id));
      if (activeAnalysis && (activeAnalysis.id === id || activeAnalysis.analysis_id === id)) {
        setActiveAnalysis(null);
      }
    } catch (err) {
      alert(`Deletion error: ${err.message}`);
    }
  };

  const handleReset = () => {
    setActiveAnalysis(null);
    setErrorMessage('');
    setActiveFilter('all');
  };

  // Filter claims
  const allClaims = activeAnalysis?.claims || [];
  const filteredClaims =
    activeFilter === 'all'
      ? allClaims
      : allClaims.filter((c) => c.assessment === activeFilter);

  return (
    <div className="app-container">
      <Navbar
        health={health}
        onToggleHistory={() => setShowHistory(!showHistory)}
        showHistory={showHistory}
        activeCount={historyList.length}
      />

      <main className="main-content">
        {errorMessage && (
          <div className="alert alert-error" role="alert">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="alert-icon">
              <circle cx="12" cy="12" r="10" />
              <line x1="12" y1="8" x2="12" y2="12" />
              <line x1="12" y1="16" x2="12.01" y2="16" />
            </svg>
            <div>
              <strong>Error Encountered:</strong> {errorMessage}
            </div>
          </div>
        )}

        {/* Input Interface */}
        {!activeAnalysis && !isLoading && (
          <ClaimInputTabs onAnalyze={handleAnalyze} isLoading={isLoading} />
        )}

        {/* Loading Progress State */}
        {isLoading && <LoadingProgress />}

        {/* Verification Results Dossier */}
        {activeAnalysis && !isLoading && (
          <section className="results-dossier" aria-label="Verification Dossier">
            <FilterSummary
              analysis={activeAnalysis}
              claims={allClaims}
              activeFilter={activeFilter}
              onSelectFilter={setActiveFilter}
              onReset={handleReset}
            />

            <div className="claims-container">
              {filteredClaims.length > 0 ? (
                filteredClaims.map((claim, idx) => (
                  <ClaimCard
                    key={claim.claim_id || claim.id || idx}
                    claim={claim}
                    index={idx}
                  />
                ))
              ) : (
                <div className="card">
                  <p style={{ textAlign: 'center', color: 'var(--color-slate-500)' }}>
                    No claims categorized under "{activeFilter}".
                  </p>
                </div>
              )}
            </div>
          </section>
        )}
      </main>

      {/* History Slide-over Drawer */}
      {showHistory && (
        <AnalysisHistory
          analyses={historyList}
          onSelectAnalysis={handleSelectAnalysis}
          onDeleteAnalysis={handleDeleteAnalysis}
          onClose={() => setShowHistory(false)}
          isLoading={historyLoading}
        />
      )}
    </div>
  );
}
