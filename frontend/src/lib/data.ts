/**
 * Data fetching layer.
 *
 * In static/GitHub Pages mode: reads from /data/*.json
 * In live mode: fetches from the FastAPI backend API
 */

const API_BASE = process.env.NEXT_PUBLIC_API_URL || '';
const IS_STATIC = !process.env.NEXT_PUBLIC_API_URL;

async function fetchJSON(path: string) {
  const url = IS_STATIC ? `${API_BASE}/data/${path}` : `${API_BASE}/api/${path}`;
  const res = await fetch(url);
  if (!res.ok) throw new Error(`Failed to fetch ${url}: ${res.status}`);
  return res.json();
}

export async function fetchPowerData() {
  return fetchJSON('power.json');
}

export async function fetchGPUSpotData() {
  return fetchJSON('gpu_spot.json');
}

export async function fetchTokenPricingData() {
  return fetchJSON('token_pricing.json');
}

export async function fetchBandwidthData() {
  return fetchJSON('bandwidth.json');
}

export async function fetchScoreHistory() {
  return fetchJSON('score_history.json');
}

export async function fetchCurrentScore() {
  return fetchJSON('current_score.json');
}

export async function fetchAlerts() {
  return fetchJSON('alerts.json');
}

export async function fetchQuarterlyFinancials() {
  return fetchJSON('quarterly_financials.json');
}

export async function fetchLaborData() {
  return fetchJSON('labor.json');
}

export async function fetchConnectorStatus() {
  return fetchJSON('connector_status.json');
}
