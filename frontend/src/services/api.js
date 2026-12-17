/**
 * Evidence AI - Frontend API Service Client
 * Interfaces with backend endpoints with structured error handling.
 */

const API_BASE = '/api';

export async function fetchHealth() {
  const response = await fetch(`${API_BASE}/health`);
  if (!response.ok) {
    throw new Error(`Health check failed: ${response.statusText}`);
  }
  return response.json();
}

export async function submitAnalysis({ input_type, claim, article_url, article_text, refresh_cache = false }) {
  const payload = {
    input_type,
    claim: claim || undefined,
    article_url: article_url || undefined,
    article_text: article_text || undefined,
    refresh_cache,
  };

  const response = await fetch(`${API_BASE}/analyze`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });

  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.error || `Analysis request failed (${response.status})`);
  }
  return data;
}

export async function fetchAnalyses(limit = 15, skip = 0) {
  const response = await fetch(`${API_BASE}/analyses?limit=${limit}&skip=${skip}`);
  if (!response.ok) {
    throw new Error(`Failed to load analysis history (${response.status})`);
  }
  return response.json();
}

export async function fetchAnalysisDetail(analysisId) {
  const response = await fetch(`${API_BASE}/analyses/${encodeURIComponent(analysisId)}`);
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.error || `Failed to fetch analysis details (${response.status})`);
  }
  return data;
}

export async function deleteAnalysis(analysisId) {
  const response = await fetch(`${API_BASE}/analyses/${encodeURIComponent(analysisId)}`, {
    method: 'DELETE',
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.error || `Failed to delete analysis (${response.status})`);
  }
  return data;
}

export function getReportDownloadUrl(analysisId) {
  return `${API_BASE}/analyses/${encodeURIComponent(analysisId)}/report`;
}
