// UI helpers: toasts, modals, escaping, formatting.
const UI = (() => {
  function esc(s) {
    return String(s ?? '').replace(/[&<>"']/g, (c) => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
    }[c]));
  }

  function toast(msg, type = 'ok') {
    const wrap = document.getElementById('toasts');
    const el = document.createElement('div');
    el.className = `toast ${type === 'error' ? 'err' : type === 'ok' ? 'ok' : ''}`;
    el.textContent = msg;
    wrap.appendChild(el);
    setTimeout(() => {
      el.style.opacity = '0';
      el.style.transition = 'opacity .3s';
      setTimeout(() => el.remove(), 300);
    }, 3200);
  }

  // Modal: pass {title, body(html), footer(html), wide}. Returns root element.
  function modal({ title, body, footer = '', wide = false }) {
    const root = document.getElementById('modalRoot');
    root.innerHTML = `
      <div class="modal ${wide ? 'lg' : ''}">
        <div class="modal-head">
          <h3>${esc(title)}</h3>
          <button class="icon-btn" data-close>✕</button>
        </div>
        <div class="modal-body">${body}</div>
        ${footer ? `<div class="modal-foot">${footer}</div>` : ''}
      </div>`;
    root.classList.add('show');
    root.querySelectorAll('[data-close]').forEach((b) =>
      b.addEventListener('click', closeModal)
    );
    root.onclick = (e) => { if (e.target === root) closeModal(); };
    return root;
  }

  function closeModal() {
    const root = document.getElementById('modalRoot');
    root.classList.remove('show');
    root.innerHTML = '';
  }

  function confirm(message, { danger = true, okText = 'Confirm' } = {}) {
    return new Promise((resolve) => {
      modal({
        title: 'Please confirm',
        body: `<p style="color:var(--text-dim);font-size:14px">${esc(message)}</p>`,
        footer: `
          <button class="btn btn-ghost" data-close>Cancel</button>
          <button class="btn ${danger ? 'btn-danger' : 'btn-primary'}" id="confirmOk">${esc(okText)}</button>`,
      });
      document.getElementById('confirmOk').onclick = () => { closeModal(); resolve(true); };
      const root = document.getElementById('modalRoot');
      const prev = root.onclick;
      root.onclick = (e) => { if (e.target === root) { closeModal(); resolve(false); } };
    });
  }

  function fmtDate(iso) {
    if (!iso) return '';
    const d = new Date(iso);
    return d.toLocaleString(undefined, {
      year: 'numeric', month: 'short', day: 'numeric',
      hour: '2-digit', minute: '2-digit',
    });
  }

  function money(cur, n) {
    return `${cur}${Number(n || 0).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  }

  return { esc, toast, modal, closeModal, confirm, fmtDate, money };
})();
