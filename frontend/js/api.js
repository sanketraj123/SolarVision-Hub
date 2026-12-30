const isLocalSplitDev =
  ['127.0.0.1', 'localhost'].includes(window.location.hostname) &&
  window.location.port === '5500';
const API_BASE = isLocalSplitDev ? 'http://127.0.0.1:8000' : '';
const TOKEN_KEY = 'solarToken';
const USER_KEY = 'solarUser';

function getToken() {
  return localStorage.getItem(TOKEN_KEY) || '';
}

function setSession(token, user) {
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(USER_KEY, user.email);
  localStorage.setItem('solarUserProfile', JSON.stringify(user));
}

function clearSession() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
  localStorage.removeItem('solarUserProfile');
}

function requireAuth() {
  if (!getToken()) {
    const page = window.location.pathname.includes('analyze') ? '?next=analyze' : '';
    window.location.href = '/pages/login.html' + page;
    return false;
  }
  return true;
}

function getUserUnits() {
  try {
    const user = JSON.parse(localStorage.getItem('solarUserProfile') || '{}');
    return {
      currency: user.currency_unit || 'INR (₹)',
      area: user.area_unit || 'Square metres (m²)',
      energy: user.energy_unit || 'kWh',
    };
  } catch {
    return {
      currency: 'INR (₹)',
      area: 'Square metres (m²)',
      energy: 'kWh',
    };
  }
}

const CURRENCY_CONFIG = {
  'INR (₹)': { symbol: '₹', pdfLabel: 'Rs. ', rate: 1, locale: 'en-IN' },
  'USD ($)': { symbol: '$', pdfLabel: '$', rate: 0.012, locale: 'en-US' },
  'EUR (€)': { symbol: '€', pdfLabel: 'EUR ', rate: 0.011, locale: 'en-US' },
  'GBP (£)': { symbol: '£', pdfLabel: 'GBP ', rate: 0.0095, locale: 'en-GB' },
};

function formatMoney(inrAmount, forPdf = false) {
  const { currency } = getUserUnits();
  const cfg = CURRENCY_CONFIG[currency] || CURRENCY_CONFIG['INR (₹)'];
  const converted = Math.round(Number(inrAmount || 0) * cfg.rate);
  const prefix = forPdf ? cfg.pdfLabel : cfg.symbol;
  return prefix + converted.toLocaleString(cfg.locale);
}

function formatArea(m2Amount, forPdf = false) {
  const { area } = getUserUnits();
  const val = Number(m2Amount || 0);
  if (area.includes('ft²')) {
    const sqft = val * 10.7639;
    return sqft.toFixed(1) + (forPdf ? ' sq ft' : ' ft²');
  }
  return val.toFixed(1) + (forPdf ? ' m2' : ' m²');
}

function formatEnergy(kwhAmount) {
  const { energy } = getUserUnits();
  const val = Number(kwhAmount || 0);
  if (energy === 'MWh') {
    return (val / 1000).toFixed(2) + ' MWh';
  }
  return Math.round(val).toLocaleString('en-IN') + ' kWh';
}

async function syncUserProfile() {
  if (!getToken()) return null;
  try {
    const user = await apiFetch('/api/profile');
    localStorage.setItem('solarUserProfile', JSON.stringify(user));
    return user;
  } catch {
    return null;
  }
}

async function apiFetch(path, options = {}) {
  const headers = Object.assign(
    { 'Content-Type': 'application/json' },
    options.headers || {}
  );
  const token = getToken();
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  const data = await response.json().catch(() => ({}));

  if (response.status === 401 && !path.startsWith('/api/auth/login')) {
    clearSession();
    const next = window.location.pathname.includes('analyze') ? '?next=analyze' : '';
    window.location.href = '/pages/login.html' + next;
    throw new Error(data.detail || 'Authentication required.');
  }

  if (!response.ok) {
    throw new Error(data.detail || data.error || `Request failed (${response.status})`);
  }

  return data;
}

async function logout() {
  const token = getToken();
  if (token) {
    try {
      await fetch(`${API_BASE}/api/auth/logout`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
      });
    } catch {
      // Clear local session even if backend is unreachable
    }
  }
  clearSession();
  window.location.href = '/pages/login.html';
}

function escapeHtml(value) {
  return String(value ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}
