/* ============ UI 基础设施：选择器、格式化、弹窗、提示 ============ */
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const money = n => '¥' + Number(n || 0).toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const money0 = n => '¥' + Number(n || 0).toLocaleString('zh-CN');

const ABILITY = ['自理', '轻度失能', '中度失能', '重度失能'];
const ABILITY_CLS = ['green', 'blue', 'amber', 'red'];
const STATUS_CLS = {
  '待派单': 'amber', '已派单': 'blue', '已接单': 'indigo', '服务中': 'green',
  '已超时': 'red', '已完成': 'slate', '已结算': 'mint', '已取消': 'slate',
  '待评估': 'amber', '在服务': 'green', '停用': 'slate',
  '待响应': 'red', '已转派': 'amber', '已关闭': 'slate',
  '处理中': 'amber', '已对账': 'green', '差异挂起': 'red', '待对账': 'amber',
  '已核销': 'green', '部分核销': 'blue', '记账中': 'amber', '未付': 'amber', '已付': 'green'
};
const pill = (text, cls) => `<span class="pill ${cls || 'slate'}">${esc(text)}</span>`;
const statusPill = (s, late) => {
  const showLate = late && !String(s).includes('超时');
  return `<span class="pill ${late ? 'red' : (STATUS_CLS[s] || 'slate')}">${esc(showLate ? s + '·超时' : s)}</span>`;
};
const abilityPill = n => `<span class="pill ${ABILITY_CLS[n] || 'slate'}">${ABILITY[n] || '未评估'}</span>`;
const avatar = (name, cls = '') => `<span class="avatar ${cls}">${esc((name || '?').slice(0, 1))}</span>`;

function toast(msg, type = 'ok', ms = 2400) {
  let root = $('#toastRoot');
  if (!root) { root = document.createElement('div'); root.id = 'toastRoot'; root.className = 'toast-root'; document.body.appendChild(root); }
  const t = document.createElement('div');
  t.className = 'toast ' + (type === 'ok' ? '' : type);
  t.innerHTML = `<span class="ic">${type === 'ok' ? '✓' : type === 'err' ? '!' : 'i'}</span>${esc(msg)}`;
  root.appendChild(t);
  setTimeout(() => { t.classList.add('out'); setTimeout(() => t.remove(), 220); }, ms);
}

/* ---------------- 弹窗系统（支持全局 / 手机内 / 堆叠） ---------------- */
let _modalSeq = 0;
let _modalStack = [];
function modal(opts) {
  const o = Object.assign({ size: 'md', scope: 'global', closable: true, title: '', sub: '', body: '', footer: '', sheet: false }, opts);
  const id = 'md' + (++_modalSeq);
  // 未指定 scope 时：跟随已打开的弹层；否则按当前视图决定
  if (!opts.scope) {
    if (_modalStack.length) o.scope = _modalStack[_modalStack.length - 1].scope;
    else o.scope = (document.body.dataset.role && document.body.dataset.role !== 'admin') ? 'phone' : 'global';
  }
  const layer = o.scope === 'phone' ? $('#phoneLayer') : $('#modalRoot');
  if (!layer) return id;
  layer.classList.add('show');
  _modalStack.push({ id, scope: o.scope });

  const ov = document.createElement('div');
  ov.className = 'overlay ' + (o.scope === 'phone' ? 'inline' : '') + (o.sheet ? ' sheet' : '');
  ov.id = id;
  ov.innerHTML = `
    <div class="modal ${o.size}" role="dialog" aria-modal="true">
      ${o.title !== false ? `<div class="m-head">
        <div class="tt"><h2>${o.title}</h2>${o.sub ? `<p>${o.sub}</p>` : ''}</div>
        ${o.closable ? `<button class="x" onclick="closeModal('${id}')" aria-label="关闭">✕</button>` : ''}
      </div>` : ''}
      <div class="m-body">${o.body}</div>
      ${o.footer ? `<div class="m-foot">${o.footer}</div>` : ''}
    </div>`;
  ov.addEventListener('mousedown', e => { if (e.target === ov && o.closable) closeModal(id); });
  layer.appendChild(ov);
  if (o.onOpen) setTimeout(() => o.onOpen(id), 60);
  return id;
}

function closeModal(id) {
  if (id) {
    const el = document.getElementById(id);
    if (el) el.remove();
    _modalStack = _modalStack.filter(m => m.id !== id);
  } else {
    // 只关闭最上层（默认）
    const top = _modalStack.pop();
    if (top) {
      const el = document.getElementById(top.id);
      if (el) el.remove();
    }
  }
  ['#modalRoot', '#phoneLayer'].forEach(sel => {
    const l = $(sel);
    if (l && !l.querySelector('.overlay')) l.classList.remove('show');
  });
}

function closeAllModals() {
  _modalStack = [];
  const a = $('#modalRoot'); if (a) a.innerHTML = '';
  const b = $('#phoneLayer'); if (b) b.innerHTML = '';
  ['#modalRoot', '#phoneLayer'].forEach(sel => {
    const l = $(sel);
    if (l) l.classList.remove('show');
  });
}

// 顶部/手机内提示条（非阻塞）
function notice(text, type = 'info', icon = 'ⓘ') {
  return `<div class="notice ${type}"><span class="ic">${icon}</span><span>${text}</span></div>`;
}

function starsHTML(n = 0, size = '') {
  return `<span class="stars ${size}" data-stars="${n}">${[1, 2, 3, 4, 5].map(i => `<span class="${i <= n ? 'on' : ''}" onclick="setStars(this,${i})">★</span>`).join('')}</span>`;
}
function setStars(el, n) {
  const box = el.parentElement;
  box.dataset.stars = n;
  Array.from(box.children).forEach((c, i) => c.classList.toggle('on', i < n));
}

// 简易饼图/条形
function bars(values, labels, active) {
  const max = Math.max(...values, 1);
  return `<div class="bar-chart">${values.map((v, i) => `
    <div class="bc"><div class="bar ${i === active ? 'today' : ''}" style="height:${Math.round(v / max * 100)}%" title="${labels[i]} ${v}"></div><span>${labels[i]}</span></div>`).join('')}</div>`;
}

function field(label, input, hint, req) {
  return `<label class="field"><span>${label}${req && !label.includes('class="req"') ? ' <span class="req">*</span>' : ''}</span>${input}${hint ? `<i>${hint}</i>` : ''}</label>`;
}
