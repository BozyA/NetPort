// Thin fetch wrapper around the JayNet JSON API.
const API = (() => {
  async function request(method, path, body) {
    const opts = { method, headers: {} };
    if (body !== undefined) {
      opts.headers['Content-Type'] = 'application/json';
      opts.body = JSON.stringify(body);
    }
    const res = await fetch(path, opts);
    if (res.status === 401) {
      window.location.href = '/login';
      throw new Error('Unauthorized');
    }
    const text = await res.text();
    const data = text ? JSON.parse(text) : null;
    if (!res.ok) {
      const msg = (data && (data.detail || data.message)) || `Error ${res.status}`;
      throw new Error(typeof msg === 'string' ? msg : JSON.stringify(msg));
    }
    return data;
  }

  return {
    get: (p) => request('GET', p),
    post: (p, b) => request('POST', p, b),
    put: (p, b) => request('PUT', p, b),
    patch: (p, b) => request('PATCH', p, b),
    del: (p) => request('DELETE', p),

    // auth
    me: () => request('GET', '/api/auth/me'),
    logout: () => request('POST', '/api/auth/logout'),
    changePassword: (b) => request('POST', '/api/auth/password', b),

    // dashboard
    summary: () => request('GET', '/api/dashboard/summary'),

    // hotspot
    users: () => request('GET', '/api/users'),
    createUser: (b) => request('POST', '/api/users', b),
    updateUser: (id, b) => request('PATCH', `/api/users/${encodeURIComponent(id)}`, b),
    deleteUser: (id) => request('DELETE', `/api/users/${encodeURIComponent(id)}`),
    toggleUser: (id, enabled) =>
      request('POST', `/api/users/${encodeURIComponent(id)}/toggle?enabled=${enabled}`),
    profiles: () => request('GET', '/api/profiles'),
    active: () => request('GET', '/api/active'),
    disconnect: (id) => request('DELETE', `/api/active/${encodeURIComponent(id)}`),

    // vouchers
    genVouchers: (b) => request('POST', '/api/vouchers/generate', b),
    batches: () => request('GET', '/api/vouchers/batches'),
    batch: (id) => request('GET', `/api/vouchers/batches/${id}`),
    deleteBatch: (id, removeFromRouter) =>
      request('DELETE', `/api/vouchers/batches/${id}?remove_from_router=${!!removeFromRouter}`),

    // reports / settings
    sales: () => request('GET', '/api/reports/sales'),
    settings: () => request('GET', '/api/settings'),
    saveRouter: (b) => request('PUT', '/api/settings/router', b),
    testRouter: (b) => request('POST', '/api/settings/router/test', b),
    setDemo: (enabled) => request('POST', `/api/settings/demo-mode?enabled=${enabled}`),
  };
})();
