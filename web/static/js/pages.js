// Page renderers. Each returns void and fills #view.
const Pages = (() => {
  const view = () => document.getElementById('view');
  const loading = () => { view().innerHTML = '<div class="center-load"><div class="spinner"></div></div>'; };
  const e = UI.esc;
  let CURRENCY = '$';
  let PROFILE_CACHE = [];

  // ------------------------------------------------------------------ DASHBOARD
  async function dashboard() {
    loading();
    let d;
    try { d = await API.summary(); } catch (ex) { return errBox(ex.message); }
    CURRENCY = d.currency || '$';

    if (!d.connected) {
      view().innerHTML = `
        <div class="card" style="border-color:var(--danger)">
          <div class="card-head"><h3>Router not reachable</h3></div>
          <p style="color:var(--text-dim)">${e(d.error || 'Could not connect to the router.')}</p>
          <p class="hint" style="margin-top:10px">Check connection details under <a href="#/settings" style="color:var(--primary)">Settings</a>, or enable Demo Mode.</p>
        </div>`;
      return;
    }

    const r = d.router, s = d.stats, sales = d.sales;
    view().innerHTML = `
      <div class="grid cols-4" style="margin-bottom:18px">
        ${statCard('blue', '👥', 'Total Users', s.total_users, `${s.disabled_users} disabled`)}
        ${statCard('green', '⚡', 'Active Now', s.active_users, 'live sessions')}
        ${statCard('amber', '🎟', 'Vouchers', sales.vouchers_generated, `${sales.batches} batches`)}
        ${statCard('violet', '💰', 'Revenue', UI.money(CURRENCY, sales.potential_revenue), 'potential')}
      </div>
      <div class="grid cols-2">
        <div class="card">
          <div class="card-head"><h3>Router</h3><span class="tag">${e(r.board || 'MikroTik')}</span></div>
          ${kv('Identity', r.identity)}
          ${kv('RouterOS', r.version)}
          ${kv('Uptime', r.uptime)}
          <div style="margin-top:14px">
            <div class="stat"><span class="label">CPU Load</span></div>
            <div class="meter"><span style="width:${r.cpu_load}%"></span></div>
            <div class="hint">${r.cpu_load}%</div>
          </div>
          <div style="margin-top:12px">
            <div class="stat"><span class="label">Memory</span></div>
            <div class="meter"><span style="width:${r.mem_pct}%"></span></div>
            <div class="hint">${e(r.mem_used)} / ${e(r.mem_total)} (${r.mem_pct}%)</div>
          </div>
        </div>
        <div class="card">
          <div class="card-head"><h3>Quick actions</h3></div>
          <div style="display:flex;flex-direction:column;gap:10px">
            <button class="btn btn-primary" onclick="location.hash='#/users'">+ Add hotspot user</button>
            <button class="btn" onclick="location.hash='#/vouchers'">🎟 Generate vouchers</button>
            <button class="btn" onclick="location.hash='#/active'">⚡ View active sessions</button>
            <button class="btn" onclick="location.hash='#/reports'">📊 Sales report</button>
          </div>
          <p class="hint" style="margin-top:16px">
            Connection mode: <b>${d.demo_mode ? 'Demo (simulated)' : 'Live router'}</b> · backend <code>${e(d.backend)}</code>
          </p>
        </div>
      </div>`;
  }

  function statCard(color, ico, label, value, sub) {
    return `<div class="card"><div class="stat">
      <div style="display:flex;justify-content:space-between;align-items:flex-start">
        <span class="label">${e(label)}</span>
        <span class="stat-ico ${color}">${ico}</span>
      </div>
      <span class="value">${e(value)}</span>
      <span class="sub">${e(sub)}</span>
    </div></div>`;
  }
  function kv(k, v) {
    return `<div style="display:flex;justify-content:space-between;padding:7px 0;border-bottom:1px solid var(--border);font-size:13.5px">
      <span style="color:var(--text-dim)">${e(k)}</span><span>${e(v || '—')}</span></div>`;
  }
  function errBox(msg) {
    view().innerHTML = `<div class="card" style="border-color:var(--danger)"><p style="color:#ff9aa6">${e(msg)}</p></div>`;
  }

  // ------------------------------------------------------------------ USERS
  let usersData = [];
  async function users() {
    loading();
    try {
      [usersData, PROFILE_CACHE] = await Promise.all([API.users(), API.profiles()]);
    } catch (ex) { return errBox(ex.message); }
    renderUsers('');
  }

  function renderUsers(filter) {
    const f = filter.toLowerCase();
    const rows = usersData.filter(
      (u) => !f || u.name.toLowerCase().includes(f) || (u.comment || '').toLowerCase().includes(f) || u.profile.toLowerCase().includes(f)
    );
    view().innerHTML = `
      <div class="toolbar">
        <div class="search"><span class="ico">🔍</span>
          <input class="input" id="userSearch" placeholder="Search users…" value="${e(filter)}" /></div>
        <div class="spacer"></div>
        <button class="btn" id="refreshUsers">↻ Refresh</button>
        <button class="btn btn-primary" id="addUser">+ Add user</button>
      </div>
      ${rows.length === 0
        ? `<div class="card"><div class="empty"><div class="big">👤</div>No users found.</div></div>`
        : `<div class="table-wrap"><table>
            <thead><tr>
              <th>User</th><th>Password</th><th>Profile</th><th>Status</th>
              <th>Uptime</th><th>Data Used</th><th>Comment</th><th></th>
            </tr></thead>
            <tbody>${rows.map(userRow).join('')}</tbody>
          </table></div>`}`;

    document.getElementById('userSearch').addEventListener('input', (ev) => {
      const pos = ev.target.value;
      renderUsers(pos);
      const inp = document.getElementById('userSearch');
      inp.focus(); inp.setSelectionRange(pos.length, pos.length);
    });
    document.getElementById('refreshUsers').onclick = users;
    document.getElementById('addUser').onclick = () => userModal(null);
    view().querySelectorAll('[data-edit]').forEach((b) =>
      (b.onclick = () => userModal(usersData.find((u) => u.id === b.dataset.edit))));
    view().querySelectorAll('[data-del]').forEach((b) =>
      (b.onclick = () => delUser(usersData.find((u) => u.id === b.dataset.del))));
    view().querySelectorAll('[data-toggle]').forEach((b) =>
      (b.onclick = () => toggleUser(usersData.find((u) => u.id === b.dataset.toggle))));
  }

  function userRow(u) {
    return `<tr>
      <td><b>${e(u.name)}</b></td>
      <td class="mono">${e(u.password || '—')}</td>
      <td><span class="tag">${e(u.profile)}</span></td>
      <td><span class="badge ${u.disabled ? 'off' : 'on'}">${u.disabled ? 'Disabled' : 'Active'}</span></td>
      <td>${e(u.uptime || '—')}</td>
      <td>${e(u.bytes_total)}</td>
      <td style="color:var(--text-dim)">${e(u.comment || '')}</td>
      <td><div class="row-actions">
        <button class="icon-btn" data-toggle="${e(u.id)}" title="${u.disabled ? 'Enable' : 'Disable'}">${u.disabled ? '▶' : '⏸'}</button>
        <button class="icon-btn" data-edit="${e(u.id)}" title="Edit">✎</button>
        <button class="icon-btn danger" data-del="${e(u.id)}" title="Delete">🗑</button>
      </div></td>
    </tr>`;
  }

  function profileOptions(selected) {
    const names = PROFILE_CACHE.length ? PROFILE_CACHE.map((p) => p.name) : ['default'];
    return names.map((n) => `<option value="${e(n)}" ${n === selected ? 'selected' : ''}>${e(n)}</option>`).join('');
  }

  function userModal(u) {
    const isEdit = !!u;
    UI.modal({
      title: isEdit ? `Edit user · ${u.name}` : 'Add hotspot user',
      body: `
        <div class="field"><label>Username</label>
          <input class="input" id="f_name" value="${e(u?.name || '')}" ${isEdit ? 'disabled' : ''} /></div>
        <div class="grid-2">
          <div class="field"><label>Password</label>
            <input class="input" id="f_pass" value="${e(u?.password || '')}" /></div>
          <div class="field"><label>Profile</label>
            <select class="input" id="f_profile">${profileOptions(u?.profile || 'default')}</select></div>
        </div>
        <div class="grid-2">
          <div class="field"><label>Time limit (uptime)</label>
            <input class="input" id="f_limit" placeholder="e.g. 1h, 1d, 1w" value="${e(u?.limit_uptime || '')}" /></div>
          <div class="field"><label>Comment</label>
            <input class="input" id="f_comment" value="${e(u?.comment || '')}" /></div>
        </div>
        <label class="check"><input type="checkbox" id="f_disabled" ${u?.disabled ? 'checked' : ''}/> Disabled</label>`,
      footer: `<button class="btn btn-ghost" data-close>Cancel</button>
               <button class="btn btn-primary" id="saveUser">${isEdit ? 'Save changes' : 'Create user'}</button>`,
    });
    document.getElementById('saveUser').onclick = async () => {
      const payload = {
        password: document.getElementById('f_pass').value,
        profile: document.getElementById('f_profile').value,
        limit_uptime: document.getElementById('f_limit').value,
        comment: document.getElementById('f_comment').value,
        disabled: document.getElementById('f_disabled').checked,
      };
      try {
        if (isEdit) {
          await API.updateUser(u.id, payload);
          UI.toast('User updated');
        } else {
          payload.name = document.getElementById('f_name').value.trim();
          if (!payload.name) return UI.toast('Username is required', 'error');
          await API.createUser(payload);
          UI.toast('User created');
        }
        UI.closeModal();
        users();
      } catch (ex) { UI.toast(ex.message, 'error'); }
    };
  }

  async function delUser(u) {
    if (!(await UI.confirm(`Delete user "${u.name}"? This removes it from the router.`, { okText: 'Delete' }))) return;
    try { await API.deleteUser(u.id); UI.toast('User deleted'); users(); }
    catch (ex) { UI.toast(ex.message, 'error'); }
  }
  async function toggleUser(u) {
    try { await API.toggleUser(u.id, u.disabled); UI.toast(u.disabled ? 'User enabled' : 'User disabled'); users(); }
    catch (ex) { UI.toast(ex.message, 'error'); }
  }

  // ------------------------------------------------------------------ PROFILES
  async function profiles() {
    loading();
    let data;
    try { data = await API.profiles(); } catch (ex) { return errBox(ex.message); }
    PROFILE_CACHE = data;
    view().innerHTML = `
      <div class="toolbar"><h3 style="font-size:15px">Hotspot user profiles</h3>
        <div class="spacer"></div><span class="hint">Profiles are managed in RouterOS / Winbox</span></div>
      ${data.length === 0
        ? `<div class="card"><div class="empty"><div class="big">▤</div>No profiles found.</div></div>`
        : `<div class="grid cols-3">${data.map((p) => `
            <div class="card">
              <div class="card-head"><h3>${e(p.name)}</h3><span class="tag">${e(p.shared_users)} shared</span></div>
              ${kv('Rate limit', p.rate_limit || 'unlimited')}
            </div>`).join('')}</div>`}`;
  }

  // ------------------------------------------------------------------ ACTIVE
  async function active() {
    loading();
    let data;
    try { data = await API.active(); } catch (ex) { return errBox(ex.message); }
    view().innerHTML = `
      <div class="toolbar"><h3 style="font-size:15px">Active sessions (${data.length})</h3>
        <div class="spacer"></div><button class="btn" id="refreshActive">↻ Refresh</button></div>
      ${data.length === 0
        ? `<div class="card"><div class="empty"><div class="big">💤</div>No active sessions right now.</div></div>`
        : `<div class="table-wrap"><table>
            <thead><tr><th>User</th><th>IP Address</th><th>MAC</th><th>Uptime</th><th>↓ In</th><th>↑ Out</th><th>Login</th><th></th></tr></thead>
            <tbody>${data.map((a) => `<tr>
              <td><b>${e(a.user)}</b></td><td class="mono">${e(a.address)}</td>
              <td class="mono">${e(a.mac_address)}</td><td>${e(a.uptime)}</td>
              <td>${e(a.bytes_in)}</td><td>${e(a.bytes_out)}</td>
              <td><span class="badge muted">${e(a.login_by)}</span></td>
              <td><button class="icon-btn danger" data-kick="${e(a.id)}" title="Disconnect">⏏</button></td>
            </tr>`).join('')}</tbody></table></div>`}`;
    document.getElementById('refreshActive').onclick = active;
    view().querySelectorAll('[data-kick]').forEach((b) => (b.onclick = async () => {
      if (!(await UI.confirm('Disconnect this session?', { okText: 'Disconnect' }))) return;
      try { await API.disconnect(b.dataset.kick); UI.toast('Session disconnected'); active(); }
      catch (ex) { UI.toast(ex.message, 'error'); }
    }));
  }

  // ------------------------------------------------------------------ VOUCHERS
  async function vouchers() {
    loading();
    let batches;
    try { [batches, PROFILE_CACHE] = await Promise.all([API.batches(), API.profiles()]); }
    catch (ex) { return errBox(ex.message); }
    view().innerHTML = `
      <div class="toolbar">
        <h3 style="font-size:15px">Voucher batches</h3>
        <div class="spacer"></div>
        <button class="btn btn-primary" id="genBtn">🎟 Generate vouchers</button>
      </div>
      ${batches.length === 0
        ? `<div class="card"><div class="empty"><div class="big">🎟</div>No voucher batches yet.<br/><span class="hint">Generate your first batch to start selling access.</span></div></div>`
        : `<div class="table-wrap"><table>
            <thead><tr><th>Batch</th><th>Profile</th><th>Qty</th><th>Price</th><th>Value</th><th>Created</th><th>By</th><th></th></tr></thead>
            <tbody>${batches.map((b) => `<tr>
              <td class="mono">#${e(b.batch_code)}</td>
              <td><span class="tag">${e(b.profile)}</span></td>
              <td>${b.count}</td>
              <td>${UI.money(CURRENCY, b.price)}</td>
              <td><b>${UI.money(CURRENCY, b.total_value)}</b></td>
              <td>${UI.fmtDate(b.created_at)}</td>
              <td style="color:var(--text-dim)">${e(b.created_by)}</td>
              <td><div class="row-actions">
                <button class="icon-btn" data-print="${b.id}" title="Print">🖨</button>
                <button class="icon-btn danger" data-delb="${b.id}" title="Delete batch">🗑</button>
              </div></td>
            </tr>`).join('')}</tbody></table></div>`}`;
    document.getElementById('genBtn').onclick = voucherModal;
    view().querySelectorAll('[data-print]').forEach((b) => (b.onclick = () => printBatch(b.dataset.print)));
    view().querySelectorAll('[data-delb]').forEach((b) => (b.onclick = () => delBatch(b.dataset.delb)));
  }

  function voucherModal() {
    UI.modal({
      title: 'Generate vouchers',
      wide: true,
      body: `
        <div class="grid-2">
          <div class="field"><label>Profile</label><select class="input" id="v_profile">${profileOptions('default')}</select></div>
          <div class="field"><label>Quantity</label><input class="input" id="v_qty" type="number" min="1" max="500" value="10" /></div>
        </div>
        <div class="grid-2">
          <div class="field"><label>Price each (${e(CURRENCY)})</label><input class="input" id="v_price" type="number" min="0" step="0.01" value="0" /></div>
          <div class="field"><label>Time limit (uptime)</label><input class="input" id="v_limit" placeholder="e.g. 1h, 1d, 1w" /></div>
        </div>
        <div class="grid-2">
          <div class="field"><label>Code length</label><input class="input" id="v_len" type="number" min="3" max="16" value="6" /></div>
          <div class="field"><label>Character type</label>
            <select class="input" id="v_chars">
              <option value="lower">Lowercase (abc)</option>
              <option value="upper">Uppercase (ABC)</option>
              <option value="numbers">Numbers (123)</option>
              <option value="mixed">Mixed (aB3)</option>
            </select></div>
        </div>
        <div class="grid-2">
          <div class="field"><label>Prefix (optional)</label><input class="input" id="v_prefix" placeholder="e.g. WIFI-" /></div>
          <div class="field"><label>Comment / label</label><input class="input" id="v_comment" placeholder="e.g. June batch" /></div>
        </div>
        <label class="check"><input type="checkbox" id="v_same" checked/> Username = Password (single-code voucher)</label>`,
      footer: `<button class="btn btn-ghost" data-close>Cancel</button>
               <button class="btn btn-primary" id="doGen">Generate</button>`,
    });
    document.getElementById('doGen').onclick = async () => {
      const payload = {
        profile: document.getElementById('v_profile').value,
        quantity: parseInt(document.getElementById('v_qty').value, 10) || 1,
        price: parseFloat(document.getElementById('v_price').value) || 0,
        limit_uptime: document.getElementById('v_limit').value,
        length: parseInt(document.getElementById('v_len').value, 10) || 6,
        char_type: document.getElementById('v_chars').value,
        prefix: document.getElementById('v_prefix').value,
        comment: document.getElementById('v_comment').value,
        same_user_pass: document.getElementById('v_same').checked,
      };
      const btn = document.getElementById('doGen');
      btn.disabled = true; btn.textContent = 'Generating…';
      try {
        const r = await API.genVouchers(payload);
        UI.closeModal();
        UI.toast(`Generated ${r.generated} vouchers`);
        await vouchers();
        printBatch(r.batch_id);
      } catch (ex) { UI.toast(ex.message, 'error'); btn.disabled = false; btn.textContent = 'Generate'; }
    };
  }

  async function printBatch(id) {
    let b;
    try { b = await API.batch(id); } catch (ex) { return UI.toast(ex.message, 'error'); }
    const cur = b.currency || CURRENCY;
    const cards = b.vouchers.map((v) => `
      <div class="voucher">
        <div class="v-brand">JayNet WiFi</div>
        <div class="v-code">${e(v.username)}</div>
        ${v.username !== v.password ? `<div class="v-meta">pass: ${e(v.password)}</div>` : ''}
        <div class="v-meta">${e(b.profile)}${b.price ? ' · ' + UI.money(cur, b.price) : ''}</div>
        ${b.dns_name ? `<div class="v-meta">${e(b.dns_name)}</div>` : ''}
      </div>`).join('');
    UI.modal({
      title: `Batch #${b.batch_code} · ${b.vouchers.length} vouchers`,
      wide: true,
      body: `<div id="printArea"><div class="voucher-grid">${cards}</div></div>`,
      footer: `<button class="btn btn-ghost" data-close>Close</button>
               <button class="btn btn-primary" id="doPrint">🖨 Print</button>`,
    });
    document.getElementById('doPrint').onclick = () => window.print();
  }

  async function delBatch(id) {
    const removeToo = await UI.confirm(
      'Delete this batch from JayNet records? Click Cancel to keep it.\n\nTo ALSO remove these users from the router, use the toggle in the next dialog.',
      { okText: 'Continue' }
    );
    if (!removeToo) return;
    UI.modal({
      title: 'Delete batch',
      body: `<label class="check"><input type="checkbox" id="rmRouter"/> Also delete these users from the router</label>
             <p class="hint" style="margin-top:10px">Unchecked: only removes the local record &amp; voucher list.</p>`,
      footer: `<button class="btn btn-ghost" data-close>Cancel</button>
               <button class="btn btn-danger" id="confirmDelB">Delete batch</button>`,
    });
    document.getElementById('confirmDelB').onclick = async () => {
      const rm = document.getElementById('rmRouter').checked;
      try { await API.deleteBatch(id, rm); UI.closeModal(); UI.toast('Batch deleted'); vouchers(); }
      catch (ex) { UI.toast(ex.message, 'error'); }
    };
  }

  // ------------------------------------------------------------------ REPORTS
  async function reports() {
    loading();
    let d;
    try { d = await API.sales(); } catch (ex) { return errBox(ex.message); }
    const cur = d.currency;
    const maxDaily = Math.max(1, ...d.daily.map((x) => x.value));
    view().innerHTML = `
      <div class="grid cols-3" style="margin-bottom:18px">
        ${statCard('amber', '🎟', 'Total Vouchers', d.totals.vouchers, `${d.totals.batches} batches`)}
        ${statCard('violet', '💰', 'Total Value', UI.money(cur, d.totals.value), 'all batches')}
        ${statCard('green', '📦', 'Batches', d.totals.batches, 'generated')}
      </div>
      <div class="grid cols-2">
        <div class="card">
          <div class="card-head"><h3>Sales by profile</h3></div>
          ${d.by_profile.length === 0 ? '<p class="hint">No data yet.</p>' :
            `<div class="table-wrap"><table><thead><tr><th>Profile</th><th>Count</th><th>Value</th></tr></thead>
              <tbody>${d.by_profile.map((p) => `<tr><td><span class="tag">${e(p.profile)}</span></td><td>${p.count}</td><td><b>${UI.money(cur, p.value)}</b></td></tr>`).join('')}</tbody></table></div>`}
        </div>
        <div class="card">
          <div class="card-head"><h3>Recent activity (last 30 days)</h3></div>
          ${d.daily.length === 0 ? '<p class="hint">No data yet.</p>' :
            d.daily.map((x) => `
              <div style="margin-bottom:9px">
                <div style="display:flex;justify-content:space-between;font-size:13px;margin-bottom:3px">
                  <span style="color:var(--text-dim)">${e(x.date)}</span>
                  <span>${x.count} · <b>${UI.money(cur, x.value)}</b></span>
                </div>
                <div class="meter"><span style="width:${(x.value / maxDaily) * 100}%"></span></div>
              </div>`).join('')}
        </div>
      </div>`;
  }

  // ------------------------------------------------------------------ SETTINGS
  async function settings() {
    loading();
    let s;
    try { s = await API.settings(); } catch (ex) { return errBox(ex.message); }
    const r = s.router || {};
    view().innerHTML = `
      <div class="grid cols-2">
        <div class="card">
          <div class="card-head"><h3>MikroTik connection</h3>
            <span class="pill ${s.demo_mode ? 'demo' : 'live'}">${s.demo_mode ? 'Demo mode' : 'Live'}</span></div>
          <div class="grid-2">
            <div class="field"><label>Name</label><input class="input" id="r_name" value="${e(r.name || 'MikroTik')}" /></div>
            <div class="field"><label>Host / IP</label><input class="input" id="r_host" value="${e(r.host || '')}" placeholder="192.168.88.1" /></div>
          </div>
          <div class="grid-2">
            <div class="field"><label>API username</label><input class="input" id="r_user" value="${e(r.username || '')}" placeholder="admin" /></div>
            <div class="field"><label>API password</label><input class="input" id="r_pass" type="password" placeholder="${r.has_password ? '•••••• (unchanged)' : ''}" /></div>
          </div>
          <div class="grid-2">
            <div class="field"><label>API port</label><input class="input" id="r_port" type="number" value="${e(r.port || 8728)}" /></div>
            <div class="field"><label>Currency symbol</label><input class="input" id="r_cur" value="${e(r.currency || '$')}" /></div>
          </div>
          <div class="grid-2">
            <div class="field"><label>Hotspot DNS (for vouchers)</label><input class="input" id="r_dns" value="${e(r.dns_name || '')}" placeholder="wifi.login" /></div>
            <div class="field"><label>Use SSL (api-ssl 8729)</label>
              <select class="input" id="r_ssl"><option value="false" ${!r.use_ssl ? 'selected' : ''}>No</option><option value="true" ${r.use_ssl ? 'selected' : ''}>Yes</option></select></div>
          </div>
          <div style="display:flex;gap:10px;margin-top:6px">
            <button class="btn" id="testBtn">Test connection</button>
            <button class="btn btn-primary" id="saveBtn">Save</button>
          </div>
          <div class="alert" id="testResult" style="margin-top:14px"></div>
          <p class="hint" style="margin-top:12px">Enable the API service on RouterOS: <code class="mono">/ip service enable api</code></p>
        </div>

        <div>
          <div class="card" style="margin-bottom:18px">
            <div class="card-head"><h3>Demo mode</h3></div>
            <p class="hint" style="margin-bottom:12px">When on, JayNet uses simulated data so you can explore the UI without a router.</p>
            <label class="check"><input type="checkbox" id="demoToggle" ${s.demo_mode ? 'checked' : ''}/> Use demo / simulated data</label>
          </div>
          <div class="card">
            <div class="card-head"><h3>Change admin password</h3></div>
            <div class="field"><label>Current password</label><input class="input" id="p_cur" type="password" /></div>
            <div class="field"><label>New password</label><input class="input" id="p_new" type="password" /></div>
            <button class="btn btn-primary" id="pwBtn">Update password</button>
          </div>
        </div>
      </div>`;

    const collect = () => ({
      name: val('r_name'), host: val('r_host'), username: val('r_user'),
      password: val('r_pass'), port: parseInt(val('r_port'), 10) || 8728,
      use_ssl: val('r_ssl') === 'true', dns_name: val('r_dns'), currency: val('r_cur') || '$',
    });

    document.getElementById('saveBtn').onclick = async () => {
      try { await API.saveRouter(collect()); UI.toast('Settings saved'); settings(); }
      catch (ex) { UI.toast(ex.message, 'error'); }
    };
    document.getElementById('testBtn').onclick = async () => {
      const box = document.getElementById('testResult');
      box.className = 'alert show'; box.textContent = 'Testing…';
      try {
        const res = await API.testRouter(collect());
        box.className = 'alert alert-ok show';
        box.innerHTML = `Connected to <b>${e(res.identity)}</b> — ${e(res.board)} · RouterOS ${e(res.version)}`;
      } catch (ex) {
        box.className = 'alert alert-error show';
        box.textContent = ex.message;
      }
    };
    document.getElementById('demoToggle').onchange = async (ev) => {
      try { await API.setDemo(ev.target.checked); UI.toast(`Demo mode ${ev.target.checked ? 'on' : 'off'}`); App.refreshMode(); }
      catch (ex) { UI.toast(ex.message, 'error'); ev.target.checked = !ev.target.checked; }
    };
    document.getElementById('pwBtn').onclick = async () => {
      try {
        await API.changePassword({ current_password: val('p_cur'), new_password: val('p_new') });
        UI.toast('Password updated'); document.getElementById('p_cur').value = ''; document.getElementById('p_new').value = '';
      } catch (ex) { UI.toast(ex.message, 'error'); }
    };
  }

  const val = (id) => document.getElementById(id).value;

  return { dashboard, users, profiles, active, vouchers, reports, settings };
})();
