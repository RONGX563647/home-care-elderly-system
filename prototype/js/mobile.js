/* ============================================================
   移动端：老人端 / 家属端 / 护理员端
   ============================================================ */
const M = {
  role: 'elder',
  page: { elder: 'home', family: 'home', worker: 'tasks' },
  familyElder: '310113000001',
  workerTab: 'todo',
  workerOrder: 'SO20261214000031',
  big: true,
  familyMode: true,
  quota: 500,
  familyAuth: ['代办下单', '代为支付', '查看服务进度', '接收告警通知'],
  unpaidBill: { id: 'BL20261213000019', orderId: 'SO20261213000019', total: 150, subsidy: 135, self: 15, elderId: '310113000003', status: '未付' },
  msgRead: false
};

const TABS = {
  elder: [['home', '首页', '⌂'], ['orders', '工单', '☰'], ['subsidy', '补贴', '￥'], ['me', '我的', '☺']],
  family: [['home', '首页', '⌂'], ['elder', '家人', '♡'], ['msg', '消息', '✉'], ['me', '我的', '☺']],
  worker: [['tasks', '今日任务', '☰'], ['scan', '扫码', '▣'], ['me', '我的', '☺']]
};

/* ---------------- 渲染入口 ---------------- */
function renderMobile() {
  const screen = $('#phoneScreen');
  screen.className = 'screen ' + M.role + (M.big && M.role === 'elder' ? ' big-mode' : '');
  const body = $('#mBody');
  if (M.role === 'elder') body.innerHTML = renderElderPage(M.page.elder);
  else if (M.role === 'family') body.innerHTML = renderFamilyPage(M.page.family);
  else body.innerHTML = renderWorkerPage(M.page.worker);
  renderTabbar();
  renderNotes();
}

function renderTabbar() {
  const tabs = TABS[M.role];
  const cur = M.page[M.role];
  $('#tabbar').innerHTML = tabs.map(([k, label, ic]) => `
    <button class="tab ${cur === k ? 'on' : ''}" onclick="mGo('${k}')">
      <span class="ic">${ic}</span><span>${label}</span>
    </button>`).join('');
}

function mGo(page) {
  if (M.role === 'worker' && page === 'scan') { M.page.worker = 'tasks'; renderMobile(); openScanModal(); return; }
  M.page[M.role] = page;
  $('#mBody').scrollTop = 0;
  renderMobile();
}

function renderNotes() {
  const cfg = {
    elder: {
      l: `<h2>老人端 · 长者模式</h2>
        <p>104pt 主操作按钮、大字号、高对比度。核心路径 ≤3 步，同时保留电话与代办两条兜底路径。</p>
        <div class="feat"><span class="dotmark">1</span><span><b>一键呼叫</b>　30 秒内响应，联动家属、网格员与 120</span></div>
        <div class="feat"><span class="dotmark">2</span><span><b>服务预约</b>　电话 / 小程序 / 一键呼叫三入口，自动校验补贴</span></div>
        <div class="feat"><span class="dotmark">3</span><span><b>过程可见</b>　签到、照片、评价与工单绑定</span></div>
        <div class="feat"><span class="dotmark">4</span><span><b>补贴透明</b>　余额、比例、封顶线实时可查</span></div>`,
      r: `<h2>FR-05 / FR-11 / NFR-04</h2>
        <p>适老化与紧急呼叫是本系统的强约束而非可选项。点击 SOS 可体验「倒计时—上报—联动—处置」全过程。</p>
        ${notice('提示：点击「常用服务」中的任一项，可走完预约、资格校验、取单码的完整链路。', 'info')}`
    },
    family: {
      l: `<h2>家属端 · 代办与知情</h2>
        <p>家属不是备用联系人，而是需求满足方式的构成要素。经授权后可为老人代办下单、代付账单，并限定月度额度。</p>
        <div class="feat"><span class="dotmark">1</span><span><b>长者模式</b>　一次性授权，含额度上限与可撤销</span></div>
        <div class="feat"><span class="dotmark">2</span><span><b>到场证明</b>　推送「人到了没有、服务做没做」</span></div>
        <div class="feat"><span class="dotmark">3</span><span><b>知情查询</b>　工单进度、评估记录、补贴到账</span></div>`,
      r: `<h2>FR-02 / FR-05 / FR-15</h2>
        <p>家属端是独立客户端，授权内容包括代办下单、消费额度上限与紧急联系人设置。</p>
        ${notice('点击右上角「切换」可切换照护对象；关闭长者模式后再尝试代下单，会出现授权拦截。', 'warn', '⚠')}`
    },
    worker: {
      l: `<h2>护理员端 · 过程留痕</h2>
        <p>护理员只使用「接单—扫码签到—服务—签退」一条路径，管理复杂度不下压到一线。</p>
        <div class="feat"><span class="dotmark">1</span><span><b>扫码签到</b>　扫码 + 定位双校验，偏差超阈值转异常签到</span></div>
        <div class="feat"><span class="dotmark">2</span><span><b>服务留痕</b>　照片仅绑定工单，访问范围受控</span></div>
        <div class="feat"><span class="dotmark">3</span><span><b>操作 ≤3 步</b>　拒单/催单/报备均有兜底</span></div>`,
      r: `<h2>FR-07 / NFR-06</h2>
        <p>「留痕」对护理员不是负担而是保护：纠纷中缺乏凭证的往往是护理员一方。</p>
        ${notice('点击「开始服务」可体验扫码定位校验；点击「模拟定位漂移」可触发异常签到说明流程。', 'info')}`
    }
  }[M.role];
  $('#noteLeft').innerHTML = cfg.l;
  $('#noteRight').innerHTML = cfg.r;
}

/* ============================================================
   老人端
   ============================================================ */
function renderElderPage(page) {
  if (page === 'orders') return elderOrdersPage();
  if (page === 'subsidy') return elderSubsidyPage();
  if (page === 'me') return elderMePage();
  return elderHomePage();
}

function elderHomePage() {
  const e = YL.elder('310113000001');
  const cur = YL.order('SO20261214000028');
  const it = YL.item(cur.itemId);
  const services = [
    ['助餐', 'IT-001', '餐', '18元起'], ['助浴', 'IT-002', '浴', '120元'], ['助洁', 'IT-003', '洁', '60元'],
    ['助医', 'IT-004', '医', '90元'], ['助行', 'IT-005', '行', '50元'], ['助急', 'IT-006', '急', '免费']
  ];
  return `
    <div class="el-head">
      <div>
        <div class="el-hi">早上好，${e.name}</div>
        <div class="el-sub">${YL.dateCN().replace(/^\d+\s*年\s*/, '')} · 晴 8℃ · 本周有 2 次上门服务</div>
      </div>
      <button class="el-msg" onclick="elderMessages()">消息 ${M.msgRead ? '' : '<span class="dot"></span>'}</button>
    </div>

    <div class="sos-card">
      <button class="sos" onclick="elderSOS()">
        <b>SOS</b><small>一键呼叫</small>
      </button>
      <div class="sos-tip">一键呼叫 · 紧急求助<br>平均 30 秒内响应 · 已授权 3 位紧急联系人</div>
    </div>

    <div class="sec-h"><h3>常用服务</h3><a onclick="elderMoreServices()">更多服务 ›</a></div>
    <div class="svc-grid">
      ${services.map(([n, id, ic, p]) => `
        <button class="svc" onclick="elderBook('${id}')">
          <span class="ic">${ic}</span><span>${n}</span><span class="p">${p}</span>
        </button>`).join('')}
    </div>

    <div class="sec-h"><h3>我的工单</h3><a onclick="mGo('orders')">查看全部 ›</a></div>
    <div class="now-card">
      <div class="top">
        <span class="ttl">${it.name}</span>
        ${statusPill(cur.status, true)}
      </div>
      <div class="mini-lines">
        护理员 ${cur.caregiver} · ${cur.plan} · ${cur.addr}<br>
        康乐家政 · 已超时 ${cur.late} 分钟，已自动催单
      </div>
      <div class="progress"><i style="width:46%"></i></div>
      <div class="row between">
        <span class="tiny faint">服务进度 46%</span>
        <button class="btn sm soft" onclick="elderOrderDetail('${cur.id}')">查看详情</button>
      </div>
    </div>

    <div class="quick-duo">
      <button class="q" onclick="elderSubsidyPageGo()">补贴查询<small>余额 ¥180 · 12月</small></button>
      <button class="q" onclick="elderCareVisit()">关怀探访<small>本周三 14:00</small></button>
    </div>
  `;
}

function elderSubsidyPageGo() { M.page.elder = 'subsidy'; renderMobile(); }

/* ---------- 工单列表 ---------- */
function elderOrdersPage() {
  const mine = YL.state.orders.filter(o => o.elderId === '310113000001');
  return `
    <div class="el-head" style="padding-bottom:10px">
      <div><div class="el-hi" style="font-size:20px">我的工单</div>
      <div class="el-sub">共 ${mine.length} 单 · 2 单进行中</div></div>
    </div>
    <div class="chips" style="margin-bottom:12px">
      <span class="chip on">全部</span><span class="chip">进行中</span><span class="chip">已完成</span>
    </div>
    <div class="m-list el-list">
      ${mine.map(o => {
        const it = YL.item(o.itemId);
        return `<div class="m-item">
          <div class="t"><span>${it.name}</span>${statusPill(o.status, o.status === '已超时')}</div>
          <div class="s">${o.plan} · ${o.caregiver || '待分配护理员'}<br>${o.provider ? YL.provider(o.provider).name : '待派单'} · 编号 ${o.id.slice(-8)}</div>
          <div class="foot">
            <span class="tiny faint">${o.pay === '已付' ? '已支付 ¥' + o.self : '待支付 ¥' + o.self}</span>
            <div class="row" style="gap:6px">
              ${o.status === '已完成' ? `<button class="btn sm" onclick="elderRate('${o.id}')">评价</button>` : ''}
              <button class="btn sm soft" onclick="elderOrderDetail('${o.id}')">详情</button>
            </div>
          </div>
        </div>`;
      }).join('')}
    </div>
  `;
}

/* ---------- 工单详情 ---------- */
function elderOrderDetail(id) {
  const o = YL.order(id), it = YL.item(o.itemId), e = YL.elder(o.elderId);
  const trace = o.trace || [];
  modal({
    scope: 'phone', size: 'md', title: '工单详情', sub: `工单号 ${o.id}`,
    body: `
      <div class="profile">
        <span class="av">${e.name.slice(0, 1)}</span>
        <div class="c"><b>${e.name} · ${e.age}岁 · ${e.living}</b>
        <span>${e.addr}</span></div>
        ${statusPill(o.status, o.status === '已超时')}
      </div>
      <div class="kv"><span class="k">服务项目</span><span class="v">${it.name}（${it.dur} 分钟）</span></div>
      <div class="kv"><span class="k">计划时间</span><span class="v">${o.plan}</span></div>
      <div class="kv"><span class="k">服务商</span><span class="v">${o.provider ? YL.provider(o.provider).name : '—'}</span></div>
      <div class="kv"><span class="k">护理员</span><span class="v">${o.caregiver || '待分配'}</span></div>
      <div class="kv"><span class="k">预约来源</span><span class="v">${o.source}</span></div>

      <div class="dsec">服务进度</div>
      <div class="timeline">
        ${trace.map((t, i) => `
          <div class="tl ${i < trace.length - 1 ? 'done' : 'now'}">
            <span class="nd"></span>
            <div class="c"><b>${t[0]}</b><span>${t[2] || ''}</span></div>
            <span class="tm">${t[1]}</span>
          </div>`).join('')}
      </div>

      <div class="dsec">费用明细</div>
      <div class="total-box">
        <div class="line"><span>项目价格</span><span>${money(o.amount)}</span></div>
        <div class="line"><span>补贴抵扣</span><span style="color:var(--green)">-${money(o.subsidy)}</span></div>
        <div class="line big"><span>自费应付</span><span>${money(o.self)}</span></div>
      </div>
      ${o.status === '已超时' ? notice('工单已超时，系统已自动催单并升级至调度员。您可继续等待或致电服务站 021-6xxx 8800。', 'warn', '⚠') : ''}
    `,
    footer: `
      ${o.status === '已完成' ? `<button class="btn" onclick="closeModal();elderRate('${o.id}')">评价服务</button>` : ''}
      ${o.status === '已超时' || o.status === '已派单' ? `<button class="btn danger" onclick="elderCancelOrder('${o.id}')">取消预约</button>` : ''}
      ${o.status === '已超时' ? `<button class="btn primary" onclick="elderUrge('${o.id}')">催单</button>` : ''}
      ${o.status === '已结算' || o.status === '已完成' ? `<button class="btn" onclick="elderBill('${o.id}')">查看账单</button>` : ''}
      <button class="btn ghost" onclick="closeModal()">关闭</button>`
  });
}

function elderUrge(id) {
  const o = YL.order(id);
  o.trace.push(['已催单', YL.state.now, '老人点击催单，已推送调度员与护理员']);
  YL.addTrace(o, '已催单', '催单已送达，调度员电话回访中');
  YL.save();
  closeModal();
  toast('催单已送达调度员与护理员');
  renderMobile();
}

function elderCancelOrder(id) {
  modal({
    scope: 'phone', size: 'sm', title: '确认取消预约？', sub: '取消原因将计入服务商考核，频繁取消会影响信用。',
    body: `
      <label class="field"><span>取消原因 <span class="req">*</span></span>
        <select class="input" id="cancelReason">
          <option>时间安排有变</option><option>已由他人代为服务</option>
          <option>护理员迟到太久</option><option>身体不适暂不需要</option><option>其他</option>
        </select>
      </label>
      ${notice('距离服务开始不足 2 小时取消，服务商可发起「空跑补偿」申诉。', 'warn', '⚠')}`,
    footer: `<button class="btn ghost" onclick="closeModal()">再想想</button>
      <button class="btn danger" onclick="doCancelOrder('${id}')">确认取消</button>`
  });
}

function doCancelOrder(id) {
  const o = YL.order(id);
  const reason = $('#cancelReason').value;
  o.status = '已取消';
  o.trace.push(['已取消', YL.state.now, '取消原因：' + reason]);
  YL.save();
  closeModal();
  toast('预约已取消，退款将原路返回');
  renderMobile();
}

function elderBill(orderId) {
  const o = YL.order(orderId);
  modal({
    scope: 'phone', size: 'sm', title: '服务账单', sub: `账单号 BL${o.id.slice(2)}`,
    body: `
      <div class="kv"><span class="k">工单号</span><span class="v">${o.id}</span></div>
      <div class="kv"><span class="k">服务项目</span><span class="v">${YL.item(o.itemId).name}</span></div>
      <div class="kv"><span class="k">服务时间</span><span class="v">${o.plan}</span></div>
      <div class="kv"><span class="k">计费规则版本</span><span class="v">R-2026Q4</span></div>
      <div class="total-box">
        <div class="line"><span>项目合计</span><span>${money(o.amount)}</span></div>
        <div class="line"><span>补贴抵扣</span><span style="color:var(--green)">-${money(o.subsidy)}</span></div>
        <div class="line big"><span>自费应付</span><span>${money(o.self)}</span></div>
      </div>
      ${o.pay === '已付' ? notice('该账单已支付，可下载电子凭证。', 'ok', '✓') : ''}
    `,
    footer: `${o.pay !== '已付' ? `<button class="btn primary" onclick="closeModal();elderPay('${o.id}')">去支付 ${money(o.self)}</button>` : `<button class="btn" onclick="toast('电子凭证已发送至微信')">下载凭证</button>`}
      <button class="btn ghost" onclick="closeModal()">关闭</button>`
  });
}

/* ---------- 评价 ---------- */
function elderRate(orderId) {
  modal({
    scope: 'phone', size: 'md', title: '评价本次服务', sub: '低分工单将自动触发监管员回访',
    body: `
      <div class="profile" style="margin-bottom:10px">
        <span class="av green">${YL.item(YL.order(orderId).itemId).name.slice(0, 1)}</span>
        <div class="c"><b>${YL.item(YL.order(orderId).itemId).name}</b>
        <span>护理员 ${YL.order(orderId).caregiver || '—'} · ${YL.order(orderId).plan}</span></div>
      </div>
      <div class="field" style="margin-bottom:14px"><span>整体满意度</span>
        <div style="display:flex;align-items:center;gap:12px">${starsHTML(5)}<span class="tiny muted">非常满意</span></div>
      </div>
      <div class="chips" style="margin-bottom:14px">
        ${['准时到达', '服务专业', '态度亲切', '沟通顺畅', '有陪伴感'].map((t, i) => `<span class="chip ${i < 3 ? 'on' : ''}" onclick="this.classList.toggle('on')">${t}</span>`).join('')}
      </div>
      <label class="field"><span>服务评价（选填）</span>
        <textarea class="input" id="rateText" placeholder="说说这次服务的感受，帮助我们把服务做得更好…"></textarea></label>
      ${notice('评价将计入服务商季度信用评分，评价规则已在社区公示。', 'neutral', 'ⓘ')}`,
    footer: `<button class="btn ghost" onclick="closeModal()">稍后</button>
      <button class="btn primary" onclick="submitRate('${orderId}')">提交评价</button>`
  });
}

function submitRate(orderId) {
  const box = $('.stars');
  const n = Number(box ? box.dataset.stars : 5);
  closeModal();
  toast(n <= 3 ? '评价已提交，监管员将在 24 小时内回访' : '感谢您的评价！');
}

/* ---------- 预约 ---------- */
function elderBook(itemId) {
  const e = YL.elder('310113000001');
  const it = YL.item(itemId);
  const hasUnpaid = M.unpaidBill && M.unpaidBill.elderId === e.id && M.unpaidBill.status === '未付';
  modal({
    scope: 'phone', size: 'md', title: `预约${it.name}`, sub: '电话、小程序、一键呼叫三个入口进入同一工单池',
    body: `
      ${hasUnpaid ? notice(`您名下有 1 张未支付账单（${money(M.unpaidBill.self)}），需结清后方可生成新工单。`, 'danger', '!') : ''}
      <div class="profile" style="margin-top:${hasUnpaid ? '10px' : '0'}">
        <span class="av">${e.name.slice(0, 1)}</span>
        <div class="c"><b>${e.name} · ${ABILITY[e.ability]}</b><span>${e.addr}</span></div>
        ${pill(e.subsidy, 'blue')}
      </div>
      <div class="grid2">
        ${field('期望日期', `<select class="input" id="bkDate"><option>今天 ${YL.md()}</option><option>明天 ${YL.mdPlus(1)}</option><option>后天 ${YL.mdPlus(2)}</option></select>`, '', true)}
        ${field('期望时段', `<select class="input" id="bkTime"><option>14:00—15:00</option><option>15:00—16:00</option><option>16:00—17:00</option><option>18:00—19:00</option></select>`, '', true)}
      </div>
      <div style="height:10px"></div>
      ${field('服务地址', `<input class="input" value="${e.addr}" readonly>`, '来自老人主档，变更需网格员核实')}
      <div style="height:10px"></div>
      ${field('备注（选填）', `<textarea class="input" placeholder="如：行动不便，请协助开门；对海鲜过敏…"></textarea>`)}
      <div class="dsec">资格与费用校验</div>
      <div class="list-check" id="qualBox">
        <div class="r ok"><span>✓</span><span>服务资格：${e.subsidy}（有效期至 2027-06-30）</span><span class="st">通过</span></div>
        <div class="r ok"><span>✓</span><span>补贴余额：¥180.00 / 月封顶 ¥${e.subsidyAmt}</span><span class="st">通过</span></div>
        <div class="r ok"><span>✓</span><span>服务范围：${e.community}在 3 公里服务圈内</span><span class="st">通过</span></div>
        <div class="r ${hasUnpaid ? 'no' : 'ok'}"><span>${hasUnpaid ? '✕' : '✓'}</span><span>历史账单：${hasUnpaid ? '存在未支付账单' : '无未支付账单'}</span><span class="st">${hasUnpaid ? '不通过' : '通过'}</span></div>
      </div>
      <div class="total-box">
        <div class="line"><span>项目价格</span><span>${money(it.price)}</span></div>
        <div class="line"><span>补贴比例</span><span>${Math.round(it.subRate * 100)}%</span></div>
        <div class="line"><span>预计补贴</span><span style="color:var(--green)">-${money(it.price * it.subRate)}</span></div>
        <div class="line big"><span>预计自费</span><span>${money(it.price * (1 - it.subRate))}</span></div>
      </div>
      ${notice('最终金额以服务完成后的账单为准，补贴受月度封顶线约束。', 'neutral', 'ⓘ')}`,
    footer: `
      <button class="btn ghost" onclick="closeModal()">取消</button>
      ${hasUnpaid
        ? `<button class="btn primary" onclick="closeModal();elderPayBillModal()">去支付账单</button>`
        : `<button class="btn primary" onclick="submitBooking('${itemId}','${e.id}')">提交预约</button>`}`
  });
}

function submitBooking(itemId, elderId, byFamily, payNow) {
  const it = YL.item(itemId), e = YL.elder(elderId);
  const o = {
    id: YL.makeOrderId(), elderId, itemId, provider: '', caregiver: '',
    plan: '15:00—16:00', status: '待派单', pay: payNow ? '已付' : '未付',
    amount: it.price, subsidy: Math.round(it.price * it.subRate * 100) / 100,
    self: Math.round(it.price * (1 - it.subRate) * 100) / 100,
    created: YL.state.now, source: byFamily ? '家属代办' : '小程序', addr: e.addr,
    trace: [['已下单', YL.state.now, (byFamily ? '家属代为' : '老人通过小程序') + '预约，系统完成资格校验']]
  };
  YL.state.orders.unshift(o);
  YL.save();
  closeModal();
  // 预约成功弹窗（取单码）
  modal({
    scope: 'phone', size: 'sm', title: '预约成功', sub: '调度员将在 30 分钟内确认服务商与时间',
    body: `
      <div style="text-align:center;padding:6px 0 4px">
        <div class="qr" style="margin-bottom:12px"></div>
        <div class="b" style="font-size:15px">取单码 ${String(o.id).slice(-4)}</div>
        <div class="tiny muted" style="margin-top:6px">工单号 ${o.id}</div>
      </div>
      <div class="total-box" style="margin-top:14px">
        <div class="line"><span>服务项目</span><span>${it.name}</span></div>
        <div class="line"><span>计划时间</span><span>今天 ${o.plan}</span></div>
        <div class="line big"><span>预计自费</span><span>${money(o.self)}</span></div>
      </div>
      ${notice('服务开始前会收到提醒；护理员到场后需扫码签到，您可在工单中查看实时进度。', 'info', 'ⓘ')}`,
    footer: `<button class="btn" onclick="closeModal();elderOrderDetail('${o.id}')">查看工单</button>
      <button class="btn primary" onclick="closeModal();mGo('home')">返回首页</button>`
  });
  renderMobile();
}

/* ---------- 更多服务 ---------- */
function elderMoreServices() {
  const cats = [['助餐', '助浴', '助洁', '助医', '助行', '助急'], ['护理', '关怀', '文娱']];
  modal({
    scope: 'phone', size: 'md', title: '全部服务项目', sub: '价格与补贴比例已在社区公示，可配置可叠加',
    body: cats.map(c => `<div class="dsec">${c[0] === '助餐' ? '六助基础服务' : '发展型服务'}</div>
      <div class="m-list el-list">
        ${YL.state.items.filter(i => c[1] === undefined ? c.includes(i.cat) : c.includes(i.cat)).map(i => `
          <div class="m-item" onclick="closeModal();elderBook('${i.id}')" style="cursor:pointer">
            <div class="t"><span>${i.name}</span><span class="b" style="color:#c2410c">${i.price ? '¥' + i.price : '免费'}</span></div>
            <div class="s">时长约 ${i.dur} 分钟 · 补贴比例 ${Math.round(i.subRate * 100)}%</div>
          </div>`).join('')}
      </div>`).join(''),
    footer: `<button class="btn ghost" onclick="closeModal()">关闭</button>`
  });
}

function elderCareVisit() {
  modal({
    scope: 'phone', size: 'sm', title: '关怀探访', sub: '低成本、高频次的社会连接服务',
    body: `
      ${notice('闫志民等（2014）指出 1995—2011 年老年人孤独感上升近一个标准差；探访与陪伴是照料性服务无法替代的。', 'info', 'ⓘ')}
      <div class="dsec">本周安排</div>
      <div class="list-check">
        <div class="r ok"><span>周三</span><span>14:00—15:00　志愿者 李阿姨　陪伴聊天</span><span class="st">已确认</span></div>
        <div class="r"><span>周五</span><span>10:00—11:00　社区驿站　书法小组</span><span class="st">待确认</span></div>
      </div>`,
    footer: `<button class="btn primary" onclick="closeModal();elderBook('IT-007')">预约一次探访</button>
      <button class="btn ghost" onclick="closeModal()">关闭</button>`
  });
}

/* ---------- SOS ---------- */
function elderSOS() {
  let sec = 3;
  const id = modal({
    scope: 'phone', size: 'sm', title: '正在呼叫紧急救援', sub: '松开手指不会取消，请点击下方按钮',
    body: `
      <div class="alert-hero">
        <div class="l1"><span class="live"></span>紧急呼叫已发起</div>
        <h3>正在接通调度中心</h3>
        <p>已同步您的位置与健康档案，调度员将在 30 秒内响应。</p>
        <div class="timer"><span class="num" id="sosSec">3</span><div class="tk"><i id="sosBar" style="width:100%"></i></div></div>
      </div>
      ${notice('同时通知：家属 王小军 · 网格员 周敏 · 社区值班 021-6xxx 8800', 'warn', '⚠')}
      <div class="list-check" style="margin-top:12px">
        <div class="r ok"><span>✓</span><span>终端上报 SOS（SOS 按钮 DEV-0031）</span><span class="st">13:58:02</span></div>
        <div class="r ok"><span>✓</span><span>告警落库并推送调度端独立通道</span><span class="st">13:58:03</span></div>
        <div class="r"><span>…</span><span>等待调度员确认</span><span class="st" style="color:var(--amber)">进行中</span></div>
      </div>`,
    footer: `<button class="btn ghost" onclick="closeModal()">取消呼叫</button>
      <button class="btn danger" onclick="sosHandled()">我已安全，结束呼叫</button>`,
    onOpen: () => {
      const t = setInterval(() => {
        sec--;
        const s = $('#sosSec'), b = $('#sosBar');
        if (!s || !document.getElementById(id)) { clearInterval(t); return; }
        s.textContent = Math.max(sec, 0);
        b.style.width = Math.max(0, sec / 3 * 100) + '%';
        if (sec <= 0) {
          clearInterval(t);
          YL.state.alerts.unshift({
            id: 'AL' + Date.now(), elderId: '310113000001', device: 'SOS 按钮', type: 'SOS 紧急呼叫',
            level: 1, time: YL.state.now, elapsed: 0, status: '待响应', resp: '', result: '',
            addr: '幸福里 3 号楼 502', trace: [['13:58:02', '终端上报 SOS（老人端）」'], ['13:58:04', '调度端接收并弹窗']]
          });
          YL.save();
          toast('紧急呼叫已接入调度中心');
          closeModal();
          modal({
            scope: 'phone', size: 'sm', title: '调度员已接听', sub: '编号 AL20261214001 · 通话已录音留痕',
            body: `
              ${notice('调度员张敏：王奶奶您好，请问您哪里不舒服？我们已通知您家属和网格员。', 'ok', '✓')}
              <div class="list-check">
                <div class="r ok"><span>✓</span><span>通知家属 王小军</span><span class="st">已送达</span></div>
                <div class="r ok"><span>✓</span><span>通知网格员 周敏上门</span><span class="st">已接单</span></div>
                <div class="r ok"><span>✓</span><span>不需要急救车</span><span class="st">已确认</span></div>
              </div>
              ${notice('网格员预计 8 分钟内到达。告警在 24 小时回访后才可闭环。', 'neutral', 'ⓘ')}`,
            footer: `<button class="btn primary" onclick="closeModal()">好的</button>`
          });
        }
      }, 1000);
    }
  });
}

function sosHandled() {
  closeModal();
  toast('已记录：老人确认安全，24 小时内回访');
}

function elderMessages() {
  M.msgRead = true;
  modal({
    scope: 'phone', size: 'md', title: '消息',
    body: `
      ${[
        ['到达提醒', '王阿姨已出发，预计 14:05 到达您家', '13:40', 'blue'],
        ['工单动态', '您的助洁工单已超时，系统已自动催单', '14:02', 'amber'],
        ['补贴到账', '12 月失能护理补贴 ¥600 已到账', '12-10', 'green'],
        ['社区活动', '周六上午社区驿站举办中医义诊，欢迎参加', '12-09', 'violet']
      ].map(([t, s, tm, c]) => `
        <div class="m-item">
          <div class="t"><span>${t}</span><span class="tiny faint">${tm}</span></div>
          <div class="s">${s}</div>
        </div>`).join('')}`,
    footer: `<button class="btn primary block" onclick="closeModal();mGo('home')">知道了</button>`
  });
  renderMobile();
}

/* ---------- 补贴 ---------- */
function elderSubsidyPage() {
  const e = YL.elder('310113000001');
  const recs = YL.state.subsidies.filter(s => s.elderId === e.id);
  return `
    <div class="el-head" style="padding-bottom:8px">
      <div><div class="el-hi" style="font-size:20px">补贴查询</div>
      <div class="el-sub">${e.subsidy} · 有效期至 2027-06-30</div></div>
    </div>
    <div class="now-card" style="background:linear-gradient(150deg,#eaf7f0,#f5fbf8);border-color:#d5efe3">
      <div class="top"><span class="tiny b" style="color:#0f766e">本月补贴余额</span>${pill('2026 年 12 月', 'green')}</div>
      <div style="font-size:34px;font-weight:850;letter-spacing:-1px;color:#0b7f5f">¥180.00</div>
      <div class="mini-lines">已使用 ¥420.00 · 月度封顶 ¥600.00</div>
      <div class="progress" style="background:#d9efe5"><i style="width:70%;background:linear-gradient(90deg,#34d399,#0f9d76)"></i></div>
      <div class="row between"><span class="tiny faint">封顶线规则：累计达上限后转自费</span><span class="tiny b" style="color:#0b7f5f">70%</span></div>
    </div>

    <div class="quick-duo" style="margin-bottom:14px">
      <button class="q" onclick="elderApplySubsidy()">补贴资格申请<small>自动匹配可享类型</small></button>
      <button class="q" onclick="elderPayBillModal()">账单支付<small>1 张待支付</small></button>
    </div>

    <div class="sec-h"><h3>补贴台账</h3><a onclick="toast('记录已按人、月、类型归档')">说明</a></div>
    <div class="m-list el-list">
      ${recs.length ? recs.map(s => `
        <div class="m-item">
          <div class="t"><span>${s.type}</span><span class="b" style="color:#0b7f5f">+${money(s.amount)}</span></div>
          <div class="s">${s.month} · 已核销 ${money(s.used)} · ${s.status}</div>
        </div>`).join('') : `<div class="m-item"><div class="s">本月暂无补贴记录</div></div>`}
    </div>
    ${notice('补贴由民政按月拨付，账单与拨付单逐笔勾稽；如对金额有疑问，可一键发起申诉。', 'neutral', 'ⓘ')}
    <button class="btn block" style="margin-top:10px" onclick="elderAppeal()">对补贴金额有疑问？发起申诉</button>
  `;
}

function elderApplySubsidy() {
  modal({
    scope: 'phone', size: 'md', title: '补贴资格申请', sub: '系统自动匹配高龄、失能、政府购买三类补贴',
    body: `
      <div class="profile">
        <span class="av">王</span><div class="c"><b>王秀英 · 82 岁</b><span>清河街道 幸福里社区</span></div>
      </div>
      <div class="dsec">自动匹配结果</div>
      <div class="list-check">
        <div class="r ok"><span>✓</span><span>高龄津贴（≥80 岁）　¥300/月</span><span class="st">已享受</span></div>
        <div class="r ok"><span>✓</span><span>失能护理补贴（能力等级 2）　¥600/月</span><span class="st">已享受</span></div>
        <div class="r no"><span>✕</span><span>政府购买服务（低保 / 特困）</span><span class="st">不符合</span></div>
      </div>
      ${notice('与民政补贴库比对通过，未发现重复享受。', 'ok', '✓')}
      <div class="dsec">申请材料</div>
      <div class="photo-grid">
        <div class="photo filled"><span class="ic">🪪</span>身份证正面</div>
        <div class="photo filled"><span class="ic">📄</span>能力评估报告</div>
        <div class="photo"><span class="ic">＋</span>补充材料</div>
      </div>`,
    footer: `<button class="btn ghost" onclick="closeModal()">关闭</button>
      <button class="btn primary" onclick="closeModal();toast('申请已提交，民政将在 5 个工作日内审核')">提交申请</button>`
  });
}

function elderAppeal() {
  modal({
    scope: 'phone', size: 'sm', title: '补贴申诉', sub: '申诉将转由民政监管员处理，24 小时内回访',
    body: `
      ${field('申诉类型', `<select class="input"><option>补贴金额不符</option><option>补贴未到账</option><option>资格被错误取消</option></select>`, '', true)}
      <div style="height:10px"></div>
      ${field('申诉说明', `<textarea class="input" placeholder="请描述具体情况，便于核查…"></textarea>`, '', true)}
      ${notice('申诉编号将短信发送至您预留的手机号，可在「我的-消息」中查看进度。', 'neutral', 'ⓘ')}`,
    footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
      <button class="btn primary" onclick="closeModal();toast('申诉已受理，编号 AP-2026-0126')">提交申诉</button>`
  });
}

function elderPayBillModal() {
  const b = M.unpaidBill;
  modal({
    scope: 'phone', size: 'md', title: '账单支付', sub: '账单生成后不可修改，差异通过冲正单处理',
    body: `
      <div class="m-item" style="border-color:#fecdd3;background:#fffafb">
        <div class="t"><span>${YL.item(YL.order(b.orderId).itemId).name}</span>${pill('未支付', 'amber')}</div>
        <div class="s">工单 ${b.orderId}<br>服务时间 12-13 14:00—15:00</div>
        <div class="total-box" style="margin-top:10px">
          <div class="line"><span>项目合计</span><span>${money(b.total)}</span></div>
          <div class="line"><span>补贴抵扣</span><span style="color:var(--green)">-${money(b.subsidy)}</span></div>
          <div class="line big"><span>应支付</span><span>${money(b.self)}</span></div>
        </div>
      </div>
      <div class="dsec">支付方式</div>
      <div style="display:flex;flex-direction:column;gap:8px">
        <div class="pick on"><span class="radio"></span><div class="c"><b>微信支付</b><span>推荐，实时到账</span></div><div class="rt">微信</div></div>
        <div class="pick"><span class="radio"></span><div class="c"><b>子女代付</b><span>推送账单至家属端，由家属完成支付</span></div></div>
        <div class="pick"><span class="radio"></span><div class="c"><b>现金代收</b><span>由护理员上门代收并电子签收</span></div></div>
      </div>
      ${notice('金额以分为单位整数运算，账单与支付流水日终对账。', 'neutral', 'ⓘ')}`,
    footer: `<button class="btn ghost" onclick="closeModal()">稍后支付</button>
      <button class="btn primary" onclick="payBillConfirm()">确认支付 ${money(b.self)}</button>`
  });
}

/* 工单详情里的「去支付」：按该工单金额直接进入支付流程 */
function elderPay(orderId) {
  const o = YL.order(orderId);
  if (!o.id) return toast('工单不存在', 'warn');
  modal({
    scope: 'phone', size: 'sm', title: '支付工单费用', sub: `工单 ${o.id} · 账单生成后不可修改`,
    body: `
      <div class="kv"><span class="k">服务项目</span><span class="v">${YL.item(o.itemId).name}</span></div>
      <div class="kv"><span class="k">服务时间</span><span class="v">${o.plan}</span></div>
      <div class="total-box" style="margin-top:10px">
        <div class="line"><span>项目合计</span><span>${money(o.amount)}</span></div>
        <div class="line"><span>补贴抵扣</span><span style="color:var(--green)">-${money(o.subsidy)}</span></div>
        <div class="line big"><span>应支付</span><span>${money(o.self)}</span></div>
      </div>
      ${notice('补贴部分由民政按月结算，无需您支付；支付流水可在「补贴」页查询。', 'info', 'ⓘ')}`,
    footer: `<button class="btn ghost" onclick="closeModal()">稍后支付</button>
      <button class="btn primary" onclick="elderPayConfirm('${o.id}')">确认支付 ${money(o.self)}</button>`
  });
}

function elderPayConfirm(orderId) {
  const o = YL.order(orderId);
  o.pay = '已付';
  o.trace.push(['已支付', YL.state.now, `老人端在线支付 ¥${o.self.toFixed(2)}`]);
  YL.save();
  closeModal();
  modal({
    scope: 'phone', size: 'sm', title: '支付成功', sub: '微信支付 · 已开具电子凭证',
    body: `<div style="text-align:center;padding:14px 0 6px">
        <div style="width:58px;height:58px;border-radius:50%;background:var(--green-l);color:var(--green);display:grid;place-items:center;font-size:26px;margin:0 auto 12px">✓</div>
        <div style="font-size:26px;font-weight:850;letter-spacing:-.5px">${money(o.self)}</div>
        <div class="tiny muted" style="margin-top:6px">支付成功 · 补贴 ${money(o.subsidy)} 已由民政承担</div>
      </div>
      <div class="kv"><span class="k">工单号</span><span class="v">${o.id}</span></div>
      <div class="kv"><span class="k">支付时间</span><span class="v">${YL.state.today} ${YL.state.now}</span></div>
      <div class="kv"><span class="k">计费规则版本</span><span class="v">R-2026Q4</span></div>`,
    footer: `<button class="btn primary block" onclick="closeModal();renderMobile()">完成</button>`
  });
  toast('支付成功');
}

function payBillConfirm() {
  const b = M.unpaidBill;
  b.status = '已付';
  const o = YL.order(b.orderId);
  if (o.id) { o.pay = '已付'; YL.save(); }
  closeModal();
  modal({
    scope: 'phone', size: 'sm', title: '支付成功', sub: '微信支付 · 已开具电子凭证',
    body: `
      <div style="text-align:center;padding:14px 0 6px">
        <div style="width:58px;height:58px;border-radius:50%;background:var(--green-l);color:var(--green);display:grid;place-items:center;font-size:26px;margin:0 auto 12px">✓</div>
        <div style="font-size:26px;font-weight:850;letter-spacing:-.5px">${money(b.self)}</div>
        <div class="tiny muted" style="margin-top:6px">支付成功 · 补贴 ${money(b.subsidy)} 已由民政承担</div>
      </div>
      <div class="kv"><span class="k">支付单号</span><span class="v">PAY20261214130107</span></div>
      <div class="kv"><span class="k">支付时间</span><span class="v">${YL.state.today} ${YL.state.now}</span></div>
      <div class="kv"><span class="k">计费规则版本</span><span class="v">R-2026Q4</span></div>`,
    footer: `<button class="btn primary block" onclick="closeModal();renderMobile()">完成</button>`
  });
  toast('支付成功');
}

/* ---------- 我的 ---------- */
function elderMePage() {
  const e = YL.elder('310113000001');
  return `
    <div class="el-head" style="padding-bottom:10px"><div><div class="el-hi" style="font-size:20px">我的</div></div></div>
    <div class="now-card" style="display:flex;gap:12px;align-items:center">
      <span class="av" style="width:52px;height:52px;border-radius:50%;background:#e0e9fb;color:#1d4ed8;display:grid;place-items:center;font-size:20px;font-weight:800">王</span>
      <div style="flex:1">
        <div class="b" style="font-size:16px">${e.name}　${abilityPill(e.ability)}</div>
        <div class="tiny muted" style="margin-top:4px">${e.age} 岁 · ${e.living} · 档案 ${e.id.slice(-6)}</div>
      </div>
      <button class="btn sm soft" onclick="elderProfile()">档案</button>
    </div>

    <div class="sec-h"><h3>服务设置</h3></div>
    <div class="m-list el-list">
      <div class="m-item" style="display:flex;justify-content:space-between;align-items:center;padding:13px">
        <div><div class="b" style="font-size:13.5px">大字版</div><div class="tiny faint" style="margin-top:2px">正文字号 ≥14px，按钮 ≥44px</div></div>
        <div class="switch ${M.big ? 'on' : ''}" onclick="toggleBig()"><i></i></div>
      </div>
      <div class="m-item" style="display:flex;justify-content:space-between;align-items:center;padding:13px">
        <div><div class="b" style="font-size:13.5px">语音提示</div><div class="tiny faint" style="margin-top:2px">操作结果将被朗读</div></div>
        <div class="switch on"><i></i></div>
      </div>
      <div class="m-item" style="display:flex;justify-content:space-between;align-items:center;padding:13px">
        <div><div class="b" style="font-size:13.5px">家属代办</div><div class="tiny faint" style="margin-top:2px">已授权 王小军（长子）</div></div>
        <div class="switch on"><i></i></div>
      </div>
    </div>

    <div class="sec-h" style="margin-top:16px"><h3>我的设备</h3><a onclick="elderDevices()">管理 ›</a></div>
    <div class="m-list el-list">
      <div class="m-item" style="display:flex;justify-content:space-between;align-items:center;padding:13px">
        <div><div class="b" style="font-size:13.5px">SOS 按钮</div><div class="tiny faint" style="margin-top:2px">客厅床头 · 电量 86%</div></div>
        ${pill('在线', 'green')}
      </div>
      <div class="m-item" style="display:flex;justify-content:space-between;align-items:center;padding:13px">
        <div><div class="b" style="font-size:13.5px">智能手环</div><div class="tiny faint" style="margin-top:2px">心率 72 · 电量 41%</div></div>
        ${pill('在线', 'green')}
      </div>
    </div>

    <div class="sec-h" style="margin-top:16px"><h3>其他</h3></div>
    <div class="m-list el-list">
      ${[
        ['紧急联系人', '3 位 · 可独立于监护人设置', 'elderContacts()'],
        ['隐私与授权', '健康信息、位置信息授权状态', 'elderPrivacy()'],
        ['评估记录', '最近一次 2026-06-18 · 下次复评 12-18', 'elderAssessments()'],
        ['帮助与教学', '电话下单 / 子女代办 图文指引', 'elderHelp()']
      ].map(([t, s, fn]) => `
        <div class="m-item" onclick="${fn}" style="cursor:pointer;display:flex;justify-content:space-between;align-items:center;padding:13px">
          <div><div class="b" style="font-size:13.5px">${t}</div><div class="tiny faint" style="margin-top:2px">${s}</div></div>
          <span class="faint">›</span>
        </div>`).join('')}
    </div>
    <button class="btn block" style="margin-top:14px" onclick="elderCallService()">📞 电话下单 / 联系服务站</button>
  `;
}

function toggleBig() {
  M.big = !M.big;
  $('.screen').classList.toggle('big-mode', M.big && M.role === 'elder');
  renderMobile();
  toast(M.big ? '已切换到大字版' : '已切换标准字号');
}

function elderProfile() {
  const e = YL.elder('310113000001');
  modal({
    scope: 'phone', size: 'md', title: '我的档案', sub: '一数一源，非必要不重复采集',
    body: `
      <div class="profile"><span class="av">王</span><div class="c"><b>${e.name}</b><span>${e.id}</span></div>${abilityPill(e.ability)}</div>
      <div class="kv"><span class="k">性别 / 年龄</span><span class="v">女 · ${e.age} 岁</span></div>
      <div class="kv"><span class="k">居住方式</span><span class="v">${e.living}</span></div>
      <div class="kv"><span class="k">主要供养者</span><span class="v">${e.supporter}</span></div>
      <div class="kv"><span class="k">所在社区</span><span class="v">${e.street} ${e.community}</span></div>
      <div class="kv"><span class="k">住址</span><span class="v">${e.addr}</span></div>
      <div class="kv"><span class="k">身份证号</span><span class="v">3101**********5521</span></div>
      <div class="kv"><span class="k">补贴类型</span><span class="v">${e.subsidy} ¥${e.subsidyAmt}/月</span></div>
      <div class="kv"><span class="k">主监护人</span><span class="v">${e.family}</span></div>
      ${notice('身份证号与健康信息加密存储，界面脱敏显示；修改需网格员上门核实。', 'neutral', '🔒')}`,
    footer: `<button class="btn primary block" onclick="closeModal()">知道了</button>`
  });
}

function elderDevices() {
  modal({
    scope: 'phone', size: 'md', title: '设备管理', sub: 'MQTT 网关接入，心跳超时自动离线预警',
    body: `
      <div class="list-check">
        <div class="r ok"><span>●</span><span>SOS 按钮 DEV-0031　在线　电量 86%</span><span class="st">13:58 触发</span></div>
        <div class="r ok"><span>●</span><span>智能手环 DEV-0042　在线　电量 41%</span><span class="st">正常</span></div>
        <div class="r"><span>●</span><span>门磁 DEV-0055　离线 2 天</span><span class="st">待巡检</span></div>
      </div>
      ${notice('设备离线超过 12 小时将生成「设备离线」告警并转派网格员核实。', 'warn', '⚠')}`,
    footer: `<button class="btn" onclick="toast('设备自检中…')">设备自检</button>
      <button class="btn primary" onclick="closeModal();elderSOS()">测试 SOS</button>`
  });
}

function elderContacts() {
  modal({
    scope: 'phone', size: 'md', title: '紧急联系人', sub: '紧急联系人与监护关系分离设置',
    body: `
      ${notice('谢桂华（2009）指出赡养强度取决于居住安排而非子女数量；独居老人即使有子女，也可能需要把邻居或社区纳入联络链。', 'info', 'ⓘ')}
      <div class="list-check" style="margin-top:10px">
        <div class="r ok"><span>1</span><span>王小军（长子）　139****8812</span><span class="st">已授权</span></div>
        <div class="r ok"><span>2</span><span>周敏（网格员）　021-6xxx 8800</span><span class="st">已授权</span></div>
        <div class="r ok"><span>3</span><span>刘阿姨（邻居）　138****9032</span><span class="st">已授权</span></div>
      </div>
      <div class="dsec">调整顺序</div>
      ${field('通知顺序', `<select class="input"><option>家属 → 网格员 → 邻居</option><option>网格员 → 家属 → 邻居</option></select>`, '告警同时通知，顺序仅用于拨号优先级')}`,
    footer: `<button class="btn" onclick="toast('已新增一位紧急联系人')">新增联系人</button>
      <button class="btn primary" onclick="closeModal();toast('联系人设置已保存')">保存</button>`
  });
}

function elderPrivacy() {
  modal({
    scope: 'phone', size: 'md', title: '隐私与授权', sub: '最小必要采集 · 单独同意 · 限期留存',
    body: `
      <div class="list-check">
        <div class="r ok"><span>已授权</span><span>健康与能力评估信息（用于服务匹配）</span><span class="st">有效期 1 年</span></div>
        <div class="r ok"><span>已授权</span><span>服务期间位置信息（仅签到签退两点留存）</span><span class="st">工单结束后 3 年</span></div>
        <div class="r"><span>未授权</span><span>家属查看完整健康档案</span><span class="st">部分可见</span></div>
        <div class="r no"><span>已拒绝</span><span>向第三方服务商共享用药记录</span><span class="st">不允许</span></div>
      </div>
      ${notice('位置数据仅在工单有效期内可见，结算后仅保留签到与签退两个时点的坐标用于举证。', 'neutral', '🔒')}
      <button class="btn block" style="margin-top:12px" onclick="toast('已生成个人信息副本，将发送至预留手机号')">申请个人信息副本</button>`,
    footer: `<button class="btn primary block" onclick="closeModal()">关闭</button>`
  });
}

function elderAssessments() {
  modal({
    scope: 'phone', size: 'md', title: '能力评估记录', sub: 'ADL 六项 + IADL 量表，持证评估员上门完成',
    body: `
      <div class="total-box" style="margin-top:0">
        <div class="line"><span>评估日期</span><span>2026-06-18</span></div>
        <div class="line"><span>评估员</span><span>持证评估员 王静</span></div>
        <div class="line big"><span>能力等级</span><span>中度失能</span></div>
      </div>
      <div class="dsec">ADL 六项得分</div>
      <div class="list-check">
        ${[['进食', '需部分协助'], ['穿衣', '需部分协助'], ['洗澡', '完全依赖'], ['如厕', '需部分协助'], ['转移', '可独立'], ['控制二便', '需协助']]
          .map(([k, v]) => `<div class="r"><span style="width:70px;font-weight:650">${k}</span><span>${v}</span><span class="st" style="color:var(--muted)">3/4</span></div>`).join('')}
      </div>
      ${notice('下次复评到期日 2026-12-18，系统将在到期前 30 天生成待办。', 'warn', '⚠')}`,
    footer: `<button class="btn primary block" onclick="closeModal()">关闭</button>`
  });
}

function elderHelp() {
  modal({
    scope: 'phone', size: 'md', title: '帮助与教学',
    body: `
      <div class="m-list">
        <div class="m-item"><div class="t"><span>如何电话下单？</span></div><div class="s">拨打 021-6xxx 8800，报出身份证号后 4 位即可。坐席将为您代录工单，并电话回读确认。</div></div>
        <div class="m-item"><div class="t"><span>子女如何帮我代办？</span></div><div class="s">在「我的-家属代办」中授权，家属即可在其手机上下单、付费，权限可随时撤销。</div></div>
        <div class="m-item"><div class="t"><span>上门服务怎么确认？</span></div><div class="s">护理员上门后会扫码签到，您的手机会收到「已到场」提醒；服务完成后可查看照片与时长。</div></div>
        <div class="m-item"><div class="t"><span>紧急情况怎么办？</span></div><div class="s">按红色的 SOS 按钮，或直接拨 120。系统会同时通知家属、网格员与社区值班。</div></div>
      </div>`,
    footer: `<button class="btn primary block" onclick="closeModal()">我知道了</button>`
  });
}

function elderCallService() {
  modal({
    scope: 'phone', size: 'sm', title: '电话下单', sub: '不会使用智能手机也可获得服务',
    body: `
      <div style="text-align:center;padding:10px 0">
        <div style="width:64px;height:64px;border-radius:50%;background:var(--green-l);color:var(--green);display:grid;place-items:center;font-size:28px;margin:0 auto 14px">📞</div>
        <div class="b" style="font-size:19px">021-6xxx 8800</div>
        <div class="tiny muted" style="margin-top:6px">服务站坐席 7:00—21:00 · 紧急热线 24 小时</div>
      </div>
      ${notice('坐席受理时录入的信息将与电话录音绑定留痕，工单号会以短信发送给您。', 'neutral', 'ⓘ')}`,
    footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
      <button class="btn primary" onclick="closeModal();toast('正在拨号…')">拨打</button>`
  });
}

/* ============================================================
   家属端
   ============================================================ */
function renderFamilyPage(page) {
  if (page === 'elder') return familyElderPage();
  if (page === 'msg') return familyMsgPage();
  if (page === 'me') return familyMePage();
  return familyHomePage();
}

function familyElderPage() {
  const e = YL.elder(M.familyElder);
  return `
    <div class="fm-head"><h2>家人与住址</h2>
      <button class="tiny b" style="color:var(--blue)" onclick="switchElderSheet()">切换</button></div>

    <div class="fm-elder">
      <span class="av">${e.name.slice(0, 1)}</span>
      <div class="info"><b>${e.name}（母亲）· ${e.age} 岁</b><span>${e.street} ${e.community} · ${e.living}</span></div>
      ${abilityPill(e.ability)}
    </div>

    <div class="sec-h"><h3>家庭成员</h3><a onclick="familyAddMember()">添加 ›</a></div>
    <div class="m-list">
      <div class="m-item"><div class="t"><span>王小军（本人）</span>${pill('主监护人', 'blue')}</div>
        <div class="s">139****8812 · 已实名认证 · 可代办</div></div>
      <div class="m-item"><div class="t"><span>王小丽（妹妹）</span>${pill('已授权', 'green')}</div>
        <div class="s">137****6620 · 限查看进度与代付</div></div>
      <div class="m-item"><div class="t"><span>周敏（网格员）</span>${pill('社区', 'slate')}</div>
        <div class="s">021-6xxx 8800 · 紧急联系与上门核实</div></div>
      <div class="m-item"><div class="t"><span>刘阿姨（邻居）</span>${pill('紧急联系人', 'amber')}</div>
        <div class="s">138****9032 · 仅告警时通知</div></div>
    </div>

    <div class="sec-h"><h3>住址与门牌</h3><a onclick="familyAddress()">修改申请 ›</a></div>
    <div class="now-card" style="background:#fff;padding:14px 15px">
      <div class="kv" style="padding-top:0"><span class="k">服务地址</span><span class="v">${e.addr}</span></div>
      <div class="kv"><span class="k">所属网格</span><span class="v">${e.street} ${e.community} · 第 3 网格</span></div>
      <div class="kv"><span class="k">门禁方式</span><span class="v">单元门密码 · 已授权护理员临时开门</span></div>
      <div class="kv" style="border-bottom:0;padding-bottom:0"><span class="k">服务范围</span><span class="v">3 公里圈内 · 8 家服务商可派</span></div>
    </div>
    ${notice('地址变更需网格员上门核实后生效，避免派单到错误地址。', 'neutral', 'ⓘ')}`;
}

function familyAddMember() {
  modal({
    scope: 'phone', size: 'sm', title: '添加家庭成员', sub: '新增成员需老人端确认授权范围',
    body: `
      ${field('姓名', `<input class="input" placeholder="如：王小丽">`, '', true)}
      ${field('关系', `<select class="input"><option>子女</option><option>配偶</option><option>兄弟姐妹</option><option>其他亲属</option></select>`, '', true)}
      ${field('手机号', `<input class="input" placeholder="用于接收告警与服务通知">`, '', true)}
      <div class="dsec">授权范围</div>
      <div class="list-check">
        <div class="r ok"><span>✓</span><span>查看服务进度与到场证明</span><span class="st">默认</span></div>
        <div class="r ok"><span>✓</span><span>接收告警通知</span><span class="st">默认</span></div>
      </div>
      <div class="chips" style="margin-top:10px">
        <span class="chip" onclick="this.classList.toggle('on')">代为下单</span>
        <span class="chip" onclick="this.classList.toggle('on')">代为支付</span>
        <span class="chip" onclick="this.classList.toggle('on')">查看能力评估</span>
      </div>
      ${notice('代办类授权需老人本人确认，未确认前仅可查看。', 'warn', '⚠')}`,
    footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
      <button class="btn primary" onclick="closeModal();toast('邀请已发送，待老人确认授权')">发送邀请</button>`
  });
}

function familyAddress() {
  const e = YL.elder(M.familyElder);
  modal({
    scope: 'phone', size: 'md', title: '住址变更申请', sub: '提交后由所属网格员上门核实，生效前仍按原地址派单',
    body: `
      <div class="kv"><span class="k">当前地址</span><span class="v">${e.addr}</span></div>
      ${field('新地址', `<textarea class="input" rows="2">${e.addr}</textarea>`, '精确到楼栋、单元、门牌')}
      <div class="grid2">
        ${field('所属街道', `<select class="input"><option>${e.street}</option><option>锦华街道</option><option>南苑街道</option></select>`)}
        ${field('所属社区', `<select class="input"><option>${e.community}</option><option>锦华一社区</option><option>南苑二社区</option></select>`)}
      </div>
      <div class="dsec">证明材料</div>
      <div class="photo-grid">
        <div class="photo filled"><span class="ic">🖼</span>门牌照</div>
        <div class="photo"><span class="ic">＋</span>上传</div>
        <div class="photo"><span class="ic">＋</span>上传</div>
      </div>
      ${notice('跨街道变更会触发服务范围与补贴归属重新校验，审核期间不影响已有订单。', 'neutral', 'ⓘ')}`,
    footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
      <button class="btn primary" onclick="closeModal();toast('变更申请已提交，网格员将在 2 个工作日内上门核实')">提交申请</button>`
  });
}

function familyHomePage() {
  const e = YL.elder(M.familyElder);
  return `
    <div class="fm-head">
      <h2>我的家人</h2>
      <button class="tiny b" style="color:var(--blue)" onclick="switchElderSheet()">切换</button>
    </div>
    <div class="fm-elder">
      <span class="av">${e.name.slice(0, 1)}</span>
      <div class="info"><b>${e.name}（母亲）· ${e.age} 岁 · ${e.living}</b><span>${e.street} ${e.community}</span></div>
      <button class="btn sm ghost" onclick="switchElderSheet()">切换 ›</button>
    </div>

    <div class="mode-card">
      <div><b>${M.familyMode ? '长者模式已开启' : '长者模式已关闭'}</b>
      <span>${M.familyMode ? '可代为下单 · 代为支付 · 月度额度上限 ¥' + M.quota : '无法代办，仅可查看公开进度'}</span></div>
      <div class="switch ${M.familyMode ? 'on' : ''}" onclick="toggleFamilyMode()"><i></i></div>
    </div>

    <div class="sec-h"><h3>今日服务</h3><a onclick="familyTimeline()">全部记录 ›</a></div>
    <div class="now-card" style="background:#fff">
      <div class="timeline">
        <div class="tl done"><span class="nd"></span><div class="c"><b>已下单</b><span>助洁服务 · 14:00—15:00</span></div><span class="tm">09:12</span></div>
        <div class="tl done"><span class="nd"></span><div class="c"><b>王阿姨已出发</b><span>预计 14:05 到达</span></div><span class="tm">13:40</span></div>
        <div class="tl now"><span class="nd"></span><div class="c"><b>服务进行中</b><span>预计 15:00 结束</span></div><span class="tm">14:05</span></div>
        <div class="tl"><span class="nd"></span><div class="c"><b>待签退与评价</b><span>服务完成后推送照片</span></div><span class="tm">—</span></div>
      </div>
    </div>

    ${notice('最关心的信息优先：<b>人到了没有</b>、<b>服务做没做</b>，而不是工单状态码。', 'info', '✓')}

    <div class="sec-h" style="margin-top:16px"><h3>快捷代办</h3></div>
    <div class="svc-grid">
      <button class="svc" onclick="familyBook()"><span class="ic" style="background:#e8f1ff;color:#1d4ed8">＋</span><span>代下单</span><span class="p">选择服务</span></button>
      <button class="svc" onclick="familyPayList()"><span class="ic" style="background:#fff1e6;color:#c2410c">￥</span><span>代付账单</span><span class="p">1 张待付</span></button>
      <button class="svc" onclick="familyQuota()"><span class="ic" style="background:#e6f7f4;color:#0f766e">◧</span><span>额度设置</span><span class="p">¥${M.quota}</span></button>
      <button class="svc" onclick="familyContacts()"><span class="ic" style="background:#ffecef;color:#be123c">☎</span><span>紧急联系人</span><span class="p">3 位</span></button>
      <button class="svc" onclick="familyAssess()"><span class="ic" style="background:#f1ecff;color:#6d28d9">▤</span><span>能力评估</span><span class="p">中度失能</span></button>
      <button class="svc" onclick="familyDevice()"><span class="ic" style="background:#e8f1ff;color:#1d4ed8">◎</span><span>设备状态</span><span class="p">2 台在线</span></button>
    </div>

    <div class="sec-h"><h3>消息提醒</h3><a onclick="mGo('msg')">全部 ›</a></div>
    <div class="m-list">
      <div class="m-item"><div class="t"><span>到达提醒</span><span class="tiny faint">13:40</span></div><div class="s">王阿姨已出发，25 分钟后到达母亲家</div></div>
      <div class="m-item"><div class="t"><span>补贴到账</span><span class="tiny faint">12-10</span></div><div class="s">12 月失能护理补贴 ¥600.00 已到账</div></div>
    </div>
  `;
}

function switchElderSheet() {
  modal({
    scope: 'phone', size: 'sm', title: '切换照护对象',
    body: `<div style="display:flex;flex-direction:column;gap:8px">
      ${YL.state.elders.filter(e => ['310113000001', '310113000003'].includes(e.id)).map(e => `
        <div class="pick ${M.familyElder === e.id ? 'on' : ''}" onclick="pickElder('${e.id}')">
          <span class="radio"></span>
          <div class="c"><b>${e.name} · ${e.age} 岁</b><span>${e.living} · ${ABILITY[e.ability]} · ${e.street}</span></div>
        </div>`).join('')}
    </div>`,
    footer: `<button class="btn ghost" onclick="closeModal()">取消</button>`
  });
}

function pickElder(id) {
  M.familyElder = id;
  closeModal();
  renderMobile();
  toast('已切换照护对象');
}

function toggleFamilyMode() {
  if (M.familyMode) {
    modal({
      scope: 'phone', size: 'sm', title: '关闭长者模式？',
      body: `${notice('关闭后您将无法代老人下单与支付，已有的服务不受影响。', 'warn', '⚠')}
        <div class="dsec">关闭后保留</div>
        <div class="list-check">
          <div class="r ok"><span>✓</span><span>查看服务进度与到场证明</span><span class="st">保留</span></div>
          <div class="r no"><span>✕</span><span>代为下单、代为支付</span><span class="st">解除</span></div>
        </div>`,
      footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
        <button class="btn danger" onclick="closeModal();M.familyMode=false;renderMobile();toast('长者模式已关闭')">确认关闭</button>`
    });
  } else {
    familyAuthorize();
  }
}

function familyAuthorize() {
  modal({
    scope: 'phone', size: 'md', title: '开启长者模式', sub: '需老人端确认授权，授权内容与额度一并可见',
    body: `
      ${notice('为避免家属在不知情状态下代为决策，授权需由老人本人确认（或由网格员上门见证）。', 'info', 'ⓘ')}
      <div class="dsec">授权内容</div>
      <div class="list-check">
        ${M.familyAuth.map(a => `<div class="r ok"><span>✓</span><span>${a}</span><span class="st">允许</span></div>`).join('')}
      </div>
      <div class="dsec">月度额度</div>
      <div class="seg" style="width:100%">
        ${[300, 500, 1000].map(v => `<button class="${v === 500 ? 'on' : ''}" style="flex:1" onclick="this.parentElement.querySelectorAll('button').forEach(b=>b.classList.remove('on'));this.classList.add('on');M.quota=${v}">¥${v}</button>`).join('')}
      </div>
      <div class="dsec">授权有效期</div>
      <select class="input"><option>1 年（默认）</option><option>6 个月</option><option>长期，可随时撤销</option></select>`,
    footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
      <button class="btn primary" onclick="closeModal();M.familyMode=true;renderMobile();toast('长者模式已开启，老人已收到通知')">发送授权请求</button>`
  });
}

function familyTimeline() {
  modal({
    scope: 'phone', size: 'md', title: '服务记录', sub: '每条记录含签到时间、定位与照片',
    body: `<div class="m-list">
      ${[
        ['12-14', '助洁服务 · 王阿姨', '服务中，13:58 签到 · 定位偏差 12m', '进行中'],
        ['12-13', '关怀探访 · 孙师傅', '10:02 签到，11:05 签退，服务 63 分钟 · 照片 2 张', '已完成'],
        ['12-11', '助餐 · 赵阿姨', '11:30 签到，12:15 签退 · 照片 1 张', '已完成']
      ].map(([d, t, s, st]) => `
        <div class="m-item">
          <div class="t"><span>${t}</span>${pill(st, st === '已完成' ? 'green' : 'blue')}</div>
          <div class="s">${d} · ${s}</div>
          <div class="foot"><span class="tiny faint">查看凭证 ›</span><span class="tiny b" style="color:var(--blue)">评价</span></div>
        </div>`).join('')}
    </div>`,
    footer: `<button class="btn primary block" onclick="closeModal()">关闭</button>`
  });
}

function familyBook() {
  if (!M.familyMode) {
    modal({
      scope: 'phone', size: 'sm', title: '暂无代办权限',
      body: `${notice('长者模式已关闭，无法代为下单。', 'danger', '!')}`,
      footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
        <button class="btn primary" onclick="closeModal();familyAuthorize()">开启长者模式</button>`
    });
    return;
  }
  const e = YL.elder(M.familyElder);
  modal({
    scope: 'phone', size: 'md', title: '代为下单', sub: `为 ${e.name} 预约服务 · 额度剩余 ¥${M.quota - 45} / ¥${M.quota}`,
    body: `
      <div class="field"><span>选择服务项目 <span class="req">*</span></span></div>
      <div class="chips" id="famItemChips" style="margin-bottom:14px">
        ${YL.state.items.filter(i => i.cat !== '文娱').slice(0, 8).map((i, idx) => `
          <span class="chip ${idx === 0 ? 'on' : ''}" data-id="${i.id}" onclick="pickFamItem(this)">${i.name.split('（')[0]} ¥${i.price}</span>`).join('')}
      </div>
      <div class="grid2">
        ${field('日期', `<select class="input" id="famDate"><option>今天 ${YL.md()}</option><option>明天 ${YL.mdPlus(1)}</option></select>`, '', true)}
        ${field('时段', `<select class="input" id="famTime"><option>15:00—16:00</option><option>16:00—17:00</option></select>`, '', true)}
      </div>
      <div style="height:10px"></div>
      ${field('备注给护理员', `<textarea class="input" placeholder="如：母亲耳背，请按门铃后多等一会儿…"></textarea>`)}
      <div class="total-box">
        <div class="line"><span>项目价格</span><span id="famPrice">¥18.00</span></div>
        <div class="line"><span>补贴抵扣</span><span style="color:var(--green)" id="famSub">-¥12.60</span></div>
        <div class="line big"><span>预计自费</span><span id="famSelf">¥5.40</span></div>
      </div>
      ${notice('本次代付将计入月度额度，额度用尽后需老人本人确认。', 'neutral', 'ⓘ')}`,
    footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
      <button class="btn primary" onclick="submitFamilyBook()">确认下单</button>`
  });
}

function pickFamItem(el) {
  $$('#famItemChips .chip').forEach(c => c.classList.remove('on'));
  el.classList.add('on');
  const it = YL.item(el.dataset.id);
  $('#famPrice').textContent = money(it.price);
  $('#famSub').textContent = '-' + money(it.price * it.subRate);
  $('#famSelf').textContent = money(it.price * (1 - it.subRate));
}

function submitFamilyBook() {
  const chip = $('#famItemChips .chip.on');
  if (!chip) return toast('请选择服务项目', 'warn');
  submitBooking(chip.dataset.id, M.familyElder, true);
}

function familyPayList() {
  const b = M.unpaidBill;
  modal({
    scope: 'phone', size: 'md', title: '代付账单', sub: '账单由服务完成后的规则引擎生成',
    body: `
      <div class="m-item" style="border-color:#fecdd3">
        <div class="t"><span>${YL.item(YL.order(b.orderId).itemId).name}</span>${pill(b.status === '已付' ? '已支付' : '未支付', b.status === '已付' ? 'green' : 'amber')}</div>
        <div class="s">${YL.elder(b.elderId).name} · 12-13 14:00—15:00 · 账单号 BL20261213000019</div>
        <div class="total-box" style="margin-top:10px">
          <div class="line"><span>项目合计</span><span>${money(b.total)}</span></div>
          <div class="line"><span>补贴抵扣</span><span style="color:var(--green)">-${money(b.subsidy)}</span></div>
          <div class="line big"><span>自费应付</span><span>${money(b.self)}</span></div>
        </div>
        <div class="chips" style="margin-top:10px"><span class="chip">查看计费明细</span><span class="chip">规则版本 R-2026Q4</span></div>
      </div>`,
    footer: `<button class="btn ghost" onclick="closeModal()">稍后</button>
      <button class="btn primary" onclick="closeModal();familyPayConfirm()">为母亲支付 ${money(b.self)}</button>`
  });
}

function familyPayConfirm() {
  const b = M.unpaidBill;
  b.status = '已付';
  const o = YL.order(b.orderId); if (o.id) { o.pay = '已付'; YL.save(); }
  modal({
    scope: 'phone', size: 'sm', title: '支付成功',
    body: `<div style="text-align:center;padding:16px 0">
      <div style="width:56px;height:56px;border-radius:50%;background:var(--green-l);color:var(--green);display:grid;place-items:center;font-size:24px;margin:0 auto 12px">✓</div>
      <div class="b" style="font-size:17px">已支付 ${money(b.self)}</div>
      <div class="tiny muted" style="margin-top:6px">老人端已收到「账单已结清」通知</div>
    </div>
    <div class="kv"><span class="k">本月已用额度</span><span class="v">¥${45 + b.self} / ¥${M.quota}</span></div>`,
    footer: `<button class="btn primary block" onclick="closeModal();renderMobile()">完成</button>`
  });
}

function familyQuota() {
  modal({
    scope: 'phone', size: 'sm', title: '代办额度设置', sub: '额度上限是「不知情代决策」的防线',
    body: `
      ${field('月度额度上限', `<select class="input" id="quotaSel" onchange="M.quota=+this.value">
        <option value="300" ${M.quota === 300 ? 'selected' : ''}>¥300</option>
        <option value="500" ${M.quota === 500 ? 'selected' : ''}>¥500</option>
        <option value="1000" ${M.quota === 1000 ? 'selected' : ''}>¥1000</option>
        <option value="0">不设上限（需老人二次确认）</option>
      </select>`, '本月已使用 ¥45.00', true)}
      ${notice('额度调整将通知老人本人；达到上限后系统自动拦截代办支付。', 'neutral', 'ⓘ')}
      <div class="dsec">当前使用</div>
      <div class="progress"><i style="width:9%"></i></div>
      <div class="row between tiny faint"><span>¥45.00</span><span>¥${M.quota}</span></div>`,
    footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
      <button class="btn primary" onclick="closeModal();renderMobile();toast('额度已更新，已通知老人')">保存</button>`
  });
}

function familyContacts() {
  modal({
    scope: 'phone', size: 'md', title: '紧急联系人（代为设置）', sub: '可新增邻居、社区值班等非亲属联系人',
    body: `
      <div class="list-check">
        <div class="r ok"><span>1</span><span>王小军（本人）　139****8812</span><span class="st">主联系人</span></div>
        <div class="r ok"><span>2</span><span>周敏（网格员）　021-6xxx 8800</span><span class="st">已授权</span></div>
        <div class="r ok"><span>3</span><span>刘阿姨（邻居）　138****9032</span><span class="st">已授权</span></div>
      </div>
      <div class="dsec">新增联系人</div>
      <div class="grid2">
        ${field('姓名', `<input class="input" placeholder="如：社区值班">`)}
        ${field('电话', `<input class="input" placeholder="手机号或座机">`)}
      </div>
      ${notice('告警时系统会同时通知全部联系人；顺序仅用于拨号优先级。', 'neutral', 'ⓘ')}`,
    footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
      <button class="btn primary" onclick="closeModal();toast('联系人已添加，已同步至老人端')">添加</button>`
  });
}

function familyAssess() {
  modal({
    scope: 'phone', size: 'md', title: '能力评估记录', sub: '仅展示与服务相关的结论，原始量表需老人授权',
    body: `
      <div class="total-box" style="margin-top:0">
        <div class="line"><span>最近评估</span><span>2026-06-18</span></div>
        <div class="line"><span>评估员</span><span>王静（持证）</span></div>
        <div class="line big"><span>能力等级</span><span>中度失能</span></div>
      </div>
      <div class="dsec">服务包配置（按等级自动生成）</div>
      <div class="list-check">
        <div class="r ok"><span>✓</span><span>助洁 2 次 / 月 · 补贴 60%</span><span class="st">已启用</span></div>
        <div class="r ok"><span>✓</span><span>助浴 1 次 / 月 · 补贴 80%</span><span class="st">已启用</span></div>
        <div class="r ok"><span>✓</span><span>关怀探访 1 次 / 周 · 全额补贴</span><span class="st">已启用</span></div>
      </div>
      ${notice('下次复评 2026-12-18，可提前预约评估员上门。', 'warn', '⚠')}`,
    footer: `<button class="btn" onclick="closeModal();toast('已提交复评预约申请')">预约复评</button>
      <button class="btn primary" onclick="closeModal()">关闭</button>`
  });
}

function familyDevice() {
  modal({
    scope: 'phone', size: 'md', title: '设备状态', sub: '离线与异常体征自动预警',
    body: `
      <div class="list-check">
        <div class="r ok"><span>●</span><span>SOS 按钮　在线 · 电量 86%</span><span class="st">13:58 触发</span></div>
        <div class="r ok"><span>●</span><span>智能手环　在线 · 心率 72</span><span class="st">正常</span></div>
        <div class="r no"><span>●</span><span>门磁　离线 2 天</span><span class="st">已转派网格员</span></div>
      </div>
      ${notice('13:58 触发了一次 SOS，处置进展：调度员已接听、网格员已上门。', 'warn', '⚠')}`,
    footer: `<button class="btn" onclick="closeModal();toast('已申请更换门磁电池')">报修</button>
      <button class="btn primary" onclick="closeModal()">关闭</button>`
  });
}

function familyMsgPage() {
  return `
    <div class="fm-head"><h2>消息</h2><span class="tiny b" style="color:var(--blue)" onclick="toast('已全部标为已读')">全部已读</span></div>
    <div class="chips" style="margin-bottom:12px"><span class="chip on">全部</span><span class="chip">告警</span><span class="chip">服务</span><span class="chip">补贴</span></div>
    <div class="m-list">
      ${[
        ['SOS 告警', '母亲于 13:58 触发 SOS，调度员已接听，网格员已上门核实。', '13:58', 'danger'],
        ['到达提醒', '王阿姨已出发，预计 14:05 到达母亲家。', '13:40', 'blue'],
        ['账单提醒', '12-13 压疮护理账单待支付 ¥15.00。', '12-14 09:00', 'amber'],
        ['补贴到账', '12 月失能护理补贴 ¥600.00 已到账。', '12-10', 'green'],
        ['评估到期', '母亲的失能等级将于 12-18 到期，请预约复评。', '12-08', 'violet']
      ].map(([t, s, tm, c]) => `
        <div class="m-item">
          <div class="t"><span>${t}</span><span class="tiny faint">${tm}</span></div>
          <div class="s">${s}</div>
        </div>`).join('')}
    </div>`;
}

function familyMePage() {
  return `
    <div class="fm-head"><h2>我的</h2></div>
    <div class="m-item" style="display:flex;gap:11px;align-items:center;margin-bottom:14px">
      <span class="av" style="width:44px;height:44px;border-radius:50%;background:#e0e9fb;color:#1d4ed8;display:grid;place-items:center;font-weight:800">王</span>
      <div style="flex:1"><div class="b">王小军</div><div class="tiny muted">长子 · 已实名认证 · 关联 2 位老人</div></div>
      ${pill('已授权', 'green')}
    </div>
    <div class="m-list">
      ${[
        ['授权管理', '4 项代办授权 · 有效期至 2027-12-14', 'familyAuthManage()'],
        ['代办记录', '本月代下单 2 次 · 代付 1 笔', 'toast(\'近 30 天记录已生成\')'],
        ['通知设置', '告警电话 + 微信推送', 'toast(\'通知设置已打开\')'],
        ['帮助中心', '如何协助老人使用服务', 'elderHelp()']
      ].map(([t, s, fn]) => `
        <div class="m-item" onclick="${fn}" style="cursor:pointer;display:flex;justify-content:space-between;align-items:center;padding:13px">
          <div><div class="b" style="font-size:13.5px">${t}</div><div class="tiny faint" style="margin-top:2px">${s}</div></div>
          <span class="faint">›</span>
        </div>`).join('')}
    </div>
    ${notice('家属端不是老人端的附属，而是通过「长者模式」获得代办权限的独立客户端。', 'info', 'ⓘ')}`;
}

function familyAuthManage() {
  modal({
    scope: 'phone', size: 'md', title: '授权管理', sub: '可逐项撤销，撤销后立即生效',
    body: `<div class="list-check">
      ${M.familyAuth.map((a, i) => `<div class="r ok"><span>✓</span><span>${a}</span><span class="st" style="color:var(--red)" onclick="toast('已撤销：'+'${a}')">撤销</span></div>`).join('')}
    </div>
    ${notice('授权由老人端发起并可随时撤回；系统留存授权与撤回记录。', 'neutral', '🔒')}`,
    footer: `<button class="btn danger" onclick="closeModal();M.familyMode=false;renderMobile();toast('已解除全部代办授权')">解除全部授权</button>
      <button class="btn primary" onclick="closeModal()">完成</button>`
  });
}

/* ============================================================
   护理员端
   ============================================================ */
function workerTasks() {
  const all = [
    { id: 'SO20261214000028', title: '助洁 · 王秀英', time: '14:00—15:00', addr: '幸福里 3 号楼 502', state: 'todo', extra: '已超时 12 分钟', urgent: true },
    { id: 'SO20261214000031', title: '助餐 · 李国栋', time: '14:30—15:30', addr: '锦华苑 6 号楼 301', state: 'doing', extra: '服务中 · 剩余 38 分钟' },
    { id: 'SO20261214000036', title: '助餐 · 陈桂芳', time: '16:00—17:00', addr: '幸福里 5 号楼 401', state: 'doing', extra: '服务中 · 剩余 58 分钟' },
    { id: 'SO20261213000012', title: '关怀探访 · 王秀英', time: '昨日 10:00', addr: '幸福里 3 号楼 502', state: 'done', extra: '已完成 · 63 分钟 · 评价 5 星' }
  ];
  const map = { todo: '待接单', doing: '进行中', done: '已完成' };
  const list = all.filter(t => t.state === M.workerTab);
  return `
    <div class="wk-head">
      <h2>今日任务</h2>
      <p>${YL.dateCN()} · 共 3 单 · 已完成 1 单 · 准时率 96.1%</p>
    </div>
    <div class="wk-tabs">
      ${Object.entries(map).map(([k, v]) => `<button class="${M.workerTab === k ? 'on' : ''}" onclick="M.workerTab='${k}';M.page.worker='tasks';renderMobile()">${v}</button>`).join('')}
    </div>
    ${list.length ? list.map(t => `
      <div class="wk-card">
        <div class="h">
          <div><b>${t.title}</b><small>${t.time} · 工单 ${t.id.slice(-8)}</small></div>
          ${pill(t.extra.split(' · ')[0], t.urgent ? 'red' : t.state === 'doing' ? 'green' : t.state === 'done' ? 'slate' : 'amber')}
        </div>
        <div class="meta">
          <div class="r"><b>地址</b><span>${t.addr}</span></div>
          <div class="r"><b>备注</b><span>${t.state === 'todo' ? '行动不便，请协助开门' : '母亲耳背，门铃后请多等一会儿'}</span></div>
          <div class="r"><b>补贴</b><span>${t.state === 'done' ? '已结算' : '系统自动核算，无需手工填单'}</span></div>
        </div>
        <div class="row" style="gap:8px">
          ${t.state === 'todo' ? `<button class="btn wk-big primary" onclick="workerAccept('${t.id}')">接单</button>
            <button class="btn wk-big" onclick="workerReport('${t.id}')">无法接单</button>` : ''}
          ${t.state === 'doing' ? `<button class="btn wk-big primary" onclick="openScanModal()">扫码签到</button>
            <button class="btn wk-big" onclick="workerService('${t.id}')">服务中</button>` : ''}
          ${t.state === 'done' ? `<button class="btn wk-big soft" onclick="workerReceipt('${t.id}')">查看服务凭证</button>` : ''}
        </div>
      </div>`).join('') : `<div class="empty">暂无${map[M.workerTab]}任务</div>`}
    <div class="m-item" style="margin-top:12px">
      <div class="s">提示：拒单需填写原因并申请调度重新派单，频繁拒单将影响个人信用分。</div>
    </div>`;
}

function renderWorkerPage(page) {
  if (page === 'me') return workerMePage();
  return workerTasks();
}

function workerAccept(id) {
  modal({
    scope: 'phone', size: 'sm', title: '确认接单', sub: '接单后 30 分钟内需到达并签到',
    body: `
      <div class="kv"><span class="k">服务对象</span><span class="v">${YL.elder(YL.order(id).elderId).name || '王秀英'}</span></div>
      <div class="kv"><span class="k">计划时间</span><span class="v">今天 14:00—15:00</span></div>
      <div class="kv"><span class="k">路程预估</span><span class="v">0.8 公里 · 约 10 分钟</span></div>
      <div class="kv"><span class="k">注意事项</span><span class="v">行动不便，请协助开门</span></div>
      ${notice('接单后请勿私下更换服务人员，变更需经调度员改派。', 'warn', '⚠')}`,
    footer: `<button class="btn ghost" onclick="closeModal()">稍后</button>
      <button class="btn primary" onclick="closeModal();toast('接单成功，请按时上门')">确认接单</button>`
  });
}

function workerReport(id) {
  modal({
    scope: 'phone', size: 'sm', title: '无法接单', sub: '工单将退回调度池并重新派单',
    body: `
      ${field('原因', `<select class="input"><option>身体不适</option><option>交通受阻</option><option>时间冲突</option><option>超出服务技能范围</option><option>其他</option></select>`, '', true)}
      ${field('补充说明', `<textarea class="input" placeholder="请简要说明，便于调度协调…"></textarea>`)}
      ${notice('本次拒单将计入个人准时率统计，调度员会与您电话确认。', 'warn', '⚠')}`,
    footer: `<button class="btn ghost" onclick="closeModal()">返回</button>
      <button class="btn danger" onclick="closeModal();toast('已退回调度池')">提交</button>`
  });
}

function openScanModal() {
  const detour = Math.random() < 0.5;
  const id = modal({
    scope: 'phone', size: 'md', title: '扫码签到', sub: '扫码 + 定位双校验，生成不可补造的到岗证据',
    body: `
      <div class="scan-box">
        <div class="frame"><i></i><div class="line"></div></div>
        <div class="cap">将门牌二维码置于取景框内</div>
      </div>
      <div class="list-check">
        <div class="r ok"><span>✓</span><span>工单校验：SO20261214000028</span><span class="st">有效</span></div>
        <div class="r ok"><span>✓</span><span>本次定位：${detour ? '距门牌 286 米' : '距门牌 12 米'}</span><span class="st">${detour ? '偏差超阈值' : '通过'}</span></div>
        <div class="r ok"><span>✓</span><span>时间校验：计划 14:00，当前 13:59</span><span class="st">准时</span></div>
      </div>
      <div class="row" style="margin-top:12px;gap:8px">
        <button class="btn block" onclick="toast('请将二维码对准取景框')">重新扫码</button>
        <button class="btn block" onclick="scanSimulate(${detour})">模拟扫码</button>
      </div>`,
    footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
      <button class="btn primary" onclick="scanResult(${detour})">完成签到</button>`
  });
}

function scanSimulate(detour) {
  closeModal();
  setTimeout(() => openScanModal(), 120);
}

function scanResult(detour) {
  closeModal();
  if (detour) {
    modal({
      scope: 'phone', size: 'sm', title: '定位偏差超阈值', sub: '需填写异常签到说明，由调度员复核',
      body: `
        ${notice('定位距门牌 286 米，超过 100 米阈值。签到记录将标记为「异常签到」并进入调度复核。', 'danger', '!')}
        <div class="dsec">异常原因</div>
        <div class="chips">
          <span class="chip on">信号漂移</span><span class="chip">门牌位置不准</span><span class="chip">先到社区驿站取物</span>
        </div>
        <div style="height:10px"></div>
        ${field('说明', `<textarea class="input" placeholder="请补充说明，便于调度员核实…"></textarea>`, '拍照可辅助证明', true)}
        <div class="photo-grid" style="margin-top:10px">
          <div class="photo filled"><span class="ic">📷</span>门牌照片</div>
          <div class="photo"><span class="ic">＋</span>补充照片</div>
          <div class="photo"><span class="ic">＋</span>补充照片</div>
        </div>`,
      footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
        <button class="btn primary" onclick="closeModal();toast('异常签到已提交，等待调度复核')">提交复核</button>`
    });
  } else {
    modal({
      scope: 'phone', size: 'sm', title: '签到成功',
      body: `<div style="text-align:center;padding:14px 0">
        <div style="width:56px;height:56px;border-radius:50%;background:var(--green-l);color:var(--green);display:grid;place-items:center;font-size:24px;margin:0 auto 12px">✓</div>
        <div class="b" style="font-size:16px">13:59 签到成功</div>
        <div class="tiny muted" style="margin-top:6px">距门牌 12 米 · 已推送到场提醒给老人及家属</div>
      </div>
      ${notice('服务完成后请核对服务内容并上传照片，签退时自动计算时长。', 'info', 'ⓘ')}`,
      footer: `<button class="btn primary block" onclick="closeModal();workerService('SO20261214000028')">开始服务</button>`
    });
    toast('签到成功');
  }
}

function workerService(id) {
  modal({
    scope: 'phone', size: 'md', title: '服务中', sub: '服务内容留痕 · 照片仅绑定本工单',
    body: `
      <div class="alert-hero" style="background:linear-gradient(150deg,#0f9d76,#0b7f5f)">
        <div class="l1"><span class="live"></span>服务计时中</div>
        <h3>助洁 · 王秀英</h3>
        <p>13:59 签到 · 预计服务 60 分钟</p>
      </div>
      <div class="dsec">服务内容核对</div>
      <div class="list-check">
        ${['居室清扫（地面、桌面）', '厨房油污清理', '卫生间清洁消毒', '垃圾清运'].map((t, i) => `
          <div class="r ok"><span>${i < 2 ? '✓' : '○'}</span><span>${t}</span><span class="st">${i < 2 ? '已完成' : '待完成'}</span></div>`).join('')}
      </div>
      <div class="dsec">服务照片（留证率 ≥95%）</div>
      <div class="photo-grid">
        <div class="photo filled"><span class="ic">🖼</span>厨房_前</div>
        <div class="photo filled"><span class="ic">🖼</span>厨房_后</div>
        <div class="photo"><span class="ic">＋</span>拍照</div>
      </div>
      ${notice('照片仅与工单绑定，禁止用于其他用途；上传后老人与家属可查看。', 'neutral', '🔒')}`,
    footer: `<button class="btn" onclick="toast('已向调度报备')">报备</button>
      <button class="btn primary" onclick="workerCheckout('${id}')">签退完成</button>`
  });
}

function workerCheckout(id) {
  modal({
    scope: 'phone', size: 'sm', title: '确认签退？', sub: '签退后工单进入完成状态，账单将于次日 01:00 生成',
    body: `
      <div class="kv"><span class="k">签到时间</span><span class="v">13:59</span></div>
      <div class="kv"><span class="k">当前时间</span><span class="v">15:02</span></div>
      <div class="kv"><span class="k">服务时长</span><span class="v">63 分钟</span></div>
      <div class="kv"><span class="k">服务照片</span><span class="v">2 张</span></div>
      ${notice('服务时长与订单约定偏差超过 15 分钟，将触发回访核查。', 'warn', '⚠')}`,
    footer: `<button class="btn ghost" onclick="closeModal()">继续服务</button>
      <button class="btn primary" onclick="closeModal();workerDone()">确认签退</button>`
  });
}

function workerDone() {
  modal({
    scope: 'phone', size: 'sm', title: '签退成功',
    body: `<div style="text-align:center;padding:16px 0">
      <div style="width:56px;height:56px;border-radius:50%;background:var(--green-l);color:var(--green);display:grid;place-items:center;font-size:24px;margin:0 auto 12px">✓</div>
      <div class="b" style="font-size:16px">本次服务已完成</div>
      <div class="tiny muted" style="margin-top:8px">工单已推送老人评价 · 补贴与自费将在 T+1 日自动结算</div>
    </div>
    <div class="kv"><span class="k">本月完成</span><span class="v">38 单</span></div>
    <div class="kv"><span class="k">准时率</span><span class="v">96.1%</span></div>
    <div class="kv"><span class="k">平均评价</span><span class="v">4.9 分</span></div>`,
    footer: `<button class="btn primary block" onclick="closeModal();renderMobile()">完成</button>`
  });
}

function workerReceipt(id) {
  modal({
    scope: 'phone', size: 'md', title: '服务凭证', sub: '签到签退、照片、评价构成完整证据链',
    body: `<div class="kv"><span class="k">工单号</span><span class="v">${id}</span></div>
      <div class="kv"><span class="k">服务对象</span><span class="v">王秀英</span></div>
      <div class="kv"><span class="k">服务时长</span><span class="v">63 分钟</span></div>
      <div class="kv"><span class="k">签到定位</span><span class="v">幸福里 3 号楼（偏差 12m）</span></div>
      <div class="dsec">服务照片</div>
      <div class="photo-grid"><div class="photo filled">居室_前</div><div class="photo filled">居室_后</div><div class="photo filled">门牌</div></div>
      <div class="dsec">评价</div>
      <div style="display:flex;align-items:center;gap:10px"><b style="color:#f59e0b;font-size:20px">★★★★★</b><span class="tiny muted">准时到达、态度亲切</span></div>`,
    footer: `<button class="btn primary block" onclick="closeModal()">关闭</button>`
  });
}

function workerMePage() {
  return `
    <div class="wk-head"><h2>我的</h2><p>王阿姨 · 康乐家政 · 养老护理员四级</p></div>
    <div class="now-card" style="background:#fff">
      <div class="row" style="gap:12px">
        <span class="av" style="width:52px;height:52px;border-radius:50%;background:#e7f7f1;color:#0f766e;display:grid;place-items:center;font-size:20px;font-weight:800">王</span>
        <div style="flex:1"><div class="b" style="font-size:15px">王阿姨　${pill('在岗', 'green')}</div>
        <div class="tiny muted" style="margin-top:4px">证书有效期至 2028-05-20</div></div>
      </div>
      <div class="grid3" style="margin-top:14px;gap:8px">
        <div style="text-align:center"><div class="b" style="font-size:18px">38</div><div class="tiny faint">本月完成</div></div>
        <div style="text-align:center"><div class="b" style="font-size:18px;color:var(--green)">96.1%</div><div class="tiny faint">准时率</div></div>
        <div style="text-align:center"><div class="b" style="font-size:18px;color:#f59e0b">4.9</div><div class="tiny faint">平均评分</div></div>
      </div>
    </div>
    <div class="sec-h"><h3>我的服务</h3></div>
    <div class="m-list">
      ${[
        ['我的证书', '养老护理员四级 · 健康证有效', 'workerCert()'],
        ['结算记录', '本月已结算 ¥4,280.00', 'workerSettle()'],
        ['排班与请假', '本周 5 天 · 周三休息', 'workerSchedule()'],
        ['服务规范', '签到签退、照片留痕、隐私要求', 'elderHelp()'],
        ['培训中心', '适老化沟通 · 压疮护理', 'toast(\'培训课程已加载\')']
      ].map(([t, s, fn]) => `
        <div class="m-item" onclick="${fn}" style="cursor:pointer;display:flex;justify-content:space-between;align-items:center;padding:13px">
          <div><div class="b" style="font-size:13.5px">${t}</div><div class="tiny faint" style="margin-top:2px">${s}</div></div>
          <span class="faint">›</span>
        </div>`).join('')}
    </div>
    ${notice('护理员仅能读写本人名下工单，看不到费用明细，避免价格争议影响履约。', 'neutral', '🔒')}`;
}

function workerCert() {
  modal({
    scope: 'phone', size: 'sm', title: '我的证书',
    body: `<div class="list-check">
      <div class="r ok"><span>✓</span><span>养老护理员四级</span><span class="st">至 2028-05</span></div>
      <div class="r ok"><span>✓</span><span>健康证</span><span class="st">至 2027-03</span></div>
      <div class="r ok"><span>✓</span><span>急救培训合格证</span><span class="st">至 2027-09</span></div>
    </div>${notice('证书到期前 60 天系统提醒，过期将暂停接单。', 'warn', '⚠')}`,
    footer: `<button class="btn primary block" onclick="closeModal()">关闭</button>`
  });
}

function workerSettle() {
  modal({
    scope: 'phone', size: 'sm', title: '结算记录',
    body: `<div class="total-box" style="margin-top:0">
      <div class="line"><span>工单服务费</span><span>¥4,820.00</span></div>
      <div class="line"><span>质量扣款</span><span style="color:var(--red)">-¥120.00</span></div>
      <div class="line"><span>奖励（全勤）</span><span style="color:var(--green)">+¥180.00</span></div>
      <div class="line big"><span>本月应发</span><span>¥4,880.00</span></div>
    </div>
    <div class="kv"><span class="k">结算周期</span><span class="v">每月 10 日</span></div>
    <div class="kv"><span class="k">发放状态</span><span class="v">已发放</span></div>`,
    footer: `<button class="btn primary block" onclick="closeModal()">关闭</button>`
  });
}

function workerSchedule() {
  modal({
    scope: 'phone', size: 'md', title: '排班与请假',
    body: `<div class="m-list">
      ${[['周一', '3 单', '已排'], ['周二', '2 单', '已排'], ['周三', '休息', '休'], ['周四', '3 单', '已排'], ['周五', '2 单', '已排']]
        .map(([d, n, s]) => `<div class="m-item" style="display:flex;justify-content:space-between;align-items:center">
          <div><div class="b">${d}</div><div class="tiny faint">${n}</div></div>${pill(s, s === '休' ? 'slate' : 'green')}
        </div>`).join('')}
    </div>`,
    footer: `<button class="btn" onclick="closeModal();toast('请假申请已提交至服务商')">申请请假</button>
      <button class="btn primary" onclick="closeModal()">关闭</button>`
  });
}
