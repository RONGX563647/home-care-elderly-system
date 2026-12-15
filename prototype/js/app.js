/* ============================================================
   应用入口：角色切换、功能清单、说明、重置
   ============================================================ */
function switchRole(role) {
  M.role = role;
  endRole();
  document.body.dataset.role = role;
  $$('#roleTabs button').forEach(b => b.classList.toggle('on', b.dataset.role === role));
  $('#view-mobile').classList.toggle('active', role !== 'admin');
  $('#view-admin').classList.toggle('active', role === 'admin');
  if (role === 'admin') renderAdmin();
  else renderMobile();
}

/* 供顶栏按钮调用（角色切换后保持页面） */
function endRole() {
  // 关闭移动端内嵌弹层
  const pl = $('#phoneLayer');
  if (pl) { pl.innerHTML = ''; pl.classList.remove('show'); }
}

/* ---------------- 功能清单 ---------------- */
// [编号, 名称, 主要角色, 端, 状态, 状态色]
// 状态口径与报告表 9-1 对齐：完成 / 界面原型 / 部分实现 / 未实现
const FR_LIST = [
  ['FR-01', '老人建档', '网格员 / 老人', '手机端 · 管理端', '完成'],
  ['FR-02', '家属与住址管理', '网格员 / 家属', '手机端 · 管理端', '完成'],
  ['FR-03', '能力评估', '评估员', '管理端 · 手机端', '完成'],
  ['FR-04', '补贴资格申请', '民政 / 网格员', '管理端 · 手机端', '完成'],
  ['FR-05', '服务预约', '老人 / 家属 / 调度员', '老人端 · 家属端 · 管理端', '完成'],
  ['FR-06', '服务商匹配与派单', '调度员', '管理端', '完成'],
  ['FR-07', '接单与签到签退', '护理员', '护理员端', '完成'],
  ['FR-08', '服务评价与回访', '老人 / 家属 / 监管员', '老人端 · 管理端', '完成'],
  ['FR-09', '账单生成与支付', '老人 / 家属 / 调度员', '老人端 · 家属端 · 管理端', '完成'],
  ['FR-10', '补贴结算', '民政', '管理端', '完成'],
  ['FR-11', '紧急呼叫响应', '调度员 / 家属 / 网格员', '老人端 · 管理端', '完成'],
  ['FR-12', '设备接入与预警', '运维 / 调度员', '管理端 · 手机端', '界面原型'],
  ['FR-13', '投诉受理', '监管员', '管理端', '完成'],
  ['FR-14', '服务商信用评价', '民政 / 调度员', '管理端', '完成'],
  ['FR-15', '运营报表', '民政 / 街道', '管理端', '完成'],
  ['FR-16', '权限与审计', '系统管理员', '管理端', '完成']
];
const FR_STATUS_CLS = { '完成': 'green', '界面原型': 'blue', '部分实现': 'amber', '未实现': 'slate' };

function openFeatureMap() {
  modal({
    scope: 'global', size: 'xl', title: '功能清单与到达路径', sub: '16 项功能需求 × 10 个用例 × 4 个端 · 点击任一功能直达对应页面',
    body: `
      ${notice('本原型按报告第 4 章的功能域与第 9 章的实现状态组织；所有页面与弹窗均可交互（数据为演示数据，存于浏览器本地）。', 'info', 'ⓘ')}
      <div class="dsec">功能需求（FR）</div>
      <div style="overflow-x:auto">
        <table class="tbl fr-tbl">
          <thead><tr><th>编号</th><th>功能</th><th>主要角色</th><th>端</th><th>状态</th><th class="act">直达</th></tr></thead>
          <tbody>
            ${FR_LIST.map(([id, name, role, end, st], i) => `
              <tr>
                <td class="tiny muted">${id}</td>
                <td class="name">${name}</td>
                <td class="tiny">${role}</td>
                <td class="tiny faint">${end}</td>
                <td>${pill(st, FR_STATUS_CLS[st] || 'green')}</td>
                <td class="act"><button onclick="gotoFeature(${i})">打开</button></td>
              </tr>`).join('')}
          </tbody>
        </table>
      </div>

      <div class="dsec">用例（UC）覆盖</div>
      <div class="grid3" style="gap:8px">
        ${[
          ['UC-01', '建档与能力评估'], ['UC-02', '服务预约'], ['UC-03', '派单调度'],
          ['UC-04', '上门签到签退'], ['UC-05', '账单支付'], ['UC-06', '补贴审核'],
          ['UC-07', '紧急呼叫处置'], ['UC-08', '投诉与回访'], ['UC-09', '服务商与人员维护'],
          ['UC-10', '运营报表']
        ].map(([id, n]) => `<div class="pick" style="padding:8px 10px"><div class="c"><b class="tiny">${id}</b><span style="margin-top:2px">${n}</span></div></div>`).join('')}
      </div>
    `,
    footer: `<button class="btn primary" onclick="closeModal()">关闭</button>`
  });
}

function gotoFeature(i) {
  closeModal();
  const target = [
    ['grid', 'elders'],   // FR-01
    ['grid', 'elders'],   // FR-02
    ['assessor', 'elders'], // FR-03
    ['supervisor', 'elders'], // FR-04
    ['elder', 'home'],    // FR-05
    ['dispatcher', 'orders'], // FR-06
    ['worker', 'tasks'],  // FR-07
    ['elder', 'orders'],  // FR-08
    ['family', 'home'],   // FR-09
    ['supervisor', 'settle'], // FR-10
    ['elder', 'home'],    // FR-11
    ['dispatcher', 'alerts'], // FR-12
    ['supervisor', 'complaints'], // FR-13
    ['supervisor', 'resources'], // FR-14
    ['supervisor', 'reports'], // FR-15
    ['sysadmin', 'audit'] // FR-16
  ][i];
  if (!target) return;
  const [role, page] = target;
  if (role === 'elder' || role === 'family' || role === 'worker') {
    switchRole(role);
  } else {
    switchRole('admin');
    A.role = role;
    A.page = page;
    renderAdmin();
  }
}

/* ---------------- 使用说明 ---------------- */
function openGuide() {
  modal({
    scope: 'global', size: 'lg', title: '原型使用说明', sub: '本原型用于验证交互流程与信息布局，视觉细节可在 UI 设计阶段细化',
    body: `
      ${notice('四个端在顶部切换：老人端 / 家属端 / 护理员端为手机界面，管理端为 Web 工作台。管理端右上角可切换 5 种角色，体验权限差异。', 'info', 'ⓘ')}
      <div class="dsec">典型体验路径</div>
      <div class="list-check">
        <div class="r ok"><span>1</span><span>老人端：点「助餐」完成预约 → 查看取单码 → 在「工单」中催单 / 查详情</span><span class="st">FR-05</span></div>
        <div class="r ok"><span>2</span><span>老人端：点红色 SOS → 3 秒倒计时 → 调度员接听 → 联动家属与网格员</span><span class="st">FR-11</span></div>
        <div class="r ok"><span>3</span><span>家属端：关闭长者模式后再代下单 → 出现授权拦截 → 重新授权</span><span class="st">FR-02</span></div>
        <div class="r ok"><span>4</span><span>护理员端：接单 → 扫码签到（可触发定位漂移）→ 服务留痕 → 签退</span><span class="st">FR-07</span></div>
        <div class="r ok"><span>5</span><span>管理端：待派单 → 派单（四维排序）→ 改派 / 催单 → 工单轨迹</span><span class="st">FR-06</span></div>
        <div class="r ok"><span>6</span><span>管理端：告警中心 → 处置（含转接 120）→ 模拟终端上报</span><span class="st">UC-07</span></div>
        <div class="r ok"><span>7</span><span>管理端：结算对账 → 差异挂起 → 逐笔勾稽 → 生成拨付单</span><span class="st">FR-10</span></div>
        <div class="r ok"><span>8</span><span>管理端：切换到「网格员」角色 → 菜单出现「无权限」锁定项</span><span class="st">FR-16</span></div>
      </div>
      <div class="dsec">设计约定</div>
      <div class="grid2">
        <div class="notice neutral">金额均以「分」为单位整数运算，界面按元展示；账单生成后不可改，只可冲正。</div>
        <div class="notice neutral">工单状态机：待派单 → 已派单 → 已接单 → 服务中 → 已完成 → 已结算；取消为终止态。</div>
        <div class="notice neutral">所有弹窗均为真实交互，提交后会写入演示数据并刷新列表。</div>
        <div class="notice neutral">演示数据保存在浏览器 localStorage，「重置演示」可恢复初始状态。</div>
      </div>
    `,
    footer: `<button class="btn" onclick="closeModal()">知道了</button>
      <button class="btn primary" onclick="closeModal();openFeatureMap()">查看功能清单</button>`
  });
}

function resetDemo() {
  modal({
    scope: 'global', size: 'sm', title: '重置演示数据？', sub: '将清空本地演示记录并恢复初始数据',
    body: notice('已提交的预约、派单、告警处置等演示数据将被清除。', 'warn', '⚠'),
    footer: `<button class="btn ghost" onclick="closeModal()">取消</button>
      <button class="btn danger" onclick="doReset()">确认重置</button>`
  });
}

function doReset() {
  YL.reset();
  location.reload();
}

/* ---------------- 初始化 ---------------- */
function initApp() {
  $$('#roleTabs button').forEach(b => {
    b.addEventListener('click', () => switchRole(b.dataset.role));
  });
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape') closeModal();
  });
  switchRole('elder');
}

document.addEventListener('DOMContentLoaded', initApp);
