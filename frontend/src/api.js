const API_BASE = '';

async function request(path, options = {}) {
  console.log(`[REQUEST] ENTER request for ${path}`)
  const headers = {
    'Content-Type': 'application/json',
    ...options.headers,
  };

  const token = localStorage.getItem('access_token');
  if (token) headers['Authorization'] = `Bearer ${token}`;

  console.log(`[API] ${options.method || 'GET'} ${path} START`, options.body ? JSON.parse(options.body) : '');
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
    credentials: 'include',
  });
  console.log(`[API] ${options.method || 'GET'} ${path} RESPONSE ${response.status}`);

  if (response.status === 401) {
    const refreshed = await refreshToken();
    if (refreshed) {
      headers['Authorization'] = `Bearer ${localStorage.getItem('access_token')}`;
      return fetch(`${API_BASE}${path}`, { ...options, headers, credentials: 'include' });
    } else {
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      window.location.href = '/#welcome';
      throw new Error('Unauthorized');
    }
  }

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Request failed' }));
    console.error(`[API] Error ${response.status} for ${path}:`, error);
    throw new Error(error.detail || `HTTP ${response.status}`);
  }

  if (response.status === 204) return null;
  const data = await response.json();
  console.log(`[API] ${options.method || 'GET'} ${path} DATA:`, data);
  return data;
}

// Test function to bypass service worker
async function testDirectFetch(path, options = {}) {
  const headers = {
    'Content-Type': 'application/json',
    ...options.headers,
  };

  const token = localStorage.getItem('access_token');
  if (token) headers['Authorization'] = `Bearer ${token}`;

  console.log(`[DIRECT FETCH] ${options.method || 'GET'} ${path}`);
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
    credentials: 'include',
  });
  console.log(`[DIRECT FETCH] Response ${response.status} for ${path}`);

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Request failed' }));
    console.error(`[DIRECT FETCH] Error ${response.status} for ${path}:`, error);
    throw new Error(error.detail || `HTTP ${response.status}`);
  }

  if (response.status === 204) return null;
  const data = await response.json();
  console.log(`[DIRECT FETCH] Data for ${path}:`, data);
  return data;
}

async function refreshToken() {
  const refreshToken = localStorage.getItem('refresh_token');
  if (!refreshToken) return false;

  try {
    const response = await fetch(`${API_BASE}/auth/refresh`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
    if (!response.ok) return false;
    const data = await response.json();
    localStorage.setItem('access_token', data.access_token);
    return true;
  } catch {
    return false;
  }
}

export const api = {
  auth: {
    quickStart: (data) => request('/auth/quick-start', { method: 'POST', body: JSON.stringify(data) }),
    deviceSecret: (data) => request('/auth/device-secret', { method: 'POST', body: JSON.stringify(data) }),
    recover: (data) => request('/auth/recover', { method: 'POST', body: JSON.stringify(data) }),
    me: () => request('/auth/me'),
    logout: () => request('/auth/logout', { method: 'POST' }),
    deleteMe: () => request('/auth/me', { method: 'DELETE' }),
  },
  profile: {
    get: () => request('/profile'),
    create: (data) => request('/profile', { method: 'POST', body: JSON.stringify(data) }),
    update: (data) => request('/profile', { method: 'PATCH', body: JSON.stringify(data) }),
    delete: () => request('/profile', { method: 'DELETE' }),
    getWithScore: (userId) => request(`/profile/${userId}`),
  },
  emotional: {
    get: () => request('/emotional'),
    create: (data) => request('/emotional', { method: 'POST', body: JSON.stringify(data) }),
    update: (data) => request('/emotional', { method: 'PATCH', body: JSON.stringify(data) }),
    delete: () => request('/emotional', { method: 'DELETE' }),
    triggerMatching: () => request('/emotional/trigger-matching', { method: 'POST' }),
  },
  preferences: {
    get: () => request('/preferences'),
    create: (data) => request('/preferences', { method: 'POST', body: JSON.stringify(data) }),
    update: (data) => request('/preferences', { method: 'PATCH', body: JSON.stringify(data) }),
  },
  feed: {
    get: (params = {}) => {
      const qs = new URLSearchParams(params).toString();
      return request(`/feed${qs ? '?' + qs : ''}`);
    },
    preview: (userId) => request(`/feed/${userId}/preview`),
  },
  swipe: {
    swipe: (data) => request('/swipe', { method: 'POST', body: JSON.stringify(data) }),
    history: (params = {}) => request(`/swipe/history?${new URLSearchParams(params)}`),
  },
  matches: {
    list: () => request('/matches'),
    unmatch: (matchId) => request('/matches/unmatch', { method: 'POST', body: JSON.stringify({ match_id: matchId }) }),
    get: (matchId) => request(`/matches/${matchId}`),
  },
  block: {
    block: (data) => request('/block', { method: 'POST', body: JSON.stringify(data) }),
    unblock: (userId) => request(`/block/${userId}`, { method: 'DELETE' }),
    list: () => request('/block'),
  },
  report: {
    report: (data) => request('/report', { method: 'POST', body: JSON.stringify(data) }),
  },
  seed: (count = 30) => request('/api/seed', { method: 'POST', body: JSON.stringify({ count }) }),
};