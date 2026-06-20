// App bootstrap: auth check, client-side router, top bar.
const App = (() => {
  const ROUTES = {
    dashboard: { title: 'Dashboard', render: Pages.dashboard },
    active: { title: 'Active Sessions', render: Pages.active },
    users: { title: 'Hotspot Users', render: Pages.users },
    profiles: { title: 'Profiles', render: Pages.profiles },
    vouchers: { title: 'Vouchers', render: Pages.vouchers },
    reports: { title: 'Reports', render: Pages.reports },
    settings: { title: 'Settings', render: Pages.settings },
  };

  function currentRoute() {
    const hash = location.hash.replace(/^#\//, '') || 'dashboard';
    return ROUTES[hash] ? hash : 'dashboard';
  }

  function setActiveNav(route) {
    document.querySelectorAll('#nav a').forEach((a) =>
      a.classList.toggle('active', a.dataset.route === route));
  }

  function navigate() {
    const route = currentRoute();
    const def = ROUTES[route];
    document.getElementById('pageTitle').textContent = def.title;
    setActiveNav(route);
    document.getElementById('sidebar').classList.remove('open');
    def.render();
  }

  async function refreshMode() {
    try {
      const s = await API.settings();
      const pill = document.getElementById('modePill');
      pill.className = `pill ${s.demo_mode ? 'demo' : 'live'}`;
      pill.textContent = s.demo_mode ? '● Demo mode' : '● Live router';
    } catch (_) { /* ignore */ }
  }

  async function boot() {
    let me;
    try { me = await API.me(); }
    catch (_) { window.location.href = '/login'; return; }

    document.getElementById('whoami').textContent = me.username;
    document.getElementById('avatar').textContent = (me.username[0] || 'A').toUpperCase();

    document.getElementById('logoutBtn').onclick = async () => {
      await API.logout().catch(() => {});
      window.location.href = '/login';
    };
    document.getElementById('menuBtn').onclick = () =>
      document.getElementById('sidebar').classList.toggle('open');

    window.addEventListener('hashchange', navigate);
    if (!location.hash) location.hash = '#/dashboard';
    refreshMode();
    navigate();
  }

  document.addEventListener('DOMContentLoaded', boot);
  return { refreshMode };
})();
