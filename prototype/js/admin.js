/* ============================================================
   管理端：总览 / 工单 / 资源 / 档案 / 告警 / 结算 / 投诉 / 报表 / 配置 / 权限
   ============================================================ */
const A = {
  role: 'dispatcher',
  page: 'dashboard',
  orderFilter: 'all',
  elderFilter: 'all',
  orderKeyword: '',
  alertTab: 'open',
  selectedProvider: 'PV-01',
  tab: {}
};

const MENU = [
  ['dashboard', '总览工作台', '◧'],
  ['orders', '工单管理', '☰'],
  ['resources', '服务资源', '⚒'],
  ['elders', '老人档案', '♟'],
  ['alerts', '告警中心', '⚠'],
  ['settle', '结算对账', '￥'],
  ['complaints', '投诉回访', '✎'],
  ['reports', '统计报表', '▤'],
  ['config', '配置中心', '⚙'],
  ['audit', '权限与审计', '🔒']
];

const ROLE_INFO = {
  dispatcher: { name: '张敏', label: '平台调度员', avatar: '张' },
  grid: { name: '周敏', label: '社区网格员', avatar: '周' },
  assessor: { name: '王静', label: '持证评估员', avatar: '王' },
  supervisor: { name: '张莉', label: '民政监管员', avatar: '张' },
  sysadmin: { name: '陈昊', label: '系统管理员', avatar: '陈' }
};

const PERM = {
  dispatcher: ['dashboard', 'orders', 'resources', 'elders', 'alerts', 'reports'],
  grid: ['dashboard', 'orders', 'elders', 'alerts'],
  assessor: ['dashboard', 'orders', 'elders', 'resources'],
  supervisor: ['dashboard', 'orders', 'elders', 'settle', 'complaints', 'reports', 'audit'],
  sysadmin: MENU.map(m => m[0])
};

const PERM_MATRIX = {
  '系统管理员': ['管', '管', '管', '管', '管', '管', '管', '管', '管'],
  '调度员': ['读', '读', '管', '管', '编', '读', '读', '读', '管'],
  '网格员': ['编', '读', '编', '—', '—', '读', '—', '读', '编'],
  '评估员': ['读', '编', '—', '编', '编', '—', '读', '—', '—'],
  '护理员': ['读', '读', '—', '读', '编', '—', '—', '—', '—'],
  '民政监管': ['读', '读', '读', '读', '读', '读', '读', '读', '管']
};
const PERM_MODULES = ['建档', '评估', '受理', '派单', '签到', '账单', '结算', '告警', '报表'];

// 派单 / 催单 / 改派属于「调度」动作，仅调度员与系统管理员可执行
const canDispatch = () => ['dispatcher', 'sysadmin'].includes(A.role);

/* ---------------- 渲染入口 ---------------- */
function renderAdmin() {
  const perms = PERM[A.role] || PERM.dispatcher;
  if (!perms.includes(A.page)) A.page = 'dashboard';
  const info = ROLE_INFO[A.role];
  $('#admUserName').textContent = info.name;
  $('#admUserRole').textContent = info.label;
  $('#admUserAvatar').textContent = info.avatar;
  $('#admRoleSel').value = A.role;
  $('#admDate').textContent = YL.dateCN();

  $('#admMenu').innerHTML = MENU.map(([k, label, ic]) => {
    const locked = !perms.includes(k);
    return `<button class="mi ${A.page === k ? 'on' : ''} ${locked ? 'locked' : ''}"
      onclick="${locked ? `permDenied('${label}')` : `aGo('${k}')`}">
      <span class="ic">${ic}</span>${label}${locked ? '<span class="lv">无权限</span>' : ''}
    </button>`;
  }).join('');

  const titles = {
    dashboard: '总览工作台', orders: '工单管理', resources: '服务资源',
    elders: '老人档案', alerts: '告警中心', settle: '结算对账',
    complaints: '投诉回访', reports: '统计报表', config: '配置中心', audit: '权限与审计'
  };
  $('#admTitle').textContent = titles[A.page] || '总览工作台';

  const html = {
    dashboard: adminDashboard,
    orders: adminOrders,
    resources: adminResources,
    elders: adminElders,
    alerts: adminAlerts,
    settle: adminSettle,
    complaints: adminComplaints,
    reports: adminReports,
    config: adminConfig,
    audit: adminAudit
  }[A.page]();
  $('#admContent').innerHTML = html;
  $('#admContent').scrollTop = 0;
}

function aGo(page) { A.page = page; renderAdmin(); }

function switchAdminRole(role) {
  A.role = role;
  A.page = 'dashboard';
  renderAdmin();
  toast('已切换角色：' + ROLE_INFO[role].label);
}

function permDenied(label) {
  modal({
    size: 'sm', title: '无操作权限',
    body: `${notice(`当前角色无权访问「${label}」。`, 'danger', '🔒')}
      ${notice('系统采用「功能权限 + 数据权限」分离模型；权限变更由系统管理员发起并经双人复核。', 'neutral', 'ⓘ')}`,
    footer: `<button class="btn primary" onclick="closeModal()">知道了</button>`
  });
}

/* ============================================================
   1. 总览工作台
   ============================================================ */
function adminDashboard() {
  const openAlerts = YL.state.alerts.filter(a => a.status === '待响应');
  const todo = YL.state.orders.filter(o => o.status === '待派单').length;
  const doing = YL.state.orders.filter(o => o.status === '服务中').length;
  const late = YL.state.orders.filter(o => o.status === '已超时').length;

  return `
    <div class="kpis">
      <div class="kpi">
        <div class="k-label">待派单</div>
        <div class="k-val">${todo + 10}<small>单</small></div>
        <div class="k-sub">较昨日 <b>+3</b> · 超 30 分钟 1 单</div>
      </div>
      <div class="kpi">
        <div class="k-label">服务中</div>
        <div class="k-val">${doing + 45}<small>单</small></div>
        <div class="k-sub">准时率 <b>96.4%</b></div>
      </div>
      <div class="kpi">
        <div class="k-label">今日完成</div>
        <div class="k-val">${69}<small>单</small></div>
        <div class="k-sub">平均 1.6 单 / 人</div>
      </div>
      <div class="kpi">
        <div class="k-label">待结算</div>
        <div class="k-val">${23}<small>单</small></div>
        <div class="k-sub">金额 ¥18,240</div>
      </div>
      <div class="kpi alert">
        <div class="k-label">未闭环告警</div>
        <div class="k-val">${openAlerts.length + 1}</div>
        <div class="k-sub" style="color:var(--red)">需立即处置 · 30 秒升级</div>
      </div>
    </div>

    <div class="grid-2">
      <div class="stack">
        <div class="card">
          <div class="card-h">
            <h3>实时工单</h3>
            <span class="muted tiny">全部 128 · 待派单 12 · 服务中 47 · 已超时 ${late}</span>
            <span class="spacer"></span>
            <button class="link" onclick="aGo('orders')">全部工单 ›</button>
          </div>
          <div class="card-b flush">
            <table class="tbl">
              <thead><tr><th>工单号</th><th>老人</th><th>服务项目</th><th>服务时间</th><th>服务商</th><th>状态</th><th class="act">操作</th></tr></thead>
              <tbody>
                ${YL.state.orders.slice(0, 8).map(o => {
                  const e = YL.elder(o.elderId), it = YL.item(o.itemId);
                  return `<tr>
                    <td class="tiny muted">…${o.id.slice(-4)}</td>
                    <td class="name">${e.name || '—'}</td>
                    <td>${it.name || '—'}</td>
                    <td class="tiny">${o.plan}</td>
                    <td class="tiny">${o.provider ? YL.provider(o.provider).name.slice(0, 4) : '—'}</td>
                    <td>${statusPill(o.status, o.status === '已超时')}</td>
                    <td class="act">
                      ${o.status === '待派单' && canDispatch() ? `<button onclick="openDispatch('${o.id}')">派单</button>` : ''}
                      ${o.status === '已超时' && canDispatch() ? `<button class="warn" onclick="urgeOrder('${o.id}')">催单</button>` : ''}
                      ${['已派单', '已接单', '服务中'].includes(o.status) ? `<button onclick="openOrderModal('${o.id}')">查看</button>` : ''}
                      ${['已完成', '已结算', '已取消'].includes(o.status) ? `<button class="mute" onclick="openOrderModal('${o.id}')">详情</button>` : ''}
                    </td>
                  </tr>`;
                }).join('')}
              </tbody>
            </table>
          </div>
        </div>

        <div class="grid-2b">
          <div class="card">
            <div class="card-h"><h3>本周工单量</h3><span class="spacer"></span><span class="muted tiny">共 729 单</span></div>
            <div class="card-b">${bars(YL.state.charts.week, YL.state.charts.weeks, 6)}</div>
          </div>
          <div class="card">
            <div class="card-h"><h3>服务商工时占比</h3><span class="spacer"></span><button class="link" onclick="aGo('resources')">资源 ›</button></div>
            <div class="card-b">
              <div class="rank">
                ${YL.state.providers.slice(0, 5).map((p, i) => `
                  <div class="r"><span class="no">${i + 1}</span><span class="nm">${p.name.slice(0, 4)}</span>
                  <span class="track"><i style="width:${p.credit}%"></i></span><span class="vl">${p.credit}</span></div>`).join('')}
              </div>
              <div class="notice neutral" style="margin-top:12px">信用分由准时率、评价、投诉率三项加权，季度公示。</div>
            </div>
          </div>
        </div>
      </div>

      <div class="stack">
        <div class="card">
          <div class="card-h"><h3>网格地图</h3><span class="spacer"></span><span class="muted tiny">12 网格 · 46 名在岗</span></div>
          <div class="card-b">
           ${mapHTML()}
          </div>
        </div>

        <div class="card">
          <div class="card-h"><h3>告警处置</h3><span class="spacer"></span><button class="link" onclick="aGo('alerts')">全部 ›</button></div>
          <div class="card-b">
            ${YL.state.alerts.slice(0, 3).map(a => `
              <div class="alert-line ${a.level > 1 ? 'amber' : ''}">
                <span class="bar"></span>
                <div class="c"><b>${a.type} · ${YL.elder(a.elderId).name} ${YL.elder(a.elderId).addr.split(' ').pop()}</b>
                <span>${a.time} · ${a.status}${a.result ? ' · ' + a.result : ''}</span></div>
                <span class="tm">${a.elapsed}s</span>
              </div>`).join('')}
            <div class="notice neutral" style="margin-top:12px">30 秒未响应自动升级至街道值班手机，5 分钟升级至值班领导。</div>
          </div>
        </div>

        <div class="card">
          <div class="card-h"><h3>今日待办</h3></div>
          <div class="card-b">
            <div class="list-check">
              <div class="r"><span>1</span><span>待派单工单 ${todo} 单（其中超时 1 单）</span><span class="st" style="color:var(--amber)">处理中</span></div>
              <div class="r"><span>2</span><span>评估到期 3 人（王秀英 12-18）</span><span class="st" style="color:var(--amber)">待安排</span></div>
              <div class="r"><span>3</span><span>月度结算：待对账服务商 2 家</span><span class="st" style="color:var(--amber)">待对账</span></div>
              <div class="r ok"><span>4</span><span>投诉回访 1 单</span><span class="st">今日到期</span></div>
            </div>
          </div>
        </div>
      </div>
    </div>
  `;
}

function mapHTML() {
  const pins = [
    ['blue', 26, 32], ['blue', 44, 22], ['blue', 58, 40], ['amber', 72, 30],
    ['red', 35, 62], ['blue', 62, 68], ['green', 78, 58], ['blue', 20, 74], ['amber', 50, 84]
  ];
  return `<div class="map">
    <div class="pins">
      ${pins.map(([c, x, y]) => `<span class="dot ${c}" style="left:${x}%;top:${y}%"></span>`).join('')}
      <span class="lbl" style="left:8%;top:8%">清河街道</span>
      <span class="lbl" style="left:56%;top:12%">锦华街道</span>
      <span class="lbl" style="left:64%;top:80%">南苑街道</span>
    </div>
    <div class="legend">
      <span><i style="background:#2563eb"></i>在岗护理员</span>
      <span><i style="background:#e11d48"></i>未闭环告警</span>
      <span><i style="background:#f59e0b"></i>待派需求</span>
    </div>
  </div>`;
}

/* ============================================================
   2. 工单管理
   ============================================================ */
function adminOrders() {
  const filters = [['all', '全部'], ['待派单', '待派单'], ['已派单', '已派单'], ['服务中', '服务中'], ['已超时', '已超时'], ['已完成', '已完成'], ['已结算', '已结算']];
  let list = YL.state.orders.slice();
  if (A.orderFilter !== 'all') list = list.filter(o => o.status === A.orderFilter);
  if (A.orderKeyword) {
    const k = A.orderKeyword;
    list = list.filter(o => o.id.includes(k) || (YL.elder(o.elderId).name || '').includes(k));
  }

  return `
    <div class="page-h">
      <div><h2>工单管理</h2><p>唯一工单池 · 状态机不可越级 · 全状态留痕（FR-05 / FR-06 / FR-07）</p></div>
      <div class="actions">
        <input class="input" style="width:210px" placeholder="搜索工单号 / 老人姓名" value="${esc(A.orderKeyword)}"
          onkeydown="if(event.key==='Enter'){A.orderKeyword=this.value;renderAdmin()}">
        <button class="btn" onclick="openPhoneOrder()">电话代录</button>
        <button class="btn primary" onclick="openCreateOrder()">新建工单</button>
      </div>
    </div>

    <div class="card" style="margin-bottom:14px">
      <div class="card-b" style="display:flex;gap:14px;align-items:center;flex-wrap:wrap">
        <div class="seg">
          ${filters.map(([k, l]) => `<button class="${A.orderFilter === k ? 'on' : ''}" onclick="A.orderFilter='${k}';renderAdmin()">${l}${k === 'all' ? ' ' + YL.state.orders.length : ''}</button>`).join('')}
        </div>
        <span class="spacer" style="flex:1"></span>
        <span class="tiny muted">按超时优先排序 · 已加载 ${list.length} 条</span>
      </div>
    </div>

    <div class="card">
      <div class="card-b flush">
        <table class="tbl">
          <thead><tr><th>工单号</th><th>老人 / 地址</th><th>服务项目</th><th>计划时间</th><th>服务商 / 护理员</th><th>金额（补贴/自费）</th><th>状态</th><th class="act">操作</th></tr></thead>
          <tbody>
            ${list.length ? list.map(o => {
              const e = YL.elder(o.elderId), it = YL.item(o.itemId);
              return `<tr>
                <td class="tiny muted">${o.id}</td>
                <td><span class="name">${e.name || '—'}</span><div class="tiny faint">${e.addr || ''}</div></td>
                <td>${it.name || '—'}</td>
                <td class="tiny">${o.plan}</td>
                <td class="tiny">${o.provider ? YL.provider(o.provider).name.slice(0, 6) : '—'}<div class="faint">${o.caregiver || '待分配'}</div></td>
                <td class="num tiny">${money(o.subsidy)} / ${money(o.self)}</td>
                <td>${statusPill(o.status, o.status === '已超时')}</td>
                <td class="act">
                  ${o.status === '待派单' && canDispatch() ? `<button onclick="openDispatch('${o.id}')">派单</button>` : ''}
                  ${o.status === '已超时' && canDispatch() ? `<button class="warn" onclick="urgeOrder('${o.id}')">催单</button><button onclick="openReassign('${o.id}')">改派</button>` : ''}
                  ${o.status === '服务中' && o.late && canDispatch() ? `<button class="warn" onclick="urgeOrder('${o.id}')">催单</button>` : ''}
                  <button class="${['已完成', '已结算', '已取消'].includes(o.status) ? 'mute' : ''}" onclick="openOrderModal('${o.id}')">${['已完成', '已结算', '已取消'].includes(o.status) ? '详情' : '查看'}</button>
                </td>
              </tr>`;
            }).join('') : `<tr><td colspan="8"><div class="empty">没有符合条件的工单</div></td></tr>`}
          </tbody>
        </table>
      </div>
    </div>

    ${notice('工单状态机：待派单 → 已派单 → 已接单 → 服务中 → 已完成 → 已结算；「已取消」为终止态，任何跳变由 OrderStateService 拦截。', 'neutral', 'ⓘ')}
  `;
}

/* ---------- 工单详情弹窗 ---------- */
function openOrderModal(id) {
  const o = YL.order(id), e = YL.elder(o.elderId), it = YL.item(o.itemId);
  const p = o.provider ? YL.provider(o.provider) : {};
  modal({
    size: 'lg', title: `工单详情 <span class="tiny faint" style="font-weight:600">${o.id}</span>`,
    sub: '每个状态变更均写入工单轨迹，含操作人、时间、定位与照片',
    body: `
      <div style="display:flex;gap:14px;flex-wrap:wrap">
        <div style="flex:1;min-width:250px">
          <div class="dsec">服务信息</div>
          <div class="kv"><span class="k">服务对象</span><span class="v">${e.name} · ${e.age}岁 · ${ABILITY[e.ability]}</span></div>
          <div class="kv"><span class="k">地址</span><span class="v">${e.addr}</span></div>
          <div class="kv"><span class="k">服务项目</span><span class="v">${it.name}</span></div>
          <div class="kv"><span class="k">计划时间</span><span class="v">${o.plan}</span></div>
          <div class="kv"><span class="k">预约来源</span><span class="v">${o.source}</span></div>
          <div class="kv"><span class="k">服务商 / 护理员</span><span class="v">${p.name || '—'} / ${o.caregiver || '待分配'}</span></div>
          <div class="kv"><span class="k">状态</span><span class="v">${statusPill(o.status, o.status === '已超时')}</span></div>

          <div class="dsec">计费明细</div>
          <div class="total-box" style="margin-top:0">
            <div class="line"><span>项目价格</span><span>${money(o.amount)}</span></div>
            <div class="line"><span>补贴抵扣</span><span style="color:var(--green)">-${money(o.subsidy)}</span></div>
            <div class="line"><span>自费</span><span>${money(o.self)}</span></div>
            <div class="line big"><span>支付状态</span><span>${o.pay}</span></div>
          </div>
        </div>

        <div style="flex:1;min-width:270px">
          <div class="dsec">工单轨迹</div>
          ${(o.trace || []).map(t => `
            <div class="alert-line"><span class="bar" style="background:var(--blue)"></span>
              <div class="c"><b>${t[0]}</b><span>${t[2] || ''}</span></div><span class="tm">${t[1]}</span></div>`).join('')}
          ${o.status === '已超时' ? notice('该工单已超出计划时间，系统已自动催单并升级至调度员。', 'danger', '⚠') : ''}
          <div class="dsec">留痕证据</div>
          <div class="photo-grid">
            <div class="photo filled"><span class="ic">📍</span>签到定位<br><span class="tiny">偏差 12m</span></div>
            <div class="photo filled"><span class="ic">🖼</span>服务照片 2 张</div>
            <div class="photo"><span class="ic">＋</span>补充</div>
          </div>
        </div>
      </div>
    `,
    footer: `
      ${o.status === '待派单' && canDispatch() ? `<button class="btn primary" onclick="closeModal();openDispatch('${o.id}')">派单</button>` : ''}
      ${['已派单', '已接单', '服务中', '已超时'].includes(o.status) && canDispatch() ? `<button class="btn" onclick="closeModal();openReassign('${o.id}')">改派</button>` : ''}
      <button class="btn" onclick="closeModal();openOrderHistory('${o.id}')">状态流转记录</button>
      ${['已完成', '已结算'].includes(o.status) ? `<button class="btn" onclick="openRefund('${o.id}')">发起冲正</button>` : ''}
      <button class="btn ghost" onclick="closeModal()">关闭</button>`
  });
}

function urgeOrder(id) {
  const o = YL.order(id);
  o.trace.push(['已催单', YL.state.now, '调度员发起催单，已电话通知护理员']);
  YL.save();
  toast('催单已送达护理员与服务商');
  renderAdmin();
}

function openOrderHistory(id) {
  const o = YL.order(id);
  modal({
    size: 'md', title: '状态流转记录', sub: `工单 ${o.id} · 不可跳变、不可篡改`,
    body: `
      <div class="list-check">
        ${(o.trace || []).map(t => `<div class="r ok"><span>${t[1]}</span><span>${t[0]}　<span class="tiny faint">${t[2] || ''}</span></span><span class="st">已记录</span></div>`).join('')}
      </div>
      ${notice('轨迹表 t_order_log 以 (order_id, event_time) 复合索引，支撑单工单时间线快速回放。', 'neutral', 'ⓘ')}
      <div class="dsec">非法迁移拦截示例</div>
      <div class="list-check">
        <div class="r no"><span>✕</span><span>待派单 → 服务中（跳过派单与接单）</span><span class="st">已拦截</span></div>
        <div class="r no"><span>✕</span><span>已结算 → 已完成（逆向迁移）</span><span class="st">已拦截</span></div>
      </div>`,
    footer: `<button class="btn primary" onclick="closeModal()">关闭</button>`
  });
}

/* ---------- 派单弹窗（四维排序） ---------- */
function openDispatch(id) {
  const o = YL.order(id), e = YL.elder(o.elderId), it = YL.item(o.itemId);
  const candidates = YL.state.caregivers
    .filter(c => c.status === '在岗' && c.skills.includes(it.cat))
    .map(c => ({ ...c, score: Math.round(c.dist * -8 + c.rating * 10 + (c.today < 3 ? 8 : 0)) }))
    .sort((a, b) => b.score - a.score);
  const list = candidates.length ? candidates : YL.state.caregivers.filter(c => c.status === '在岗');

  modal({
    size: 'lg', title: '派单调度',
    sub: '四维排序：距离 · 资质匹配 · 信用分 · 排班（独居且失能老人加权优先）',
    body: `
      <div class="profile">
        <span class="av">${(e.name || '?').slice(0, 1)}</span>
        <div class="c"><b>${e.name} · ${e.age}岁 · ${e.living}</b>
          <span>${e.addr} · ${it.name} · ${o.plan}</span>
          <div class="tags">${abilityPill(e.ability)}${(e.tag || []).map(t => pill(t, 'slate')).join('')}</div>
        </div>
        ${(e.living === '独居' && e.ability >= 2) ? pill('优先权重 +20%', 'violet') : ''}
      </div>

      <div class="dsec">候选护理员（已按推荐分排序）</div>
      <div style="display:flex;flex-direction:column;gap:8px" id="candList">
        ${list.map((c, i) => `
          <div class="pick ${i === 0 ? 'on' : ''}" onclick="pickCand(this)" data-cg="${c.id}" data-pv="${c.provider}">
            <span class="radio"></span>
            <div class="c">
              <b>${c.name} ${pill(c.provider === 'PV-01' ? '康乐家政' : c.provider === 'PV-02' ? '安康为老' : c.provider === 'PV-03' ? '颐康' : c.provider === 'PV-04' ? '暖心' : '博爱', 'slate')}
                <span class="tiny faint" style="font-weight:600">距 ${c.dist}km · 评分 ${c.rating} · 今日 ${c.today} 单</span></b>
              <span>${c.cert} · 技能：${c.skills.join(' / ')}</span>
              <div class="scorebar">
                <div class="sb"><span class="nm">距离</span><span class="tk"><i style="width:${Math.max(10, 100 - c.dist * 25)}%"></i></span><span class="vl">${c.dist}km</span></div>
                <div class="sb"><span class="nm">资质</span><span class="tk"><i style="width:${c.skills.includes(it.cat) ? 100 : 55}%"></i></span><span class="vl">${c.skills.includes(it.cat) ? '匹配' : '部分'}</span></div>
              </div>
            </div>
            <div class="rt"><b>${c.score}</b><br><span class="tiny faint">综合分</span></div>
          </div>`).join('')}
      </div>

      <div class="dsec">派单指令</div>
      <div class="grid2">
        ${field('计划时间', `<input class="input" value="${o.plan}" readonly>`, '可修改需先与老人确认')}
        ${field('优先级', `<select class="input"><option>普通</option><option ${(e.living === '独居' && e.ability >= 3) ? 'selected' : ''}>高（独居 + 重度失能）</option><option>紧急</option></select>`)}
      </div>
      <div style="height:10px"></div>
      ${field('注意事项（推送给护理员）', `<textarea class="input">${e.living === '独居' ? '独居老人，请电话确认后再上门；行动不便，请协助开门。' : '请按约定时间上门。'}</textarea>`)}
      ${notice('派单超 30 分钟未接单，系统自动升级至值班主管；跨街道派单会提示协调。', 'warn', '⚠')}`,
    footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
      <button class="btn" onclick="closeModal();toast('候选集合已导出')">导出候选</button>
      <button class="btn primary" onclick="confirmDispatch('${o.id}')">确认派单</button>`
  });
}

function pickCand(el) {
  $$('#candList .pick').forEach(p => p.classList.remove('on'));
  el.classList.add('on');
}

function confirmDispatch(id) {
  const sel = $('#candList .pick.on');
  if (!sel) return toast('请选择护理员', 'warn');
  const o = YL.order(id);
  const cg = YL.state.caregivers.find(c => c.id === sel.dataset.cg);
  o.provider = sel.dataset.pv;
  o.caregiver = cg.name;
  o.status = '已接单';
  o.trace.push(['已派单', YL.state.now, `调度员派单给 ${cg.name}（${YL.provider(o.provider).name}）`]);
  o.trace.push(['已接单', YL.state.now, `${cg.name} 接单确认`]);
  YL.save();
  closeModal();
  toast('派单成功，已推送接单通知');
  renderAdmin();
}

function openReassign(id) {
  const o = YL.order(id);
  modal({
    size: 'md', title: '改派工单', sub: '改派会记录原护理员与原因，用于信用评价',
    body: `
      <div class="kv"><span class="k">原护理员</span><span class="v">${o.caregiver || '—'}</span></div>
      <div class="kv"><span class="k">原服务商</span><span class="v">${o.provider ? YL.provider(o.provider).name : '—'}</span></div>
      <div class="dsec">改派原因</div>
      <div class="chips">
        <span class="chip on" onclick="this.parentElement.querySelectorAll('.chip').forEach(c=>c.classList.remove('on'));this.classList.add('on')">护理员超时未到</span>
        <span class="chip">老人临时更换时间</span><span class="chip">技能不匹配</span><span class="chip">护理员请假</span>
      </div>
      <div class="dsec">新护理员</div>
      <select class="input">
        ${YL.state.caregivers.filter(c => c.status === '在岗').map(c => `<option>${c.name} · ${YL.provider(c.provider).name} · ${c.dist}km</option>`).join('')}
      </select>
      ${notice('改派后工单状态回到「已派单」，需新护理员重新接单。', 'neutral', 'ⓘ')}`,
    footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
      <button class="btn primary" onclick="doReassign('${id}')">确认改派</button>`
  });
}

function doReassign(id) {
  const o = YL.order(id);
  o.status = '已派单';
  o.trace.push(['已改派', YL.state.now, '调度员改派，原因：护理员超时未到']);
  YL.save();
  closeModal();
  toast('改派成功，已通知新护理员');
  renderAdmin();
}

/* ---------- 新建 / 电话代录 ---------- */
function openCreateOrder() {
  const elders = YL.state.elders;
  modal({
    size: 'lg', title: '新建工单', sub: '所有来源（小程序 / 电话 / 一键呼叫 / 代录）进入同一工单池',
    body: `
      <div class="steps">
        <span class="st done"><span class="n">✓</span>选择对象</span><span class="ln"></span>
        <span class="st done"><span class="n">✓</span>选择服务</span><span class="ln"></span>
        <span class="st on"><span class="n">3</span>资格校验</span><span class="ln"></span>
        <span class="st"><span class="n">4</span>生成工单</span>
      </div>
      <div class="grid2">
        ${field('服务对象 <span class="req">*</span>', `<select class="input" id="newElder">
          ${elders.map(e => `<option value="${e.id}">${e.name} · ${e.age}岁 · ${e.living} · ${ABILITY[e.ability]}</option>`).join('')}
        </select>`, '', true)}
        ${field('预约来源 <span class="req">*</span>', `<select class="input" id="newSource">
          <option>电话（坐席代录）</option><option>网格员代录</option><option>家属代办</option><option>小程序</option>
        </select>`, '电话受理将与录音绑定留痕', true)}
      </div>
      <div style="height:10px"></div>
      ${field('服务项目 <span class="req">*</span>', `<select class="input" id="newItem">
        ${YL.state.items.map(i => `<option value="${i.id}">${i.name} · ¥${i.price} · 补贴 ${Math.round(i.subRate * 100)}%</option>`).join('')}
      </select>`, '', true)}
      <div style="height:10px"></div>
      <div class="grid2">
        ${field('计划日期', `<select class="input"><option>今天 ${YL.md()}</option><option>明天 ${YL.mdPlus(1)}</option></select>`, '', true)}
        ${field('计划时段', `<select class="input" id="newTime"><option>15:00—16:00</option><option>16:00—17:00</option><option>17:00—18:00</option></select>`, '', true)}
      </div>
      <div class="dsec">资格与余额校验</div>
      <div class="list-check">
        <div class="r ok"><span>✓</span><span>建档状态：在服务</span><span class="st">通过</span></div>
        <div class="r ok"><span>✓</span><span>补贴资格：有效期内</span><span class="st">通过</span></div>
        <div class="r ok"><span>✓</span><span>同老人同时段重复预约：无</span><span class="st">通过</span></div>
        <div class="r ok"><span>✓</span><span>历史欠费：无</span><span class="st">通过</span></div>
      </div>
      ${notice('校验不通过则不得生成工单；校验结果将以快照形式写入工单，便于事后核查。', 'info', 'ⓘ')}`,
    footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
      <button class="btn" onclick="toast('已保存为草稿')">存草稿</button>
      <button class="btn primary" onclick="createOrderSubmit()">生成工单</button>`
  });
}

function createOrderSubmit() {
  const elderId = $('#newElder').value;
  const itemId = $('#newItem').value;
  const src = $('#newSource').value;
  const time = $('#newTime').value;
  const o = {
    id: YL.makeOrderId(), elderId, itemId, provider: '', caregiver: '',
    plan: time, status: '待派单', pay: '未付',
    amount: YL.item(itemId).price,
    subsidy: Math.round(YL.item(itemId).price * YL.item(itemId).subRate * 100) / 100,
    self: Math.round(YL.item(itemId).price * (1 - YL.item(itemId).subRate) * 100) / 100,
    created: YL.state.now, source: src, addr: YL.elder(elderId).addr,
    trace: [['已下单', YL.state.now, `${src}受理，资格校验通过`]]
  };
  YL.state.orders.unshift(o);
  YL.save();
  closeModal();
  modal({
    size: 'sm', title: '工单已生成',
    body: `<div style="text-align:center;padding:8px 0 4px">
      <div class="qr" style="margin-bottom:12px"></div>
      <div class="b" style="font-size:15px">工单 ${o.id}</div>
      <div class="tiny muted" style="margin-top:6px">已进入待派单队列，请及时派单（30 分钟超时升级）</div>
    </div>`,
    footer: `<button class="btn" onclick="closeModal()">稍后</button>
      <button class="btn primary" onclick="closeModal();openDispatch('${o.id}')">立即派单</button>`
  });
  renderAdmin();
}

function openPhoneOrder() {
  modal({
    size: 'md', title: '电话坐席代录', sub: '把使用门槛降到「会打电话」这一最低要求',
    body: `
      ${notice('坐席受理时系统自动录音，录音与工单号绑定留痕，用于事后核验。', 'warn', '🎙')}
      <div class="grid2" style="margin-top:12px">
        ${field('来电号码', `<input class="input" value="138****5521">`, '自动匹配老人档案')}
        ${field('来电人', `<select class="input"><option>老人本人</option><option>家属 王小军</option><option>邻居</option></select>`)}
      </div>
      <div class="dsec">匹配到的档案</div>
      <div class="pick on"><span class="radio"></span>
        <div class="c"><b>王秀英 · 82 岁 · 独居</b><span>清河街道 幸福里社区 · 中度失能 · 失能护理补贴</span></div>
        ${pill('高匹配', 'green')}
      </div>
      <div class="dsec">代办记录</div>
      <div class="list-check">
        <div class="r ok"><span>✓</span><span>已告知补贴比例与自费金额</span><span class="st">13:52</span></div>
        <div class="r ok"><span>✓</span><span>已回读服务时间与地址</span><span class="st">13:53</span></div>
      </div>`,
    footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
      <button class="btn primary" onclick="closeModal();openCreateOrder()">进入代录</button>`
  });
}

/* ---------- 冲正 ---------- */
function openRefund(id) {
  const o = YL.order(id);
  modal({
    size: 'sm', title: '发起冲正单', sub: '账单生成后不可修改，差异只能通过冲正处理',
    body: `
      <div class="kv"><span class="k">原工单</span><span class="v">${o.id}</span></div>
      <div class="kv"><span class="k">原账单金额</span><span class="v">${money(o.amount)}</span></div>
      <div class="dsec">冲正原因</div>
      <div class="chips">
        <span class="chip on">服务未完成</span><span class="chip">时长不符</span><span class="chip">重复计费</span><span class="chip">投诉协商退款</span>
      </div>
      <div style="height:12px"></div>
      ${field('冲正金额', `<input class="input" value="${o.self.toFixed(2)}">`, '不得超过原账单自费金额', true)}
      ${notice('冲正单需财务与民政双方审核，审核通过后原路退款并同步补贴台账。', 'warn', '⚠')}`,
    footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
      <button class="btn danger" onclick="closeModal();toast('冲正单已提交，等待财务审核')">提交冲正</button>`
  });
}

/* ============================================================
   3. 服务资源
   ============================================================ */
function adminResources() {
  const p = YL.provider(A.selectedProvider);
  return `
    <div class="page-h">
      <div><h2>服务资源</h2><p>服务商资质 · 护理员证书与排班 · 信用评价（FR-06 / UC-09 / FR-14）</p></div>
      <div class="actions">
        <button class="btn" onclick="openCredentialCheck()">资质到期核查</button>
        <button class="btn primary" onclick="openProviderForm()">新增服务商</button>
      </div>
    </div>

    <div class="grid-2">
      <div class="card">
        <div class="card-h"><h3>签约服务商</h3><span class="spacer"></span><span class="muted tiny">共 ${YL.state.providers.length} 家 · 护理员 560 人</span></div>
        <div class="card-b flush">
          <table class="tbl">
            <thead><tr><th>服务商</th><th>服务范围</th><th>护理员</th><th>准时率</th><th>信用分</th><th>状态</th><th class="act">操作</th></tr></thead>
            <tbody>
              ${YL.state.providers.map(pr => `
                <tr style="${A.selectedProvider === pr.id ? 'background:#f5f9ff' : ''}">
                  <td class="name">${pr.name}<div class="tiny faint">${pr.license}</div></td>
                  <td class="tiny">${pr.scope}</td>
                  <td class="num">${pr.staff}</td>
                  <td class="num ${pr.ontime > 0.94 ? '' : ''}" style="color:${pr.ontime < 0.92 ? 'var(--amber)' : 'var(--green)'}">${(pr.ontime * 100).toFixed(1)}%</td>
                  <td class="num"><b>${pr.credit}</b></td>
                  <td>${pill(pr.status, pr.status === '正常' ? 'green' : 'amber')}</td>
                  <td class="act"><button onclick="selectProvider('${pr.id}')">明细</button></td>
                </tr>`).join('')}
            </tbody>
          </table>
        </div>
      </div>

      <div class="stack">
        <div class="card">
          <div class="card-h"><h3>${p.name}</h3><span class="spacer"></span>${pill(p.status, p.status === '正常' ? 'green' : 'amber')}</div>
          <div class="card-b">
            <div class="grid2" style="gap:8px">
              <div class="kv" style="border:0;padding:3px 0"><span class="k">信用分</span><span class="v">${p.credit} / 100</span></div>
              <div class="kv" style="border:0;padding:3px 0"><span class="k">评级</span><span class="v">${p.rating} ★</span></div>
              <div class="kv" style="border:0;padding:3px 0"><span class="k">准时率</span><span class="v">${(p.ontime * 100).toFixed(1)}%</span></div>
              <div class="kv" style="border:0;padding:3px 0"><span class="k">投诉</span><span class="v">${p.complaints} 件</span></div>
            </div>
            <div class="dsec">季度信用构成（${p.quarter}）</div>
            <div class="rank">
              ${[['准时率', p.score.ontime, 40], ['服务评价', p.score.quality, 40], ['投诉率', p.score.complaint, 20]].map(([k, v, w]) => `
                <div class="r"><span class="no">${w}%</span><span class="nm">${k}</span>
                  <span class="track"><i style="width:${v}%;background:${v < 75 ? 'linear-gradient(90deg,#fbbf24,#f59e0b)' : 'linear-gradient(90deg,#7dd3fc,#2563eb)'}"></i></span>
                  <span class="vl">${v}</span></div>`).join('')}
            </div>
            <div class="row" style="margin-top:14px;gap:8px">
              <button class="btn sm" onclick="openCreditDetail('${p.id}')">评分明细</button>
              <button class="btn sm" onclick="openCreditAppeal('${p.id}')">申诉处理</button>
              <button class="btn sm" onclick="aGo('settle')">结算单</button>
            </div>
          </div>
        </div>

        <div class="card">
          <div class="card-h"><h3>护理员排班</h3><span class="spacer"></span><span class="muted tiny">在岗 ${YL.state.caregivers.filter(c => c.status === '在岗').length} 人</span></div>
          <div class="card-b flush">
            <table class="tbl">
              <thead><tr><th>护理员</th><th>证书</th><th>技能</th><th>今日</th><th>状态</th><th class="act">操作</th></tr></thead>
              <tbody>
                ${YL.state.caregivers.map(c => `
                  <tr>
                    <td class="name" style="white-space:nowrap">${avatar(c.name)}${c.name}</td>
                    <td class="tiny" style="white-space:nowrap">${c.cert}</td>
                    <td class="tiny" style="white-space:nowrap">${c.skills.join(' / ')}</td>
                    <td class="num">${c.today}</td>
                    <td>${pill(c.status, c.status === '在岗' ? 'green' : 'slate')}</td>
                    <td class="act"><button onclick="openCaregiver('${c.id}')">档案</button></td>
                  </tr>`).join('')}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  `;
}

function selectProvider(id) { A.selectedProvider = id; renderAdmin(); }

function openCreditDetail(id) {
  const p = YL.provider(id);
  modal({
    size: 'md', title: '信用评分明细', sub: `${p.name} · ${p.quarter} · 规则版本 CR-2026`,
    body: `
      <div class="total-box" style="margin-top:0">
        <div class="line"><span>准时率（权重 40%）</span><span>${(p.ontime * 100).toFixed(1)}% → ${p.score.ontime} 分</span></div>
        <div class="line"><span>服务评价（权重 40%）</span><span>${p.rating} ★ → ${p.score.quality} 分</span></div>
        <div class="line"><span>投诉率（权重 20%）</span><span>${p.complaints} 件 → ${p.score.complaint} 分</span></div>
        <div class="line big"><span>综合信用分</span><span>${p.credit}</span></div>
      </div>
      <div class="dsec">评分依据事件</div>
      <div class="list-check">
        <div class="r"><span>+</span><span>准时到达 1186 单（${(p.ontime * 100).toFixed(1)}%）</span><span class="st" style="color:var(--green)">正向</span></div>
        <div class="r"><span>+</span><span>5 星评价 642 条</span><span class="st" style="color:var(--green)">正向</span></div>
        <div class="r no"><span>−</span><span>超时 49 单（含 3 单超 30 分钟）</span><span class="st">扣 8 分</span></div>
        <div class="r no"><span>−</span><span>投诉 ${p.complaints} 件，其中成立 1 件</span><span class="st">扣 4 分</span></div>
      </div>
      ${notice('评价规则已在社区公示 30 日，服务商可在结果公示后 7 日内申诉。', 'neutral', 'ⓘ')}`,
    footer: `<button class="btn" onclick="closeModal();openCreditAppeal('${id}')">查看申诉</button>
      <button class="btn primary" onclick="closeModal();toast('评分已公示至社区公告栏')">公示结果</button>`
  });
}

function openCreditAppeal(id) {
  const p = YL.provider(id);
  modal({
    size: 'md', title: '信用申诉处理', sub: `${p.name} · 申诉编号 AP-CR-2026-0031`,
    body: `
      <div class="notice warn"><span class="ic">⚠</span><span>服务商对 2 单「超时」判定提出申诉，主张因道路施工绕行。</span></div>
      <div class="kv"><span class="k">申诉时间</span><span class="v">2026-12-11 10:20</span></div>
      <div class="kv"><span class="k">申诉人</span><span class="v">${p.name} 运营主管 刘洋</span></div>
      <div class="dsec">证据核查</div>
      <div class="list-check">
        <div class="r ok"><span>✓</span><span>签到定位：距门牌 14 米，时间 14:12（约定 14:00）</span><span class="st">成立</span></div>
        <div class="r ok"><span>✓</span><span>护理员行车轨迹显示绕行，但未提前报备</span><span class="st">部分采纳</span></div>
        <div class="r no"><span>✕</span><span>未在超时前 15 分钟报备</span><span class="st">扣分维持</span></div>
      </div>
      ${field('处理意见', `<textarea class="input">超时事实成立，扣分维持；但鉴于道路施工属客观因素，本次不计入「连续超时」升级。</textarea>`)}`,
    footer: `<button class="btn ghost" onclick="closeModal()">暂缓</button>
      <button class="btn primary" onclick="closeModal();toast('申诉已办结，结果已通知服务商')">办结</button>`
  });
}

function openCaregiver(id) {
  const c = YL.state.caregivers.find(x => x.id === id);
  modal({
    size: 'md', title: '护理员档案', sub: `${c.id} · ${YL.provider(c.provider).name}`,
    body: `
      <div class="profile"><span class="av green">${c.name.slice(0, 1)}</span>
        <div class="c"><b>${c.name} ${pill(c.status, c.status === '在岗' ? 'green' : 'slate')}</b>
        <span>${c.cert} · 电话 ${c.phone}</span></div>
      </div>
      <div class="kv"><span class="k">服务技能</span><span class="v">${c.skills.join(' / ')}</span></div>
      <div class="kv"><span class="k">今日订单</span><span class="v">${c.today} 单</span></div>
      <div class="kv"><span class="k">评分</span><span class="v">${c.rating} ★</span></div>
      <div class="kv"><span class="k">距当前派单点</span><span class="v">${c.dist} km</span></div>
      <div class="dsec">证书与排班</div>
      <div class="list-check">
        <div class="r ok"><span>✓</span><span>${c.cert}</span><span class="st">有效</span></div>
        <div class="r ok"><span>✓</span><span>健康证</span><span class="st">有效</span></div>
        <div class="r"><span>…</span><span>本周排班 5 天</span><span class="st">可调整</span></div>
      </div>`,
    footer: `<button class="btn" onclick="toast('已发送培训提醒')">培训提醒</button>
      <button class="btn primary" onclick="closeModal()">关闭</button>`
  });
}

function openProviderForm() {
  modal({
    size: 'md', title: '新增服务商', sub: '资质与服务范围决定可接单的项目（四维匹配中的「资质」维度）',
    body: `
      <div class="grid2">
        ${field('服务商名称 <span class="req">*</span>', `<input class="input" placeholder="如：康乐家政服务有限公司">`, '', true)}
        ${field('统一社会信用代码 <span class="req">*</span>', `<input class="input" placeholder="91310000MA1FL...">`, '', true)}
      </div>
      <div style="height:10px"></div>
      <div class="grid2">
        ${field('资质编号', `<input class="input" placeholder="沪家政2026-0xxx">`)}
        ${field('签约年度', `<select class="input"><option>2026</option><option>2027</option></select>`)}
      </div>
      <div class="dsec">服务范围</div>
      <div class="chips">
        ${['助餐', '助浴', '助洁', '助医', '助行', '助急', '护理', '关怀', '文娱'].map(c => `<span class="chip" onclick="this.classList.toggle('on')">${c}</span>`).join('')}
      </div>
      ${notice('服务范围决定派单候选集合；新增服务商须经民政备案后生效。', 'info', 'ⓘ')}`,
    footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
      <button class="btn primary" onclick="closeModal();toast('服务商已提交备案')">提交备案</button>`
  });
}

function openCredentialCheck() {
  modal({
    size: 'md', title: '资质到期核查', sub: '证书到期前 60 天提醒，过期暂停接单',
    body: `
      <div class="list-check">
        <div class="r ok"><span>8</span><span>服务商资质有效</span><span class="st">正常</span></div>
        <div class="r"><span>3</span><span>30 天内到期</span><span class="st" style="color:var(--amber)">需续期</span></div>
        <div class="r no"><span>2</span><span>已过期（护理员健康证）</span><span class="st">已暂停接单</span></div>
      </div>
      ${notice('2 名护理员已暂停接单，其名下 4 单工单已自动退回调度池重新派单。', 'warn', '⚠')}`,
    footer: `<button class="btn primary" onclick="closeModal()">发送续期通知</button>`
  });
}

/* ============================================================
   4. 老人档案
   ============================================================ */
function adminElders() {
  const f = A.elderFilter;
  let list = YL.state.elders.slice();
  if (f === '独居') list = list.filter(e => e.living === '独居');
  if (f === '失能') list = list.filter(e => e.ability >= 2);
  if (f === '待评估') list = list.filter(e => e.status === '待评估' || e.overdue);

  return `
    <div class="page-h">
      <div><h2>老人档案</h2><p>一数一源 · 建档 + 家属住址 + 能力评估 + 补贴资格（FR-01 / FR-02 / FR-03 / FR-04）</p></div>
      <div class="actions">
        <button class="btn" onclick="openImportElder()">批量导入</button>
        <button class="btn" onclick="openAssessList()">评估管理</button>
        <button class="btn primary" onclick="openElderForm()">新增档案</button>
      </div>
    </div>

    <div class="kpis" style="grid-template-columns:repeat(4,1fr)">
      <div class="kpi"><div class="k-label">建档总数</div><div class="k-val">126,000<small>人</small></div><div class="k-sub">覆盖率 100%</div></div>
      <div class="kpi"><div class="k-label">失能 / 半失能</div><div class="k-val">8,600<small>人</small></div><div class="k-sub">重度 1,240 人</div></div>
      <div class="kpi"><div class="k-label">独居 / 空巢</div><div class="k-val">24,000<small>人</small></div><div class="k-sub">告警风险放大因子</div></div>
      <div class="kpi alert"><div class="k-label">评估到期（30 天内）</div><div class="k-val">318<small>人</small></div><div class="k-sub" style="color:var(--red)">含 2 人已逾期</div></div>
    </div>

    <div class="card" style="margin-bottom:14px">
      <div class="card-b" style="display:flex;gap:10px;align-items:center;flex-wrap:wrap">
        <div class="seg">
          ${[['all', '全部'], ['独居', '独居老人'], ['失能', '失能 / 半失能'], ['待评估', '待评估 / 已到期']].map(([k, l]) => `
            <button class="${f === k ? 'on' : ''}" onclick="A.elderFilter='${k}';renderAdmin()">${l}</button>`).join('')}
        </div>
        <span style="flex:1"></span>
        <span class="tiny muted">示范数据 ${list.length} 条（生产环境 12.6 万条，按社区网格隔离）</span>
      </div>
    </div>

    <div class="card">
      <div class="card-b flush">
        <table class="tbl">
          <thead><tr><th>老人</th><th>档案号</th><th>居住方式</th><th>能力等级</th><th>补贴类型</th><th>社区 / 网格</th><th>复评到期</th><th>状态</th><th class="act">操作</th></tr></thead>
          <tbody>
            ${list.map(e => `
              <tr>
                <td><span class="name">${avatar(e.name)}${e.name}</span><div class="tiny faint">${e.gender === 'F' ? '女' : '男'} · ${e.age} 岁</div></td>
                <td class="tiny muted">${e.id.slice(-8)}</td>
                <td class="tiny">${e.living}</td>
                <td>${abilityPill(e.ability)}</td>
                <td class="tiny">${e.subsidy}${e.subsidyAmt ? `<div class="faint">¥${e.subsidyAmt}/月</div>` : ''}</td>
                <td class="tiny">${e.street}<div class="faint">${e.community}</div></td>
                <td class="tiny ${e.overdue ? '' : ''}" style="color:${e.overdue ? 'var(--red)' : 'inherit'}">${e.nextAssess}${e.overdue ? ' · 已逾期' : ''}</td>
                <td>${pill(e.status, e.status === '在服务' ? 'green' : 'amber')}</td>
                <td class="act">
                  <button onclick="openElderDetail('${e.id}')">档案</button>
                  <button onclick="openAssessForm('${e.id}')">评估</button>
                </td>
              </tr>`).join('')}
          </tbody>
        </table>
      </div>
    </div>
    ${notice('建档须由网格员双人核对；身份证号与健康信息加密存储、界面脱敏，导出需双审批与水印。', 'neutral', '🔒')}
  `;
}

function openElderDetail(id) {
  const e = YL.elder(id);
  const orders = YL.state.orders.filter(o => o.elderId === id);
  const subs = YL.state.subsidies.filter(s => s.elderId === id);
  modal({
    size: 'lg', title: `老人档案 · ${e.name}`,
    sub: `${e.id} · ${e.street} ${e.community} · ${e.status}`,
    body: `
      <div class="profile">
        <span class="av">${e.name.slice(0, 1)}</span>
        <div class="c"><b>${e.name} · ${e.gender === 'F' ? '女' : '男'} · ${e.age} 岁</b>
          <span>${e.addr}</span>
          <div class="tags">${abilityPill(e.ability)}${pill(e.living, 'slate')}${pill(e.subsidy, 'blue')}${(e.tag || []).map(t => pill(t, 'slate')).join('')}</div>
        </div>
      </div>

      <div style="display:flex;gap:16px;flex-wrap:wrap">
        <div style="flex:1;min-width:250px">
          <div class="dsec">基本信息</div>
          <div class="kv"><span class="k">联系电话</span><span class="v">${e.phone}</span></div>
          <div class="kv"><span class="k">身份证号</span><span class="v">3101**********5521</span></div>
          <div class="kv"><span class="k">主要供养者</span><span class="v">${e.supporter}</span></div>
          <div class="kv"><span class="k">居住方式</span><span class="v">${e.living}</span></div>
          <div class="kv"><span class="k">主监护人</span><span class="v">${e.family}（${e.familyPhone}）</span></div>
          <div class="kv"><span class="k">智能设备</span><span class="v">${e.device}</span></div>

          <div class="dsec">补贴与评估</div>
          <div class="kv"><span class="k">补贴类型</span><span class="v">${e.subsidy} · ¥${e.subsidyAmt}/月</span></div>
          <div class="kv"><span class="k">最近评估</span><span class="v">${e.lastAssess}（王静）</span></div>
          <div class="kv"><span class="k">复评到期</span><span class="v" style="color:${e.overdue ? 'var(--red)' : 'inherit'}">${e.nextAssess}${e.overdue ? ' · 已逾期' : ''}</span></div>
        </div>
        <div style="flex:1;min-width:250px">
          <div class="dsec">近期工单</div>
          ${orders.length ? `<div class="list-check">${orders.slice(0, 5).map(o => `
            <div class="r"><span>${YL.item(o.itemId).name.slice(0, 4)}</span><span>${o.plan}</span><span class="st">${o.status}</span></div>`).join('')}</div>` : `<div class="empty">暂无工单</div>`}

          <div class="dsec">补贴台账</div>
          ${subs.length ? `<div class="list-check">${subs.map(s => `
            <div class="r ok"><span>${s.month}</span><span>${s.type} · 已核销 ${money(s.used)}</span><span class="st">${s.status}</span></div>`).join('')}</div>` : `<div class="empty">暂无补贴记录</div>`}

          <div class="dsec">家属与紧急联系人</div>
          <div class="list-check">
            <div class="r ok"><span>主</span><span>${e.family}　${e.familyPhone}</span><span class="st">已授权代办</span></div>
            <div class="r ok"><span>2</span><span>周敏（网格员）　021-6xxx 8800</span><span class="st">紧急联系</span></div>
          </div>
        </div>
      </div>
      ${e.overdue ? notice('评估已到期，服务包与补贴等级需复评后更新；系统已生成待办。', 'danger', '⚠') : ''}
    `,
    footer: `<button class="btn" onclick="openElderForm('${id}')">编辑档案</button>
      <button class="btn" onclick="openFamilyManage('${id}')">家属与住址</button>
      <button class="btn" onclick="openSubsidyApply('${id}')">补贴申请</button>
      <button class="btn primary" onclick="closeModal();openAssessForm('${id}')">发起评估</button>`
  });
}

function openElderForm(id) {
  const e = id ? YL.elder(id) : {};
  modal({
    size: 'lg', title: id ? '编辑老人档案' : '新增老人档案',
    sub: '基本信息与住址由网格员核实，避免老人自报信息失真',
    body: `
      <div class="steps">
        <span class="st on"><span class="n">1</span>基本信息</span><span class="ln"></span>
        <span class="st"><span class="n">2</span>住址与网格</span><span class="ln"></span>
        <span class="st"><span class="n">3</span>家属监护</span><span class="ln"></span>
        <span class="st"><span class="n">4</span>健康与设备</span>
      </div>
      <div class="grid3">
        ${field('姓名 <span class="req">*</span>', `<input class="input" value="${e.name || ''}">`, '', true)}
        ${field('性别', `<select class="input"><option>女</option><option>男</option></select>`)}
        ${field('出生日期 <span class="req">*</span>', `<input class="input" value="${e.birth || ''}" placeholder="1944-03-12">`, '', true)}
      </div>
      <div style="height:10px"></div>
      <div class="grid2">
        ${field('身份证号 <span class="req">*</span>', `<input class="input" value="${e.id ? '3101**********5521' : ''}" placeholder="18 位">`, '加密存储，仅授权人员可查看明文', true)}
        ${field('联系电话', `<input class="input" value="${e.phone || ''}">`)}
      </div>
      <div style="height:10px"></div>
      <div class="grid2">
        ${field('居住方式', `<select class="input">${['独居', '与配偶同住', '与子女同住', '子女异地', '机构居住'].map(v => `<option ${e.living === v ? 'selected' : ''}>${v}</option>`).join('')}</select>`, '决定服务包组合，而非单纯按失能等级')}
        ${field('主要供养者', `<select class="input">${['子女', '配偶', '社会供养'].map(v => `<option ${e.supporter === v ? 'selected' : ''}>${v}</option>`).join('')}</select>`, '孟艳春（2011）：模式性质由主要供养者决定')}
      </div>
      <div class="dsec">住址与网格</div>
      <div class="grid3">
        ${field('街道', `<select class="input"><option>清河街道</option><option>锦华街道</option><option>南苑街道</option></select>`)}
        ${field('社区', `<select class="input"><option>幸福里社区</option><option>锦华一社区</option><option>南苑二社区</option></select>`)}
        ${field('网格编号', `<input class="input" value="G-03-012">`)}
      </div>
      <div style="height:10px"></div>
      ${field('详细地址', `<input class="input" value="${e.addr || ''}">`, '', true)}
      <div class="dsec">家属与监护</div>
      <div class="grid2">
        ${field('主监护人', `<input class="input" value="${e.family || ''}">`)}
        ${field('监护人电话', `<input class="input" value="${e.familyPhone || ''}">`)}
      </div>
      ${notice('紧急联系人与监护关系分离设置：独居老人即使有子女，也可把邻居或社区纳入联络链。', 'info', 'ⓘ')}
      <div class="dsec">健康与设备</div>
      <div class="chips">
        ${['高血压', '糖尿病', '认知障碍', '行动不便', '心脏病'].map(t => `<span class="chip" onclick="this.classList.toggle('on')">${t}</span>`).join('')}
      </div>
      <div style="height:12px"></div>
      ${field('智能设备', `<select class="input"><option>${e.device || '无'}</option><option>SOS 按钮</option><option>智能手环</option><option>门磁</option></select>`)}
    `,
    footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
      <button class="btn" onclick="toast('已保存为草稿')">存草稿</button>
      <button class="btn primary" onclick="closeModal();toast('档案已保存并同步至民政库')">保存档案</button>`
  });
}

function openFamilyManage(id) {
  const e = YL.elder(id);
  modal({
    size: 'md', title: '家属与住址管理', sub: `${e.name} · 一位老人可有多个家属，但只有一个主监护人`,
    body: `
      <div class="dsec">家属与监护人</div>
      <div class="list-check">
        <div class="r ok"><span>主</span><span>${e.family}　${e.familyPhone}<br><span class="tiny faint">监护优先级 1 · 代办授权：下单 / 支付 / 查进度</span></span><span class="st">已实名</span></div>
        <div class="r ok"><span>2</span><span>王小雨（次女）　138****6620<br><span class="tiny faint">监护优先级 2 · 仅知情查询</span></span><span class="st">已实名</span></div>
        <div class="r"><span>3</span><span>刘阿姨（邻居）　138****9032<br><span class="tiny faint">紧急联系人 · 无代办权限</span></span><span class="st">待确认</span></div>
      </div>
      <div class="dsec">住址与坐标</div>
      <div class="kv"><span class="k">社区网格</span><span class="v">${e.street} ${e.community} · G-03-012</span></div>
      <div class="kv"><span class="k">门牌</span><span class="v">${e.addr}</span></div>
      <div class="kv"><span class="k">经纬度</span><span class="v">121.4737, 31.2304</span></div>
      ${notice('住址坐标用于「按距离匹配」派单与告警到场导航，仅服务期间可见。', 'neutral', '📍')}
      <div class="dsec">授权记录</div>
      <div class="list-check">
        <div class="r ok"><span>✓</span><span>2026-10-08 家属代办授权（1 年）</span><span class="st">有效</span></div>
        <div class="r ok"><span>✓</span><span>2026-06-18 能力评估信息共享授权</span><span class="st">有效</span></div>
      </div>`,
    footer: `<button class="btn" onclick="toast('已发送授权确认短信')">发起新授权</button>
      <button class="btn primary" onclick="closeModal();toast('家属与住址信息已更新')">保存</button>`
  });
}

/* ---------- 能力评估 ---------- */
const ADL_ITEMS = ['进食', '穿衣', '洗澡', '如厕', '转移', '控制二便'];
const ADL_LEVELS = ['独立', '部分协助', '依赖', '完全依赖'];

function openAssessForm(id) {
  const e = YL.elder(id);
  modal({
    size: 'lg', title: '能力评估（ADL / IADL）',
    sub: '持证评估员上门完成 · 原始分可复算 · 结果直接写入服务包与补贴等级',
    body: `
      <div class="profile">
        <span class="av">${e.name.slice(0, 1)}</span>
        <div class="c"><b>${e.name} · ${e.age} 岁 · ${e.living}</b><span>${e.addr}</span></div>
        ${abilityPill(e.ability)}
      </div>
      <div class="steps">
        <span class="st done"><span class="n">✓</span>身份核实</span><span class="ln"></span>
        <span class="st on"><span class="n">2</span>ADL 六项</span><span class="ln"></span>
        <span class="st"><span class="n">3</span>IADL 与家庭支持</span><span class="ln"></span>
        <span class="st"><span class="n">4</span>生成等级</span>
      </div>
      <div class="dsec">ADL 六项（日常生活活动能力）</div>
      <div id="adlBox">
        ${ADL_ITEMS.map((n, i) => `
          <div class="adl-row">
            <span class="nm">${n}</span>
            <div class="seg">
              ${ADL_LEVELS.map((l, j) => `<button class="${j === (i === 2 ? 2 : i === 5 ? 1 : i === 0 || i === 3 ? 1 : 0) ? 'on' : ''}" onclick="pickSeg(this)">${l}</button>`).join('')}
            </div>
          </div>`).join('')}
      </div>

      <div class="dsec">IADL 与家庭支持（条件触发三要素）</div>
      <div class="grid2">
        ${field('工具性活动能力', `<select class="input"><option>可独立购物、就医</option><option>需协助购物、就医</option><option>完全依赖他人</option></select>`)}
        ${field('家庭支持强度', `<select class="input"><option>子女同住，支持充分</option><option>子女异地，支持不足</option><option>无亲属，依赖社会供养</option></select>`, '黄冠（2026）：条件触发需同时具备失能、支持不足与支付受限')}
      </div>
      <div style="height:10px"></div>
      <div class="grid2">
        ${field('支付能力', `<select class="input"><option>有养老金，可承担自费部分</option><option>低保 / 特困</option><option>无稳定收入</option></select>`)}
        ${field('评估日期', `<input class="input" value="2026-12-14">`)}
      </div>

      <div class="dsec">系统复算结果</div>
      <div class="total-box" style="margin-top:0">
        <div class="line"><span>ADL 原始分</span><span>10 / 18</span></div>
        <div class="line"><span>IADL 原始分</span><span>6 / 12</span></div>
        <div class="line big"><span>复算能力等级</span><span style="color:var(--amber)">中度失能（2 级）</span></div>
      </div>
      <div class="grid2" style="margin-top:10px">
        ${field('建议服务包', `<select class="input"><option>助洁 2 次/月 + 助浴 1 次/月 + 关怀探访 1 次/周</option><option>助餐 + 助洁 + 助医</option></select>`)}
        ${field('下次复评日期', `<input class="input" value="2027-06-14">`, '到期前 30 天生成待办')}
      </div>
      ${notice('评估结果公示 3 天接受邻里监督，防止「人情补贴」；5% 抽检复核。', 'warn', '⚠')}`,
    footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
      <button class="btn" onclick="toast('已保存为草稿')">存草稿</button>
      <button class="btn primary" onclick="closeModal();toast('评估已提交，进入 3 天公示期')">提交评估</button>`
  });
}

function pickSeg(el) {
  Array.from(el.parentElement.children).forEach(b => b.classList.remove('on'));
  el.classList.add('on');
}

function openAssessList() {
  modal({
    size: 'lg', title: '评估管理', sub: '评估一致性 · 复评到期 · 抽检复核',
    body: `
      <div class="kpis" style="grid-template-columns:repeat(3,1fr);margin-bottom:12px">
        <div class="kpi"><div class="k-label">本月评估</div><div class="k-val">412<small>人</small></div><div class="k-sub">平均耗时 1.8 天</div></div>
        <div class="kpi"><div class="k-label">复评到期</div><div class="k-val">318<small>人</small></div><div class="k-sub">30 天内</div></div>
        <div class="kpi alert"><div class="k-label">已逾期</div><div class="k-val">2<small>人</small></div><div class="k-sub" style="color:var(--red)">需立即安排</div></div>
      </div>
      <div class="list-check">
        ${YL.state.elders.map(e => `<div class="r ${e.overdue ? 'no' : 'ok'}"><span>${e.overdue ? '!' : '✓'}</span>
          <span>${e.name}　最近评估 ${e.lastAssess}　复评 ${e.nextAssess}</span>
          <span class="st">${ABILITY[e.ability]}</span></div>`).join('')}
      </div>
      ${notice('统一 ADL 六项判定，评估可复算；街道间标准不一的问题由此消除（抽查偏差 18% → ≤3%）。', 'info', 'ⓘ')}`,
    footer: `<button class="btn" onclick="toast('已安排 5% 抽检复核 21 人')">5% 抽检</button>
      <button class="btn primary" onclick="closeModal()">关闭</button>`
  });
}

/* ---------- 补贴资格 ---------- */
function openSubsidyApply(id) {
  const e = YL.elder(id);
  modal({
    size: 'md', title: '补贴资格申请与审核', sub: `${e.name} · 系统自动匹配，民政审批`,
    body: `
      <div class="profile"><span class="av">${e.name.slice(0, 1)}</span>
        <div class="c"><b>${e.name} · ${e.age} 岁 · ${ABILITY[e.ability]}</b><span>${e.street} ${e.community}</span></div>
        ${pill(e.subsidy, 'blue')}
      </div>
      <div class="dsec">自动匹配补贴类型</div>
      <div class="list-check">
        <div class="r ok"><span>✓</span><span>高龄津贴（≥80 岁）　¥300/月</span><span class="st">${e.age >= 80 ? '符合' : '不符合'}</span></div>
        <div class="r ok"><span>✓</span><span>失能护理补贴（能力等级 ≥2）　¥600-900/月</span><span class="st">${e.ability >= 2 ? '符合' : '不符合'}</span></div>
        <div class="r ${e.subsidy === '政府购买服务' ? 'ok' : ''}"><span>${e.subsidy === '政府购买服务' ? '✓' : '✕'}</span><span>政府购买服务（低保 / 特困 / 优抚）　¥480/月</span><span class="st">${e.subsidy === '政府购买服务' ? '符合' : '待核'}</span></div>
      </div>
      <div class="dsec">与民政补贴库比对</div>
      ${notice('比对通过：未发现重复享受。若命中重复享受，申请自动挂起并转人工复核。', 'ok', '✓')}
      <div class="dsec">审批流程</div>
      <div class="steps">
        <span class="st done"><span class="n">✓</span>申请</span><span class="ln"></span>
        <span class="st done"><span class="n">✓</span>比对</span><span class="ln"></span>
        <span class="st on"><span class="n">3</span>公示 3 天</span><span class="ln"></span>
        <span class="st"><span class="n">4</span>民政审批</span>
      </div>
      ${field('审批意见', `<textarea class="input" placeholder="如：材料齐全，同意发放…"></textarea>`)}`,
    footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
      <button class="btn" onclick="closeModal();toast('已驳回并通知申请人')">驳回</button>
      <button class="btn primary" onclick="closeModal();toast('审批通过，次月起发放')">审批通过</button>`
  });
}

function openImportElder() {
  modal({
    size: 'md', title: '批量导入档案', sub: '一数一源：与区人口库、民政补贴库对接，只读引用',
    body: `
      ${notice('跨部门数据只读共享，须签订授权协议；导入前自动比对重复与冲突。', 'warn', '🔒')}
      <div class="dsec">导入来源</div>
      <div class="chips">
        <span class="chip on">区人口库同步</span><span class="chip">民政补贴库同步</span><span class="chip">Excel 模板导入</span>
      </div>
      <div class="dsec">字段映射与冲突</div>
      <div class="list-check">
        <div class="r ok"><span>✓</span><span>姓名 / 身份证 / 出生日期</span><span class="st">自动匹配</span></div>
        <div class="r ok"><span>✓</span><span>住址 · 已街道标准化</span><span class="st">自动匹配</span></div>
        <div class="r"><span>…</span><span>电话 / 家属信息 · 12.4% 缺失</span><span class="st" style="color:var(--amber)">需补录</span></div>
        <div class="r no"><span>!</span><span>3 条身份证号重复</span><span class="st">待人工处理</span></div>
      </div>`,
    footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
      <button class="btn primary" onclick="closeModal();toast('已导入 128 条，3 条冲突已挂起')">开始导入</button>`
  });
}

/* ============================================================
   5. 告警中心
   ============================================================ */
function adminAlerts() {
  const open = YL.state.alerts.filter(a => a.status === '待响应');
  const all = YL.state.alerts;
  const list = A.alertTab === 'open' ? all.filter(a => a.status !== '已关闭') : all;

  return `
    <div class="page-h">
      <div><h2>告警中心</h2><p>3 秒必达 · 30 秒升级 · 5 分钟升级至领导（FR-11 / FR-12 / UC-07）</p></div>
      <div class="actions">
        <button class="btn" onclick="openAlertConfig()">告警规则</button>
        <button class="btn danger" onclick="openAlertSimulate()">模拟终端上报</button>
      </div>
    </div>

    ${open.length ? `
    <div class="alert-hero" style="margin-bottom:14px">
      <div class="l1"><span class="live"></span>未闭环告警 ${open.length} 条 · 需立即处置</div>
      <h3>${YL.elder(open[0].elderId).name} · ${open[0].type}</h3>
      <p>${YL.elder(open[0].elderId).addr} · ${open[0].time} 触发 · 已等待 ${open[0].elapsed} 秒</p>
      <div class="timer"><span class="num">${open[0].elapsed}s</span><div class="tk"><i style="width:${Math.min(100, open[0].elapsed / 30 * 100)}%"></i></div>
        <button class="btn sm" style="background:rgba(255,255,255,.2);border-color:rgba(255,255,255,.4);color:#fff" onclick="openAlertHandle('${open[0].id}')">立即处置</button>
      </div>
    </div>` : ''}

    <div class="grid-2">
      <div class="card">
        <div class="card-h">
          <h3>告警列表</h3><span class="spacer"></span>
          <div class="seg">
            <button class="${A.alertTab === 'open' ? 'on' : ''}" onclick="A.alertTab='open';renderAdmin()">未闭环</button>
            <button class="${A.alertTab === 'all' ? 'on' : ''}" onclick="A.alertTab='all';renderAdmin()">全部</button>
          </div>
        </div>
        <div class="card-b flush">
          <table class="tbl">
            <thead><tr><th>级别</th><th>类型</th><th>老人 / 地址</th><th>设备</th><th>触发时间</th><th>状态</th><th class="act">操作</th></tr></thead>
            <tbody>
              ${list.map(a => `
                <tr>
                  <td>${pill('L' + a.level, a.level === 1 ? 'red' : a.level === 2 ? 'amber' : 'slate')}</td>
                  <td class="name">${a.type}</td>
                  <td>${YL.elder(a.elderId).name}<div class="tiny faint">${a.addr}</div></td>
                  <td class="tiny">${a.device}</td>
                  <td class="tiny">${a.time}<div class="faint">已等待 ${a.elapsed}s</div></td>
                  <td>${statusPill(a.status)}</td>
                  <td class="act">
                    ${a.status === '待响应' ? `<button class="warn" onclick="openAlertHandle('${a.id}')">处置</button>` : `<button onclick="openAlertDetail('${a.id}')">详情</button>`}
                  </td>
                </tr>`).join('')}
            </tbody>
          </table>
        </div>
      </div>

      <div class="stack">
        <div class="card">
          <div class="card-h"><h3>告警分级与升级</h3></div>
          <div class="card-b">
            <div class="list-check">
              <div class="r no"><span>L1</span><span>SOS 紧急呼叫 · 3 秒必达 · 30 秒升级街道值班</span><span class="st">最高</span></div>
              <div class="r"><span>L2</span><span>跌倒检测 · 30 秒响应</span><span class="st" style="color:var(--amber)">高</span></div>
              <div class="r"><span>L3</span><span>体征异常 · 5 分钟响应</span><span class="st">中</span></div>
              <div class="r"><span>L4</span><span>设备离线 · 转网格员核实</span><span class="st">低</span></div>
            </div>
            ${notice('升级链：调度端（30s）→ 街道值班手机（5min）→ 值班领导；每次转派生成独立记录。', 'neutral', 'ⓘ')}
          </div>
        </div>
        <div class="card">
          <div class="card-h"><h3>设备在线状态</h3><span class="spacer"></span><span class="muted tiny">2 万台</span></div>
          <div class="card-b">
            <div class="rank">
              <div class="r"><span class="nm">SOS 按钮</span><span class="track"><i style="width:97%"></i></span><span class="vl">97%</span></div>
              <div class="r"><span class="nm">智能手环</span><span class="track"><i style="width:92%"></i></span><span class="vl">92%</span></div>
              <div class="r"><span class="nm">门磁</span><span class="track"><i style="width:88%"></i></span><span class="vl">88%</span></div>
            </div>
            ${notice('心跳超时 3 次判定离线，超过 12 小时生成 L4 告警并转派网格员。', 'warn', '⚠')}
          </div>
        </div>
      </div>
    </div>
  `;
}

function openAlertDetail(id) {
  const a = YL.alert(id), e = YL.elder(a.elderId);
  modal({
    size: 'md', title: `告警详情 · ${a.type}`, sub: `${a.id} · L${a.level} · ${a.status}`,
    body: `
      <div class="profile"><span class="av amber">${e.name.slice(0, 1)}</span>
        <div class="c"><b>${e.name} · ${e.age} 岁 · ${e.living}</b><span>${a.addr} · 设备 ${a.device}</span></div>
        ${statusPill(a.status)}
      </div>
      <div class="kv"><span class="k">触发时间</span><span class="v">${a.time}</span></div>
      <div class="kv"><span class="k">响应时长</span><span class="v">${a.elapsed} 秒</span></div>
      <div class="kv"><span class="k">处置人</span><span class="v">${a.resp || '—'}</span></div>
      <div class="kv"><span class="k">处置结果</span><span class="v">${a.result || '—'}</span></div>
      <div class="dsec">处置轨迹</div>
      <div class="timeline">
        ${(a.trace || []).map((t, i, arr) => `
          <div class="tl ${i < arr.length - 1 ? 'done' : 'now'}"><span class="nd"></span>
            <div class="c"><b>${t[1]}</b></div><span class="tm">${t[0]}</span></div>`).join('')}
      </div>
      ${notice('告警不可由系统自动关闭；误报须记录原因并纳入服务商与街道考核。', 'warn', '⚠')}`,
    footer: `<button class="btn" onclick="closeModal();openAlertHandle('${id}')">继续处置</button>
      <button class="btn ghost" onclick="closeModal()">关闭</button>`
  });
}

function openAlertHandle(id) {
  const a = YL.alert(id), e = YL.elder(a.elderId);
  modal({
    size: 'md', title: '告警处置', sub: '每一步操作实时写入预警记录，处置完成后触发 24 小时回访',
    body: `
      <div class="alert-hero">
        <div class="l1"><span class="live"></span>L${a.level} · ${a.type}</div>
        <h3>${e.name} · ${e.addr.split(' ').pop()}</h3>
        <p>${e.living} · ${ABILITY[e.ability]} · ${e.device} 触发 · ${a.time} 上报</p>
      </div>
      <div class="dsec">处置动作（按顺序执行）</div>
      <div class="list-check">
        <div class="r ok"><span>1</span><span>呼叫老人终端 / 电话回拨</span><span class="st" style="color:var(--green)" onclick="toast('正在呼叫老人…')">执行</span></div>
        <div class="r"><span>2</span><span>通知主监护人 ${e.family}</span><span class="st" style="color:var(--blue)" onclick="toast('已推送短信与电话外呼')">执行</span></div>
        <div class="r"><span>3</span><span>通知网格员上门核实</span><span class="st" style="color:var(--blue)" onclick="toast('已派单给网格员周敏')">执行</span></div>
        <div class="r"><span>4</span><span>需要急救：转接 120 并推送地址与病史摘要</span><span class="st" style="color:var(--red)" onclick="openTransfer120('${a.id}')">执行</span></div>
      </div>
      <div class="dsec">处置结论</div>
      <div class="grid2">
        ${field('老人状态', `<select class="input"><option>已确认安全</option><option>需上门查看</option><option>已送医</option><option>无法联系</option></select>`)}
        ${field('是否误报', `<select class="input"><option>否</option><option>是（按键测试）</option><option>是（设备故障）</option></select>`)}
      </div>
      <div style="height:10px"></div>
      ${field('处置记录', `<textarea class="input">13:58 调度员电话联系老人，老人称头晕；已通知长子王小军与网格员周敏；14:05 网格员到达现场。</textarea>`, '', true)}
      ${notice('所有告警纳入服务商与街道考核；误报须记录原因，否则不予闭环。', 'warn', '⚠')}`,
    footer: `<button class="btn ghost" onclick="closeModal()">稍后处理</button>
      <button class="btn" onclick="closeModal();toast('已转派，升级至街道值班')">升级转派</button>
      <button class="btn primary" onclick="closeAlertDone('${id}')">处置完成</button>`
  });
}

function closeAlertDone(id) {
  const a = YL.alert(id);
  a.status = '已关闭';
  a.resp = YL.state.now + ' 调度员张敏';
  a.result = '已确认安全，网格员上门查看';
  a.trace.push([YL.state.now, '处置完成：已确认安全，触发 24h 回访']);
  YL.save();
  closeModal();
  toast('告警已处置，24 小时内将自动回访');
  renderAdmin();
}

function openTransfer120(id) {
  const a = YL.alert(id), e = YL.elder(a.elderId);
  modal({
    size: 'sm', title: '转接 120 急救', sub: '系统不替代急救，仅推送必要信息',
    body: `
      ${notice('将向 120 推送：地址、老人基本信息、病史摘要、紧急联系人。', 'danger', '🚑')}
      <div class="kv"><span class="k">地址</span><span class="v">${e.addr}</span></div>
      <div class="kv"><span class="k">病史摘要</span><span class="v">高血压、脑梗史（2023）</span></div>
      <div class="kv"><span class="k">过敏史</span><span class="v">青霉素</span></div>
      <div class="kv"><span class="k">紧急联系人</span><span class="v">${e.family} ${e.familyPhone}</span></div>
      ${field('转接备注', `<input class="input" placeholder="如：老人意识清醒，无法站立">`)}`,
    footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
      <button class="btn danger" onclick="closeModal();toast('已转接 120，通话已录音')">确认转接</button>`
  });
}

function openAlertSimulate() {
  modal({
    size: 'md', title: '模拟终端上报', sub: '用于演练与联调，不写入生产台账',
    body: `
      <div class="grid2">
        ${field('模拟老人', `<select class="input" id="simElder">
          ${YL.state.elders.map(e => `<option value="${e.id}">${e.name} · ${e.street}</option>`).join('')}
        </select>`)}
        ${field('告警类型', `<select class="input" id="simType">
          <option>SOS 紧急呼叫</option><option>跌倒检测</option><option>体征异常</option><option>设备离线</option>
        </select>`)}
      </div>
      <div style="height:10px"></div>
      ${field('模拟设备', `<select class="input"><option>SOS 按钮 DEV-0031</option><option>智能手环 DEV-0042</option><option>门磁 DEV-0055</option></select>`)}
      ${notice('模拟上报走同一条告警链路（MQTT 网关 → 告警服务 → 调度端独立通道），用于验证 3 秒必达。', 'info', 'ⓘ')}`,
    footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
      <button class="btn danger" onclick="simulateAlert()">上报</button>`
  });
}

function simulateAlert() {
  const elderId = $('#simElder').value;
  const type = $('#simType').value;
  const level = type === 'SOS 紧急呼叫' ? 1 : type === '跌倒检测' ? 2 : type === '体征异常' ? 3 : 4;
  YL.state.alerts.unshift({
    id: 'AL' + Date.now().toString().slice(-8), elderId, device: 'SOS 按钮', type, level,
    time: YL.state.now, elapsed: 0, status: '待响应', resp: '', result: '',
    addr: YL.elder(elderId).addr,
    trace: [[YL.state.now, `模拟终端上报 ${type}`], [YL.state.now, '告警落库，推送调度端独立通道']]
  });
  YL.save();
  closeModal();
  toast('告警已上报，调度端已弹窗');
  A.page = 'alerts';
  renderAdmin();
}

function openAlertConfig() {
  modal({
    size: 'md', title: '告警规则配置', sub: '规则版本化，变更走评审而非开发（NFR-08）',
    body: `
      <div class="grid2">
        ${field('L1 响应时限', `<input class="input" value="30 秒">`, '超时自动升级')}
        ${field('升级目标', `<select class="input"><option>街道值班手机</option><option>值班领导</option></select>`)}
      </div>
      <div style="height:10px"></div>
      <div class="grid2">
        ${field('L2 响应时限', `<input class="input" value="5 分钟">`)}
        ${field('设备离线判定', `<select class="input"><option>心跳超时 3 次</option><option>心跳超时 5 次</option></select>`)}
      </div>
      <div class="dsec">风险放大因子</div>
      <div class="list-check">
        <div class="r ok"><span>✓</span><span>独居老人（权重 +20%）</span><span class="st">启用</span></div>
        <div class="r ok"><span>✓</span><span>重度失能（权重 +20%）</span><span class="st">启用</span></div>
        <div class="r"><span>○</span><span>无紧急联系人（权重 +30%）</span><span class="st">未启用</span></div>
      </div>
      ${notice('规则版本 R-ALERT-2026Q4；历史告警按发生时点规则计算响应 SLA。', 'neutral', 'ⓘ')}`,
    footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
      <button class="btn primary" onclick="closeModal();toast('告警规则已发布，版本 R-ALERT-2026Q5')">保存并发布</button>`
  });
}

/* ============================================================
   6. 结算对账
   ============================================================ */
function adminSettle() {
  const s = YL.state.settle;
  const tot = s.providers.reduce((a, p) => ({ orders: a.orders + p.orders, sub: a.sub + p.subsidy, self: a.self + p.self }), { orders: 0, sub: 0, self: 0 });

  return `
    <div class="page-h">
      <div><h2>结算对账</h2><p>规则计算 + 四方勾稽（账单 × 支付流水 × 服务商对账单 × 民政拨付单）（FR-09 / FR-10）</p></div>
      <div class="actions">
        <select class="input" style="width:150px"><option>${s.month}</option><option>2026年10月</option><option>2026年9月</option></select>
        <button class="btn" onclick="openReconcileRule()">对账规则</button>
        <button class="btn primary" onclick="openApproveSubsidy()">生成拨付单</button>
      </div>
    </div>

    <div class="kpis" style="grid-template-columns:repeat(4,1fr)">
      <div class="kpi"><div class="k-label">本月工单</div><div class="k-val">${tot.orders.toLocaleString()}<small>单</small></div><div class="k-sub">已结算 100%</div></div>
      <div class="kpi"><div class="k-label">补贴金额</div><div class="k-val">${money0(tot.sub)}</div><div class="k-sub">民政承担</div></div>
      <div class="kpi"><div class="k-label">自费金额</div><div class="k-val">${money0(tot.self)}</div><div class="k-sub">已支付 99.4%</div></div>
      <div class="kpi alert"><div class="k-label">差异挂起</div><div class="k-val">1<small>家</small></div><div class="k-sub" style="color:var(--red)">颐康 · 差额 ¥1,240</div></div>
    </div>

    <div class="grid-2">
      <div class="card">
        <div class="card-h"><h3>服务商结算单</h3><span class="spacer"></span><span class="muted tiny">T+1 生成账单 · 每月 5 日前完成审核</span></div>
        <div class="card-b flush">
          <table class="tbl">
            <thead><tr><th>服务商</th><th>工单数</th><th>补贴额</th><th>自费额</th><th>状态</th><th class="act">操作</th></tr></thead>
            <tbody>
              ${s.providers.map(p => `
                <tr>
                  <td class="name">${YL.provider(p.provider).name.slice(0, 8)}</td>
                  <td class="num">${p.orders}</td>
                  <td class="num">${money0(p.subsidy)}</td>
                  <td class="num">${money0(p.self)}</td>
                  <td>${statusPill(p.status)}</td>
                  <td class="act">
                    ${p.status === '差异挂起' ? `<button class="warn" onclick="openReconcileDiff('${p.provider}')">处理差异</button>` : ''}
                    <button onclick="openSettleDetail('${p.provider}')">明细</button>
                  </td>
                </tr>`).join('')}
            </tbody>
          </table>
        </div>
      </div>

      <div class="stack">
        <div class="card">
          <div class="card-h"><h3>四方勾稽</h3><span class="spacer"></span>${pill('差异 1 笔', 'red')}</div>
          <div class="card-b">
            <div class="list-check">
              <div class="r ok"><span>✓</span><span>账单（E8 → D15）</span><span class="st">12,846 笔</span></div>
              <div class="r ok"><span>✓</span><span>支付流水</span><span class="st">12,840 笔</span></div>
              <div class="r no"><span>!</span><span>服务商对账单（颐康）</span><span class="st">差 6 笔</span></div>
              <div class="r"><span>…</span><span>民政拨付单</span><span class="st" style="color:var(--amber)">待生成</span></div>
            </div>
            ${notice('差异自动挂起不超过 3 个工作日；差异明细须逐笔勾稽并留存处置结论。', 'warn', '⚠')}
          </div>
        </div>

        <div class="card">
          <div class="card-h"><h3>补贴执行进度</h3></div>
          <div class="card-b">
            <div class="rank">
              <div class="r"><span class="nm">高龄津贴</span><span class="track"><i style="width:96%"></i></span><span class="vl">96%</span></div>
              <div class="r"><span class="nm">失能护理</span><span class="track"><i style="width:88%"></i></span><span class="vl">88%</span></div>
              <div class="r"><span class="nm">政府购买</span><span class="track"><i style="width:74%"></i></span><span class="vl">74%</span></div>
            </div>
            <div class="notice neutral" style="margin-top:12px">补贴规则由民政制定，系统只负责执行；规则变更走版本化配置，不改代码。</div>
          </div>
        </div>
      </div>
    </div>
  `;
}

function openSettleDetail(pvId) {
  const p = YL.provider(pvId);
  const rows = [
    ['SO...0028', '王秀英', '助洁', 60, 36, 24, '已付', '正常'],
    ['SO...0031', '李国栋', '助餐', 18, 12.6, 5.4, '已付', '正常'],
    ['SO...0033', '张淑芬', '助浴', 120, 96, 24, '未付', '正常'],
    ['SO...0019', '张淑芬', '压疮护理', 150, 135, 15, '已付', '正常'],
    ['SO...0042', '陈桂芳', '助餐', 18, 18, 0, '已付', '正差异'],
    ['SO...0047', '王秀英', '关怀探访', 20, 20, 0, '已付', '正常']
  ];
  modal({
    size: 'lg', title: `${p.name} · ${YL.state.settle.month}结算明细`,
    sub: `共 ${YL.state.settle.providers.find(x => x.provider === pvId).orders} 单 · 补贴 ${money0(YL.state.settle.providers.find(x => x.provider === pvId).subsidy)}`,
    body: `
      <div class="list-check" style="margin-bottom:12px">
        <div class="r ok"><span>✓</span><span>服务商对账单</span><span class="st">已上传 12-04</span></div>
        <div class="r ok"><span>✓</span><span>系统账单汇总</span><span class="st">已生成</span></div>
        <div class="r ${pvId === 'PV-03' ? 'no' : 'ok'}"><span>${pvId === 'PV-03' ? '!' : '✓'}</span><span>逐笔勾稽</span><span class="st">${pvId === 'PV-03' ? '6 笔差异' : '一致'}</span></div>
      </div>
      <table class="tbl">
        <thead><tr><th>工单号</th><th>老人</th><th>项目</th><th class="num">合计</th><th class="num">补贴</th><th class="num">自费</th><th>支付</th><th>勾稽</th></tr></thead>
        <tbody>
          ${rows.map(r => `<tr>
            <td class="tiny muted">${r[0]}</td><td>${r[1]}</td><td class="tiny">${r[2]}</td>
            <td class="num">${money(r[3])}</td><td class="num">${money(r[4])}</td><td class="num">${money(r[5])}</td>
            <td class="tiny">${r[6]}</td>
            <td>${pill(r[7], r[7] === '正常' ? 'green' : 'red')}</td>
          </tr>`).join('')}
        </tbody>
      </table>
      ${notice('金额以分为单位整数运算，账单生成后不可修改，差异只能通过冲正单处理。', 'neutral', 'ⓘ')}`,
    footer: `<button class="btn" onclick="toast('对账单已下载（带水印）')">下载对账单</button>
      <button class="btn primary" onclick="closeModal();toast('已确认对账，进入拨付流程')">确认对账</button>`
  });
}

function openReconcileDiff(pvId) {
  modal({
    size: 'lg', title: '差异处理 · 颐康养老服务有限公司', sub: '差异自动挂起，逐笔勾稽并留存处置结论',
    body: `
      ${notice('发现 6 笔金额差异，合计 ¥1,240.00。服务商对账单与系统账单在「助餐」项目上单价不一致。', 'danger', '!')}
      <table class="tbl" style="margin-top:12px">
        <thead><tr><th>工单号</th><th>项目</th><th class="num">系统账单</th><th class="num">服务商对账</th><th class="num">差额</th><th>原因</th></tr></thead>
        <tbody>
          <tr><td class="tiny muted">SO...0042</td><td class="tiny">助餐</td><td class="num">¥18.00</td><td class="num">¥20.00</td><td class="num" style="color:var(--red)">+¥2.00</td><td class="tiny">未按新价格目录</td></tr>
          <tr><td class="tiny muted">SO...0051</td><td class="tiny">助餐</td><td class="num">¥18.00</td><td class="num">¥20.00</td><td class="num" style="color:var(--red)">+¥2.00</td><td class="tiny">未按新价格目录</td></tr>
          <tr><td class="tiny muted">SO...0068</td><td class="tiny">助餐</td><td class="num">¥18.00</td><td class="num">¥20.00</td><td class="num" style="color:var(--red)">+¥2.00</td><td class="tiny">重复计费</td></tr>
          <tr><td class="tiny muted">SO...0073</td><td class="tiny">助餐</td><td class="num">¥36.00</td><td class="num">¥38.00</td><td class="num" style="color:var(--red)">+¥2.00</td><td class="tiny">未按新价格目录</td></tr>
          <tr><td class="tiny muted">SO...0080</td><td class="tiny">助餐</td><td class="num">¥18.00</td><td class="num">¥20.00</td><td class="num" style="color:var(--red)">+¥2.00</td><td class="tiny">未按新价格目录</td></tr>
          <tr><td class="tiny muted">SO...0091</td><td class="tiny">助餐</td><td class="num">¥18.00</td><td class="num">¥20.00</td><td class="num" style="color:var(--red)">+¥2.00</td><td class="tiny">未按新价格目录</td></tr>
        </tbody>
      </table>
      <div class="dsec">处置方式</div>
      <div class="chips">
        <span class="chip on">以系统账单为准，服务商调整对账单</span><span class="chip">发起冲正单</span><span class="chip">提交民政裁定</span>
      </div>
      ${field('处置说明', `<textarea class="input">价格目录 R-2026Q4 于 10-01 生效，服务商仍按旧价 R-2026Q3 结算，差异以系统账单为准。</textarea>`)}`,
    footer: `<button class="btn ghost" onclick="closeModal()">稍后</button>
      <button class="btn" onclick="toast('已通知服务商重新上传对账单')">通知服务商</button>
      <button class="btn primary" onclick="closeModal();toast('差异已处置，结算单解除挂起')">处置完成</button>`
  });
}

function openReconcileRule() {
  modal({
    size: 'md', title: '对账规则', sub: '分单位整数运算 · 日终对账 · 差异自动挂起',
    body: `
      <div class="list-check">
        <div class="r ok"><span>✓</span><span>账单差额容忍度：0 笔（严格一致）</span><span class="st">启用</span></div>
        <div class="r ok"><span>✓</span><span>日终对账时间：每日 01:00</span><span class="st">启用</span></div>
        <div class="r ok"><span>✓</span><span>差异挂起上限：3 个工作日</span><span class="st">启用</span></div>
        <div class="r ok"><span>✓</span><span>账单锁定：生成后不可修改，仅冲正</span><span class="st">启用</span></div>
      </div>
      ${notice('补贴规则由民政制定、系统不得自行变更；金额全程整数运算，消除浮点误差。', 'neutral', '🔒')}`,
    footer: `<button class="btn primary" onclick="closeModal()">关闭</button>`
  });
}

function openApproveSubsidy() {
  modal({
    size: 'md', title: '生成月度拨付单', sub: '民政审核后生成拨付单，与服务商结算单逐笔对应',
    body: `
      <div class="total-box" style="margin-top:0">
        <div class="line"><span>结算月份</span><span>${YL.state.settle.month}</span></div>
        <div class="line"><span>服务商</span><span>5 家</span></div>
        <div class="line"><span>工单</span><span>3,874 单</span></div>
        <div class="line"><span>补贴合计</span><span>¥726,600.00</span></div>
        <div class="line"><span>自费合计</span><span>¥186,100.00</span></div>
        <div class="line big"><span>拨付金额</span><span>¥726,600.00</span></div>
      </div>
      ${notice('存在 1 家「差异挂起」服务商，其拨付单将单独生成，不阻塞其他服务商拨付。', 'warn', '⚠')}
      <div class="dsec">审核流程</div>
      <div class="steps">
        <span class="st done"><span class="n">✓</span>系统汇总</span><span class="ln"></span>
        <span class="st done"><span class="n">✓</span>财务复核</span><span class="ln"></span>
        <span class="st on"><span class="n">3</span>民政审核</span><span class="ln"></span>
        <span class="st"><span class="n">4</span>拨付</span>
      </div>
      ${field('审核意见', `<textarea class="input">本月补贴金额与工单量匹配，同意拨付；颐康差异部分待处置后补拨。</textarea>`)}`,
    footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
      <button class="btn primary" onclick="closeModal();toast('拨付单已生成并提交财务，编号 PV-2026-12')">审核通过并生成</button>`
  });
}

/* ============================================================
   7. 投诉回访
   ============================================================ */
function adminComplaints() {
  const list = YL.state.complaints;
  return `
    <div class="page-h">
      <div><h2>投诉回访</h2><p>受理—定级—处置—回访—归档五段留痕，24 小时内回访（FR-13 / UC-08）</p></div>
      <div class="actions">
        <button class="btn" onclick="openComplaintStatistics()">投诉分析</button>
        <button class="btn primary" onclick="openComplaintNew()">受理投诉</button>
      </div>
    </div>

    <div class="grid-2">
      <div class="card">
        <div class="card-h"><h3>投诉工单</h3><span class="spacer"></span><span class="muted tiny">本月 18 件 · 成立 4 件</span></div>
        <div class="card-b flush">
          <table class="tbl">
            <thead><tr><th>投诉编号</th><th>类型</th><th>相关工单</th><th>服务商</th><th>级别</th><th>状态</th><th class="act">操作</th></tr></thead>
            <tbody>
              ${list.map(c => `
                <tr>
                  <td class="tiny muted">${c.id}</td>
                  <td class="name">${c.type}</td>
                  <td class="tiny">…${c.orderId.slice(-4)}</td>
                  <td class="tiny">${YL.provider(c.provider).name.slice(0, 4)}</td>
                  <td>${pill(c.level, c.level === '较重' ? 'amber' : 'slate')}</td>
                  <td>${statusPill(c.status)}</td>
                  <td class="act"><button onclick="openComplaintDetail('${c.id}')">${c.status === '处理中' ? '处理' : '详情'}</button></td>
                </tr>`).join('')}
            </tbody>
          </table>
        </div>
      </div>

      <div class="stack">
        <div class="card">
          <div class="card-h"><h3>低分工单自动触发回访</h3></div>
          <div class="card-b">
            <div class="list-check">
              <div class="r no"><span>!</span><span>SO...0019 张淑芬 · 评价 2 星（时长不足）</span><span class="st">待回访</span></div>
              <div class="r"><span>…</span><span>SO...0031 李国栋 · 评价 4 星</span><span class="st">无需回访</span></div>
              <div class="r"><span>…</span><span>SO...0035 刘万山 · 评价 3 星</span><span class="st">观察</span></div>
            </div>
            ${notice('低分工单（≤3 星）自动生成回访任务，24 小时内由监管员完成。', 'warn', '⚠')}
          </div>
        </div>
        <div class="card">
          <div class="card-h"><h3>满意度分布</h3></div>
          <div class="card-b">
            <div class="rank">
              <div class="r"><span class="nm">5 星</span><span class="track"><i style="width:72%"></i></span><span class="vl">72%</span></div>
              <div class="r"><span class="nm">4 星</span><span class="track"><i style="width:20%"></i></span><span class="vl">20%</span></div>
              <div class="r"><span class="nm">3 星</span><span class="track"><i style="width:6%"></i></span><span class="vl">6%</span></div>
              <div class="r"><span class="nm">≤2 星</span><span class="track"><i style="width:2%;background:linear-gradient(90deg,#fda4af,#e11d48)"></i></span><span class="vl">2%</span></div>
            </div>
            <div class="notice neutral" style="margin-top:12px">目标：≥4 星占比 92%；当前 92%。</div>
          </div>
        </div>
      </div>
    </div>
  `;
}

function openComplaintDetail(id) {
  const c = YL.state.complaints.find(x => x.id === id);
  const e = YL.elder(c.elderId);
  modal({
    size: 'md', title: `投诉 · ${c.type}`, sub: `${c.id} · ${c.time} · ${c.status}`,
    body: `
      <div class="profile"><span class="av amber">${(e.name || '?').slice(0, 1)}</span>
        <div class="c"><b>${e.name} · ${e.age} 岁 · ${e.living}</b><span>相关工单 ${c.orderId}</span></div>
        ${statusPill(c.status)}
      </div>
      <div class="kv"><span class="k">投诉内容</span><span class="v" style="font-weight:500">${c.content}</span></div>
      <div class="kv"><span class="k">服务商</span><span class="v">${YL.provider(c.provider).name}</span></div>
      <div class="kv"><span class="k">处理人</span><span class="v">${c.owner}</span></div>
      ${c.reply ? `<div class="kv"><span class="k">处理结果</span><span class="v">${c.reply}</span></div>` : ''}

      <div class="dsec">五段留痕</div>
      <div class="timeline">
        <div class="tl done"><span class="nd"></span><div class="c"><b>受理</b><span>客服工单系统录入</span></div><span class="tm">${c.time}</span></div>
        <div class="tl done"><span class="nd"></span><div class="c"><b>定级</b><span>${c.level} · 分配 ${c.owner}</span></div><span class="tm">+8min</span></div>
        <div class="tl ${c.status === '已完成' ? 'done' : 'now'}"><span class="nd"></span><div class="c"><b>处置</b><span>${c.reply || '正在核实服务轨迹与定位'}</span></div><span class="tm">—</span></div>
        <div class="tl"><span class="nd"></span><div class="c"><b>回访</b><span>${c.visit || '待回访'}</span></div><span class="tm">—</span></div>
        <div class="tl"><span class="nd"></span><div class="c"><b>归档</b><span>纳入服务商季度评分</span></div><span class="tm">—</span></div>
      </div>

      ${c.status === '处理中' ? `
        <div class="dsec">处理动作</div>
        <div class="grid2">
          ${field('定级', `<select class="input"><option>一般</option><option>较重</option><option>重大</option></select>`)}
          ${field('是否成立', `<select class="input"><option>成立</option><option>部分成立</option><option>不成立</option></select>`)}
        </div>
        <div style="height:10px"></div>
        ${field('处理意见', `<textarea class="input" placeholder="如：经查签到定位与服务照片不一致…"></textarea>`)}` : ''}`,
    footer: c.status === '处理中'
      ? `<button class="btn ghost" onclick="closeModal()">稍后</button>
         <button class="btn" onclick="closeModal();toast('已通知服务商提交说明')">通知服务商</button>
         <button class="btn primary" onclick="closeComplaint('${c.id}')">处置完成</button>`
      : `<button class="btn" onclick="closeModal();toast('已生成回访记录')">回访记录</button>
         <button class="btn primary" onclick="closeModal()">关闭</button>`
  });
}

function closeComplaint(id) {
  const c = YL.state.complaints.find(x => x.id === id);
  c.status = '已完成';
  c.reply = c.reply || '已核实：服务时长不足，服务商补做一次服务并扣 2 分';
  c.visit = '待 24h 内回访';
  YL.save();
  closeModal();
  toast('投诉已处置，24 小时内回访');
  renderAdmin();
}

function openComplaintNew() {
  modal({
    size: 'md', title: '受理投诉', sub: '投诉有编号、有责任人、有时限',
    body: `
      <div class="grid2">
        ${field('投诉人', `<select class="input"><option>王秀英（老人本人）</option><option>王小军（家属）</option><option>李国栋（老人本人）</option></select>`)}
        ${field('关联工单', `<select class="input"><option>SO20261214000028 · 助洁</option><option>SO20261213000019 · 压疮护理</option></select>`)}
      </div>
      <div style="height:10px"></div>
      <div class="grid2">
        ${field('投诉类型 <span class="req">*</span>', `<select class="input"><option>服务时长不足</option><option>服务态度</option><option>费用争议</option><option>超时未到</option><option>服务未做</option><option>其他</option></select>`, '', true)}
        ${field('紧急程度', `<select class="input"><option>一般</option><option>较重（涉安全）</option><option>重大（涉舆情）</option></select>`)}
      </div>
      <div style="height:10px"></div>
      ${field('投诉内容 <span class="req">*</span>', `<textarea class="input" placeholder="请如实记录投诉人陈述，避免主观判断…"></textarea>`, '', true)}
      ${notice('受理后自动生成投诉编号并短信告知投诉人；24 小时内必须完成首次回访。', 'info', 'ⓘ')}`,
    footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
      <button class="btn primary" onclick="closeModal();toast('投诉已受理，编号 CP-2026-0419')">受理</button>`
  });
}

function openComplaintStatistics() {
  modal({
    size: 'md', title: '投诉分析', sub: '按类型、服务商、时段分析，支撑服务商信用评分',
    body: `
      <div class="dsec">投诉类型分布（本月 18 件）</div>
      <div class="rank">
        <div class="r"><span class="nm">服务时长</span><span class="track"><i style="width:38%"></i></span><span class="vl">7</span></div>
        <div class="r"><span class="nm">超时未到</span><span class="track"><i style="width:27%"></i></span><span class="vl">5</span></div>
        <div class="r"><span class="nm">服务态度</span><span class="track"><i style="width:17%"></i></span><span class="vl">3</span></div>
        <div class="r"><span class="nm">费用争议</span><span class="track"><i style="width:11%"></i></span><span class="vl">2</span></div>
        <div class="r"><span class="nm">其他</span><span class="track"><i style="width:6%"></i></span><span class="vl">1</span></div>
      </div>
      <div class="dsec">服务商投诉率（每百单）</div>
      <div class="list-check">
        <div class="r no"><span>!</span><span>暖心社区服务社</span><span class="st">2.2 件 / 百单</span></div>
        <div class="r"><span>—</span><span>安康为老服务中心</span><span class="st">0.6 件 / 百单</span></div>
        <div class="r ok"><span>✓</span><span>康乐家政服务有限公司</span><span class="st">0.2 件 / 百单</span></div>
      </div>
      ${notice('投诉率占服务商信用评分 20% 权重；连续两季度偏高将约谈并限期整改。', 'warn', '⚠')}`,
    footer: `<button class="btn primary" onclick="closeModal()">关闭</button>`
  });
}

/* ============================================================
   8. 统计报表
   ============================================================ */
function adminReports() {
  return `
    <div class="page-h">
      <div><h2>统计报表</h2><p>工单量 · 响应时长 · 补贴执行 · 服务商排名（FR-15 / UC-10）</p></div>
      <div class="actions">
        <select class="input" style="width:130px"><option>本月</option><option>本季</option><option>本年</option></select>
        <button class="btn" onclick="openExportReport()">导出</button>
        <button class="btn primary" onclick="toast('报表已刷新')">刷新数据</button>
      </div>
    </div>

    <div class="kpis" style="grid-template-columns:repeat(4,1fr)">
      <div class="kpi"><div class="k-label">本月工单</div><div class="k-val">12,846<small>单</small></div><div class="k-sub">环比 <b>+8.2%</b></div></div>
      <div class="kpi"><div class="k-label">工单线上率</div><div class="k-val">100<small>%</small></div><div class="k-sub">目标 100%</div></div>
      <div class="kpi"><div class="k-label">平均派单时长</div><div class="k-val">18<small>分钟</small></div><div class="k-sub">目标 ≤30 分钟</div></div>
      <div class="kpi"><div class="k-label">结算差错率</div><div class="k-val">0.14<small>%</small></div><div class="k-sub">目标 ≤0.2%</div></div>
    </div>

    <div class="grid-2b" style="margin-bottom:14px">
      <div class="card">
        <div class="card-h"><h3>近 7 日工单量</h3><span class="spacer"></span><span class="muted tiny">合计 729 单</span></div>
        <div class="card-b">${bars(YL.state.charts.week, YL.state.charts.weeks, 6)}</div>
      </div>
      <div class="card">
        <div class="card-h"><h3>服务类别结构</h3><span class="spacer"></span><button class="link" onclick="aGo('config')">项目目录 ›</button></div>
        <div class="card-b">
          <div class="rank">
            ${[['助餐', 38], ['助洁', 24], ['助医', 14], ['助浴', 9], ['关怀探访', 8], ['其他', 7]].map(([k, v]) => `
              <div class="r"><span class="nm">${k}</span><span class="track"><i style="width:${v}%"></i></span><span class="vl">${v}%</span></div>`).join('')}
          </div>
          <div class="notice neutral" style="margin-top:12px">发展型服务（关怀探访 / 文娱）占比 8%，较去年提升 3 个百分点。</div>
        </div>
      </div>
    </div>

    <div class="grid-2">
      <div class="card">
        <div class="card-h"><h3>目标达成看板</h3><span class="spacer"></span>${pill('全部达标', 'green')}</div>
        <div class="card-b flush">
          <table class="tbl">
            <thead><tr><th>指标</th><th>基线</th><th>目标</th><th>当前</th><th>状态</th></tr></thead>
            <tbody>
              ${[
                ['工单线上率', '电话 / 纸质', '100%', '100%', '达标'],
                ['丢单率', '3.1%', '≤0.5%', '0.0%', '达标'],
                ['结算差错率', '5.4%', '≤0.2%', '0.14%', '达标'],
                ['签到签退率', '自报', '100%', '99.8%', '达标'],
                ['关键服务留证率', '无', '≥95%', '97.2%', '达标'],
                ['告警响应时长', '25 分钟', '≤30 秒', '8 秒', '达标'],
                ['月度对账工时', '2 人 5 天', '≤1 天', '0.6 天', '达标'],
                ['建档覆盖率', '分散', '100%', '100%', '达标']
              ].map(r => `<tr>
                <td class="name">${r[0]}</td><td class="tiny muted">${r[1]}</td><td class="tiny">${r[2]}</td>
                <td class="num b">${r[3]}</td><td>${pill(r[4], 'green')}</td>
              </tr>`).join('')}
            </tbody>
          </table>
        </div>
      </div>

      <div class="stack">
        <div class="card">
          <div class="card-h"><h3>服务商排名</h3><span class="spacer"></span><span class="muted tiny">综合信用分</span></div>
          <div class="card-b">
            <div class="rank">
              ${YL.state.providers.slice().sort((a, b) => b.credit - a.credit).map((p, i) => `
                <div class="r"><span class="no">${i + 1}</span><span class="nm" style="width:96px">${p.name.slice(0, 7)}</span>
                  <span class="track"><i style="width:${p.credit}%"></i></span><span class="vl">${p.credit}</span></div>`).join('')}
            </div>
          </div>
        </div>
        <div class="card">
          <div class="card-h"><h3>响应时长趋势</h3></div>
          <div class="card-b">
            ${bars([32, 26, 21, 18, 14, 11, 8], ['7月', '8月', '9月', '10月', '11月', '12月', '本周'], 6)}
            <div class="notice neutral" style="margin-top:8px">告警响应时长由 25 分钟压缩至 8 秒，主要来自独立告警通道与自动升级链。</div>
          </div>
        </div>
      </div>
    </div>
  `;
}

function openExportReport() {
  modal({
    size: 'sm', title: '导出报表', sub: '导出须业务与数据双重审批，文件带水印与操作留痕',
    body: `
      <div class="dsec">导出内容</div>
      <div class="list-check">
        <div class="r ok"><span>✓</span><span>工单明细（含老人姓名、地址）</span><span class="st">敏感</span></div>
        <div class="r ok"><span>✓</span><span>补贴汇总</span><span class="st">敏感</span></div>
        <div class="r"><span>○</span><span>健康档案字段</span><span class="st">需单独授权</span></div>
      </div>
      <div class="dsec">导出审批</div>
      <div class="grid2">
        ${field('业务审批人', `<select class="input"><option>民政 张莉</option><option>街道 王主任</option></select>`)}
        ${field('数据审批人', `<select class="input"><option>数据组 陈昊</option></select>`)}
      </div>
      ${notice('导出文件自动添加水印（账号 + 时间），异常导出将触发安全告警。', 'warn', '🔒')}`,
    footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
      <button class="btn primary" onclick="closeModal();toast('导出申请已提交双审批')">提交申请</button>`
  });
}

/* ============================================================
   9. 配置中心
   ============================================================ */
function adminConfig() {
  return `
    <div class="page-h">
      <div><h2>配置中心</h2><p>服务项目、补贴规则、评价指标均可配置，不改代码（NFR-08）</p></div>
      <div class="actions">
        <button class="btn" onclick="openRuleHistory()">规则版本历史</button>
        <button class="btn primary" onclick="openItemForm()">新增服务项目</button>
      </div>
    </div>

    <div class="grid-2">
      <div class="card">
        <div class="card-h"><h3>服务项目目录</h3><span class="spacer"></span>${pill('规则版本 R-2026Q4', 'blue')}</div>
        <div class="card-b flush">
          <table class="tbl">
            <thead><tr><th>项目</th><th>类别</th><th class="num">价格</th><th class="num">时长</th><th class="num">补贴比例</th><th class="num">月封顶</th><th class="act">操作</th></tr></thead>
            <tbody>
              ${YL.state.items.map(it => `
                <tr>
                  <td class="name">${it.name}</td>
                  <td class="tiny">${it.cat}</td>
                  <td class="num">${money(it.price)}</td>
                  <td class="num tiny">${it.dur} 分</td>
                  <td class="num">${Math.round(it.subRate * 100)}%</td>
                  <td class="num tiny">${it.cap ? money(it.cap) : '—'}</td>
                  <td class="act"><button onclick="openItemForm('${it.id}')">编辑</button></td>
                </tr>`).join('')}
            </tbody>
          </table>
        </div>
      </div>

      <div class="stack">
        <div class="card">
          <div class="card-h"><h3>补贴规则</h3><span class="spacer"></span><span class="muted tiny">由民政制定</span></div>
          <div class="card-b">
            <div class="list-check">
              <div class="r ok"><span>✓</span><span>高龄津贴 · ≥80 岁 · ¥300/月</span><span class="st">启用</span></div>
              <div class="r ok"><span>✓</span><span>失能护理补贴 · 等级 2/3 · ¥600 / ¥900 月</span><span class="st">启用</span></div>
              <div class="r ok"><span>✓</span><span>政府购买服务 · 低保/特困 · ¥480/月</span><span class="st">启用</span></div>
              <div class="r"><span>○</span><span>共济机制 · 高成本个案由区级统筹</span><span class="st">待评审</span></div>
            </div>
            <div class="row" style="margin-top:14px;gap:8px">
              <button class="btn sm" onclick="openSubsidyRule()">编辑规则</button>
              <button class="btn sm" onclick="openRulePreview()">影响预览</button>
            </div>
            ${notice('补贴规则调整不触发代码变更；历史工单按其发生时的规则版本结算。', 'info', 'ⓘ')}
          </div>
        </div>

        <div class="card">
          <div class="card-h"><h3>评价指标权重</h3></div>
          <div class="card-b">
            <div class="list-check">
              <div class="r ok"><span>40%</span><span>准时率（签到时间 vs 计划时间）</span><span class="st">启用</span></div>
              <div class="r ok"><span>40%</span><span>服务评价（老人 / 家属星级）</span><span class="st">启用</span></div>
              <div class="r ok"><span>20%</span><span>投诉率（成立件数 / 工单数）</span><span class="st">启用</span></div>
            </div>
            ${notice('评价规则须公示并允许申诉，避免监管中立性受质疑（朱浩，2017）。', 'neutral', 'ⓘ')}
          </div>
        </div>
      </div>
    </div>
  `;
}

function openItemForm(id) {
  const it = id ? YL.item(id) : { name: '', cat: '助餐', price: 0, dur: 60, subRate: 0.6, cap: 0 };
  modal({
    size: 'md', title: id ? '编辑服务项目' : '新增服务项目', sub: '配置化：服务项目可叠加、可版本化，无需改代码',
    body: `
      <div class="grid2">
        ${field('项目名称 <span class="req">*</span>', `<input class="input" value="${it.name}">`, '', true)}
        ${field('服务类别', `<select class="input">${['助餐', '助浴', '助洁', '助医', '助行', '助急', '护理', '关怀', '文娱'].map(c => `<option ${it.cat === c ? 'selected' : ''}>${c}</option>`).join('')}</select>`)}
      </div>
      <div style="height:10px"></div>
      <div class="grid3">
        ${field('价格（元）', `<input class="input" value="${it.price}">`, '入库按分存整型', true)}
        ${field('标准时长（分）', `<input class="input" value="${it.dur}">`)}
        ${field('补贴比例（%）', `<input class="input" value="${Math.round(it.subRate * 100)}">`)}
      </div>
      <div style="height:10px"></div>
      <div class="grid2">
        ${field('月封顶（元）', `<input class="input" value="${it.cap || 0}">`, '0 表示不封顶')}
        ${field('适用范围', `<select class="input"><option>全区</option><option>指定街道</option><option>指定补贴类型</option></select>`)}
      </div>
      ${notice('价格变更将生成新规则版本，已在途工单不受影响。', 'info', 'ⓘ')}`,
    footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
      <button class="btn primary" onclick="closeModal();toast('服务项目已保存，规则版本 R-2026Q5')">保存</button>`
  });
}

function openSubsidyRule() {
  modal({
    size: 'md', title: '编辑补贴规则', sub: '规则变更需民政评审，发布后生成新版本号',
    body: `
      <div class="list-check">
        <div class="r ok"><span>等级 2</span><span>失能护理补贴 ¥600/月 · 助浴 80% · 助洁 60%</span><span class="st">启用</span></div>
        <div class="r ok"><span>等级 3</span><span>失能护理补贴 ¥900/月 · 助浴 90% · 护理 90%</span><span class="st">启用</span></div>
      </div>
      <div class="dsec">调整项</div>
      <div class="grid2">
        ${field('等级 2 月额度', `<input class="input" value="600">`)}
        ${field('等级 3 月额度', `<input class="input" value="900">`)}
      </div>
      <div style="height:10px"></div>
      ${field('变更说明', `<textarea class="input" placeholder="如：根据 2027 年民政预算调整…"></textarea>`)}
      ${notice('规则版本化 + 灰度发布：新规则先对 1 个街道生效，观察 2 周后全量。', 'warn', '⚠')}`,
    footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
      <button class="btn" onclick="closeModal();toast('已保存草稿，待评审')">存草稿</button>
      <button class="btn primary" onclick="closeModal();toast('规则已提交民政评审')">提交评审</button>`
  });
}

function openRulePreview() {
  modal({
    size: 'md', title: '规则变更影响预览',
    body: `
      ${notice('模拟计算：如将等级 2 月额度由 ¥600 调整为 ¥700，全区分摊影响如下。', 'info', 'ⓘ')}
      <div class="total-box" style="margin-top:12px">
        <div class="line"><span>受影响老人</span><span>4,120 人</span></div>
        <div class="line"><span>月度补贴增量</span><span>+¥412,000</span></div>
        <div class="line"><span>年度财政增量</span><span>+¥4,944,000</span></div>
        <div class="line big"><span>预算占比</span><span>+6.8%</span></div>
      </div>
      ${notice('规则变更须评估财政承受能力，并保留 2 周缓冲期用于系统与培训同步。', 'warn', '⚠')}`,
    footer: `<button class="btn primary" onclick="closeModal()">关闭</button>`
  });
}

function openRuleHistory() {
  modal({
    size: 'md', title: '规则版本历史', sub: '历史工单按其发生时的规则版本结算',
    body: `<div class="list-check">
      <div class="r ok"><span>R-2026Q4</span><span>2026-10-01 生效 · 助餐价格 16→18 元</span><span class="st">当前</span></div>
      <div class="r"><span>R-2026Q3</span><span>2026-07-01 生效 · 助浴补贴 75%→80%</span><span class="st">历史</span></div>
      <div class="r"><span>R-2026Q2</span><span>2026-04-01 生效 · 初始版本</span><span class="st">历史</span></div>
    </div>
    ${notice('规则版本号写入工单与账单（rule_version），保证「账单可复算」。', 'neutral', '🔒')}`,
    footer: `<button class="btn primary" onclick="closeModal()">关闭</button>`
  });
}

/* ============================================================
   10. 权限与审计
   ============================================================ */
function adminAudit() {
  return `
    <div class="page-h">
      <div><h2>权限与审计</h2><p>功能权限 + 数据权限分离 · 关键操作留痕 ≥3 年（FR-16 / NFR-06）</p></div>
      <div class="actions">
        <button class="btn" onclick="openSecurityZone()">安全域划分</button>
        <button class="btn primary" onclick="openGrantRole()">授权管理</button>
      </div>
    </div>

    <div class="grid-2">
      <div class="card">
        <div class="card-h"><h3>角色—功能权限矩阵</h3><span class="spacer"></span><span class="muted tiny">管 / 编 / 读 / —</span></div>
        <div class="card-b flush" style="overflow-x:auto">
          <table class="tbl fr-tbl">
            <thead><tr><th>角色</th>${PERM_MODULES.map(m => `<th style="text-align:center">${m}</th>`).join('')}</tr></thead>
            <tbody>
              ${Object.entries(PERM_MATRIX).map(([r, arr]) => `
                <tr><td class="name">${r}</td>${arr.map(v => `
                  <td style="text-align:center">${v === '—' ? '<span class="faint">—</span>' : `<span class="pill ${v === '管' ? 'violet' : v === '编' ? 'blue' : 'slate'} plain">${v}</span>`}</td>`).join('')}</tr>`).join('')}
            </tbody>
          </table>
        </div>
      </div>

      <div class="stack">
        <div class="card">
          <div class="card-h"><h3>数据权限（数据范围）</h3></div>
          <div class="card-b">
            <div class="list-check">
              <div class="r ok"><span>—</span><span>网格员：仅所辖社区</span><span class="st">自动过滤</span></div>
              <div class="r ok"><span>—</span><span>调度员：仅所辖街道</span><span class="st">自动过滤</span></div>
              <div class="r ok"><span>—</span><span>评估员：仅本人承接的评估任务</span><span class="st">自动过滤</span></div>
              <div class="r ok"><span>—</span><span>民政监管：全量数据</span><span class="st">脱敏视图</span></div>
              <div class="r no"><span>!</span><span>系统管理员：默认无业务数据读权限</span><span class="st">需临时授权</span></div>
            </div>
            ${notice('「核实」「评估」「拨款」三种职责在数据层面彼此隔离。', 'info', '🔒')}
          </div>
        </div>
        <div class="card">
          <div class="card-h"><h3>审计日志</h3><span class="spacer"></span><button class="link" onclick="openAuditExport()">导出 ›</button></div>
          <div class="card-b flush">
            <table class="tbl">
              <thead><tr><th>时间</th><th>操作人</th><th>操作</th><th>对象</th><th>结果</th></tr></thead>
              <tbody>
                ${YL.state.audit.slice(0, 6).map(a => `<tr>
                  <td class="tiny">${a.time}</td><td class="tiny">${a.user}</td><td class="tiny">${a.action}</td>
                  <td class="tiny muted">${a.target}</td><td>${pill(a.result, a.result === '成功' ? 'green' : 'amber')}</td>
                </tr>`).join('')}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  `;
}

function openGrantRole() {
  modal({
    size: 'md', title: '授权管理', sub: '权限变更由系统管理员发起并经双人复核',
    body: `
      <div class="grid2">
        ${field('操作类型', `<select class="input"><option>授予角色</option><option>调整数据范围</option><option>临时授权</option><option>回收权限</option></select>`)}
        ${field('用户', `<select class="input"><option>周敏（网格员 · 清河街道）</option><option>刘洋（服务商联系人）</option></select>`)}
      </div>
      <div class="dsec">授权内容</div>
      <div class="list-check">
        ${PERM_MODULES.map((m, i) => `<div class="r ${i < 3 ? 'ok' : ''}"><span>${i < 3 ? '✓' : '○'}</span><span>${m}</span><span class="st">${i < 3 ? '编辑' : '—'}</span></div>`).join('')}
      </div>
      <div class="dsec">临时授权（如需）</div>
      <div class="grid2">
        ${field('生效时间', `<input class="input" value="2026-12-14 14:00">`)}
        ${field('失效时间', `<input class="input" value="2026-12-15 18:00">`)}
      </div>
      ${notice('临时授权全程录制会话，到期自动回收；所有变更留存操作日志。', 'warn', '🔒')}`,
    footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
      <button class="btn primary" onclick="closeModal();toast('授权已提交，等待双人复核')">提交</button>`
  });
}

function openSecurityZone() {
  modal({
    size: 'lg', title: '安全域划分与跨域流量管控', sub: '按等保二级要求划分四类安全域（Z1—Z4）',
    body: `
      <div class="grid2b">
        <div class="list-check">
          <div class="r ok"><span>Z1</span><span>终端与接入域<br><span class="tiny faint">小程序、护理员 APP、SOS 终端；禁止直连 Z3</span></span><span class="st">接入层</span></div>
          <div class="r ok"><span>Z2</span><span>业务应用域<br><span class="tiny faint">四业务域服务、工单与计费引擎、告警服务</span></span><span class="st">应用层</span></div>
          <div class="r ok"><span>Z3</span><span>数据存储域<br><span class="tiny faint">MySQL、Redis、ES、对象存储、KMS</span></span><span class="st">存储层</span></div>
          <div class="r ok"><span>Z4</span><span>运维与审计域<br><span class="tiny faint">堡垒机、日志中心、导出审批</span></span><span class="st">管控层</span></div>
        </div>
        <div class="list-check">
          <div class="r ok"><span>Z1→Z2</span><span>允许：令牌校验 + 限流</span><span class="st">强制鉴权</span></div>
          <div class="r ok"><span>Z2→Z3</span><span>允许：最小权限账号 + 密文参数</span><span class="st">加密</span></div>
          <div class="r"><span>Z4→Z1/2/3</span><span>受控：堡垒机会话录制</span><span class="st">双因素</span></div>
          <div class="r no"><span>Z1→Z3</span><span>禁止</span><span class="st">阻断</span></div>
          <div class="r no"><span>Z3→Z1</span><span>禁止（数据存储域不主动外呼）</span><span class="st">阻断</span></div>
        </div>
      </div>
      ${notice('任何跨域流量记录源、目的、操作者、报文摘要与时间戳；敏感操作日志留存 3 年。', 'info', '🔒')}`,
    footer: `<button class="btn primary" onclick="closeModal()">关闭</button>`
  });
}

function openAuditExport() {
  modal({
    size: 'sm', title: '导出审计日志', sub: '审计日志不可修改，导出留痕',
    body: `
      ${field('时间范围', `<select class="input"><option>近 7 天</option><option>近 30 天</option><option>自定义</option></select>`)}
      <div style="height:10px"></div>
      ${field('操作类型', `<select class="input"><option>全部</option><option>登录</option><option>查询</option><option>导出</option><option>修改</option></select>`)}
      ${notice('日志保存 ≥3 年；导出文件带水印与双审批记录。', 'warn', '🔒')}`,
    footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
      <button class="btn primary" onclick="closeModal();toast('审计日志导出申请已提交')">提交</button>`
  });
}
