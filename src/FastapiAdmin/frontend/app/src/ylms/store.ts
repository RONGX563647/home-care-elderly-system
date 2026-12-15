/**
 * 居家养老 · 移动端（H5）示范数据仓库
 *
 * 与 Web 管理端 `frontend/web/src/views/ylms/shared/store.ts`、原型 `prototype/js/mobile.js`
 * 共用同一套种子数据与业务口径：
 * - 金额按「元」展示、按「分」取整；补贴受单项封顶（cap）与老人月额度（subsidyAmt）双重约束
 * - 状态变更写入工单轨迹，刷新后保留（uni storage），便于演示完整闭环
 * - 移动端仅演示三个角色：老人端 / 家属端 / 护理员端，角色在「我的」中切换
 */
import type { AlertItem, Elder, Order, OrderTrace, ServiceItem, YlmsState } from './seed'
import { reactive, ref } from 'vue'
import { ACCESS_TOKEN_KEY } from '@/constants'
import { Storage } from '@/utils/storage'
import { seed } from './seed'

const STORAGE_KEY = 'ylms_h5_state_v2'
const PREFS_KEY = 'ylms_h5_prefs_v1'

export type MobileRole = 'elder' | 'family' | 'worker'

export const ROLE_OPTIONS: { value: MobileRole, label: string, desc: string, who: string }[] = [
  { value: 'elder', label: '老人端', desc: '一键呼叫 · 服务预约 · 补贴查询', who: '王秀英 · 82 岁' },
  { value: 'family', label: '家属端', desc: '长者模式 · 代办下单 · 代付账单', who: '王小军 · 长子' },
  { value: 'worker', label: '护理员端', desc: '接单签到 · 服务留痕 · 签退', who: '王阿姨 · 康乐家政' },
]

export interface MobilePrefs {
  role: MobileRole
  /** 老人端当前登录老人 */
  elderId: string
  /** 家属端当前照护对象 */
  familyElderId: string
  bigMode: boolean
  voice: boolean
  familyMode: boolean
  quota: number
  familyAuth: string[]
  workerTab: 'todo' | 'doing' | 'done'
  /** 演示账单是否已支付 */
  billPaid: boolean
}

const defaultPrefs: MobilePrefs = {
  role: 'elder',
  elderId: '310113000001',
  familyElderId: '310113000001',
  bigMode: true,
  voice: true,
  familyMode: true,
  quota: 500,
  familyAuth: ['代办下单', '代为支付', '查看服务进度', '接收告警通知'],
  workerTab: 'todo',
  billPaid: false,
}

function clone<T>(value: T): T {
  return JSON.parse(JSON.stringify(value)) as T
}

function loadState(): YlmsState {
  const base = clone(seed)
  try {
    const raw = uni.getStorageSync(STORAGE_KEY)
    if (!raw)
      return base
    const saved = typeof raw === 'string' ? JSON.parse(raw) : raw
    return { ...base, ...saved }
  }
  catch {
    return base
  }
}

function loadPrefs(): MobilePrefs {
  try {
    const raw = uni.getStorageSync(PREFS_KEY)
    if (!raw)
      return { ...defaultPrefs }
    const saved = typeof raw === 'string' ? JSON.parse(raw) : raw
    return { ...defaultPrefs, ...saved }
  }
  catch {
    return { ...defaultPrefs }
  }
}

export const ylms = reactive<YlmsState>(loadState())
export const mobile = reactive<MobilePrefs>(loadPrefs())

/** 当前数据来源：seed=本地演示数据；remote=已成功从后端水合 */
export const dataSource = ref<'seed' | 'remote'>('seed')

let prefsTimer: ReturnType<typeof setTimeout> | undefined

/** 持久化：数据与角色偏好分两个 key，避免角色切换污染业务数据 */
export function persist() {
  clearTimeout(prefsTimer)
  prefsTimer = setTimeout(() => {
    try {
      uni.setStorageSync(STORAGE_KEY, JSON.stringify(ylms))
      uni.setStorageSync(PREFS_KEY, JSON.stringify(mobile))
    }
    catch {
      /* 忽略隐私模式写入异常 */
    }
  }, 80)
}

export function resetDemoData() {
  Object.assign(ylms, clone(seed))
  Object.assign(mobile, clone(defaultPrefs))
  dataSource.value = 'seed'
  try {
    uni.removeStorageSync(STORAGE_KEY)
    uni.removeStorageSync(PREFS_KEY)
  }
  catch {
    /* noop */
  }
}

// ──────── 后端数据水合 ────────

/** 水合进行中的 Promise（并发调用共享同一次请求，避免重复拉取） */
let hydrateTask: Promise<boolean> | undefined

/**
 * 从后端水合演示数据。
 *
 * - 只在有登录 token 时尝试：无 token 时 http 层会判定「未登录」并跳登录页，
 *   演示端必须能纯离线运行，所以这里直接跳过。
 * - 任何失败都不抛出、不清空本地数据，保持 `dataSource = 'seed'`。
 * - 页面无需 await；数据写回 `ylms` 后视图自动刷新。
 */
export function hydrate(): Promise<boolean> {
  if (hydrateTask)
    return hydrateTask

  let token: string | null = null
  try {
    token = Storage.get<string>(ACCESS_TOKEN_KEY) || null
  }
  catch {
    token = null
  }
  if (!token)
    return Promise.resolve(false)

  hydrateTask = import('./api')
    .then(mod => mod.hydrateMobileData())
    .then((ok) => {
      dataSource.value = ok ? 'remote' : 'seed'
      return ok
    })
    .catch(() => {
      dataSource.value = 'seed'
      return false
    })
    .finally(() => {
      hydrateTask = undefined
    })
  return hydrateTask
}

// ──────── 通用格式化 ────────

export function money(n?: number) {
  return `¥${Number(n ?? 0).toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
}

export const money0 = (n?: number) => `¥${Number(n ?? 0).toLocaleString('zh-CN')}`

export const ABILITY = ['自理', '轻度失能', '中度失能', '重度失能']

export const abilityText = (n: number) => ABILITY[n] ?? '未评估'

export const ABILITY_TONE = ['success', 'primary', 'warning', 'danger']
export const abilityTone = (n: number) => ABILITY_TONE[n] ?? 'info'

export const elderOf = (id: string) => ylms.elders.find(e => e.id === id)
export const itemOf = (id: string) => ylms.items.find(i => i.id === id)
export const providerOf = (id: string) => ylms.providers.find(p => p.id === id)
export const orderOf = (id: string) => ylms.orders.find(o => o.id === id)

export const elderName = (id: string) => elderOf(id)?.name ?? '—'
export const itemName = (id: string) => itemOf(id)?.name ?? '—'
export const providerName = (id: string) => providerOf(id)?.name ?? '—'

/** 当前登录老人（老人端） */
export const currentElder = (): Elder => elderOf(mobile.elderId) ?? ylms.elders[0]!

/** 家属当前照护对象 */
export const familyElder = (): Elder => elderOf(mobile.familyElderId) ?? ylms.elders[0]!

// ──────── 计费规则（FR-09，与管理端同口径） ────────

export interface Bill {
  total: number
  subsidy: number
  self: number
  rate: number
}

export function calcBill(itemId: string, elderId: string): Bill {
  const it = itemOf(itemId)
  const el = elderOf(elderId)
  if (!it || !el)
    return { total: 0, subsidy: 0, self: 0, rate: 0 }
  const total = it.price
  let rate = it.subRate
  if (!el.subsidy || el.subsidy === '无')
    rate = 0
  // 高龄津贴仅对基础服务按 50% 兜底，关怀类不额外下调
  if (el.subsidy === '高龄津贴' && it.cat !== '关怀')
    rate = Math.min(rate, 0.5)
  let subsidy = Math.round(total * rate * 100) / 100
  if (it.cap)
    subsidy = Math.min(subsidy, it.cap)
  subsidy = Math.min(subsidy, Math.max(0, el.subsidyAmt || 0))
  subsidy = Math.round(subsidy * 100) / 100
  return { total, subsidy, self: Math.round((total - subsidy) * 100) / 100, rate }
}

// ──────── 工单 ────────

export const ORDER_STATUS_TONE: Record<string, string> = {
  待派单: 'warning',
  已派单: 'primary',
  已接单: 'primary',
  服务中: 'success',
  已超时: 'danger',
  已完成: 'success',
  已结算: 'info',
  已取消: 'info',
}

export const orderTone = (status: string) => ORDER_STATUS_TONE[status] ?? 'info'

/** 演示时钟：种子基准日为 2026-12-14 14:12，全程用固定时钟，避免真实时间与演示数据相互矛盾 */
export function nowClock() {
  return ylms.now
}

export function addTrace(order: Order, name: string, desc: string, operator?: string) {
  const trace: OrderTrace = { name, time: nowClock(), desc, operator }
  order.trace.push(trace)
  persist()
}

export function makeOrderId() {
  let max = 0
  for (const o of ylms.orders) {
    const n = Number(o.id.slice(-4))
    if (!Number.isNaN(n))
      max = Math.max(max, n)
  }
  return `SO${ylms.today.replace(/-/g, '')}${String(max + 1).padStart(4, '0')}`
}

/** 老人名下工单（按创建顺序倒序展示） */
export function ordersOfElder(elderId: string) {
  return ylms.orders.filter(o => o.elderId === elderId)
}

/** 某位老人名下未支付的账单（以工单 pay 字段为唯一口径） */
export function unpaidOrdersOfElder(elderId: string): Order[] {
  return ylms.orders.filter(o => o.elderId === elderId && o.pay === '未付')
}

/** 某位老人名下是否存在未支付账单（未付单会拦截新预约，FR-05） */
export function hasUnpaidBill(elderId: string): boolean {
  return unpaidOrdersOfElder(elderId).length > 0
}

/** 某位老人未付账单合计：单数 + 自费金额 */
export function unpaidSummary(elderId: string) {
  const list = unpaidOrdersOfElder(elderId)
  return {
    count: list.length,
    self: Math.round(list.reduce((sum, o) => sum + o.self, 0) * 100) / 100,
  }
}

/** 订单计划日期（种子历史单无 planDate 时按 ylms.today 兜底，避免重复预约校验失效） */
export function orderPlanDate(order: Order): string {
  return order.planDate ?? ylms.today
}

/** 同老人 + 同项目 + 同日期 + 同时段是否已有未完成工单 */
export function findDuplicatePlan(elderId: string, itemId: string, planDate: string, plan: string) {
  return ylms.orders.find(o =>
    o.elderId === elderId
    && o.itemId === itemId
    && orderPlanDate(o) === planDate
    && o.plan === plan
    && !['已完成', '已结算', '已取消'].includes(o.status),
  )
}

/** 优先返回已完成的待结账单，否则返回任意一笔未付单 */
export function unpaidBillOrderOf(elderId: string): Order | undefined {
  const list = unpaidOrdersOfElder(elderId)
  return list.find(o => ['已完成', '已结算'].includes(o.status)) ?? list[0]
}

/** 结清某一笔账单（按工单落库，家属切换照护对象后不会付错人） */
export function markOrderPaid(order: Order) {
  order.pay = '已付'
  addTrace(order, '已支付', `移动端在线支付 ¥${order.self.toFixed(2)}`)
  persist()
}

/** 本月补贴余额：额度 − 已用（演示数据取 600/420，与原型一致） */
export const SUBSIDY_BALANCE = { total: 600, used: 420 }

// ──────── 紧急呼叫（SOS） ────────

/** 调度员接听本次 SOS 告警（倒计时结束后调用，只改这一条；重复调用不重复留痕） */
export function answerSosAlert(alertId: string) {
  const alert = ylms.alerts.find(a => a.id === alertId)
  if (!alert)
    return undefined
  if (alert.status === '已接听' || alert.status === '已关闭')
    return alert
  alert.status = '已接听'
  alert.elapsed = 30
  alert.resp = '调度员 张敏 · 30 秒内响应'
  alert.trace.push([nowClock(), '调度员 张敏 接听，联动家属、网格员与 120'])
  persist()
  return alert
}

/** 老人主动取消呼叫：只把本次告警标记为用户取消 */
export function cancelSosAlert(alertId: string) {
  const alert = ylms.alerts.find(a => a.id === alertId)
  if (!alert)
    return undefined
  if (alert.status === '已关闭')
    return alert
  alert.status = '已关闭'
  alert.result = '老人主动取消'
  alert.trace.push([nowClock(), '老人点击「取消呼叫」，本次呼叫终止'])
  persist()
  return alert
}

/** 关闭指定 SOS 告警（老人确认安全 / 用户取消，只影响本次告警） */
export function closeSosAlert(alertId: string, result: string) {
  const alert = ylms.alerts.find(a => a.id === alertId)
  if (!alert)
    return undefined
  if (alert.status === '已关闭')
    return alert
  alert.status = '已关闭'
  alert.result = result
  alert.trace.push([nowClock(), result])
  persist()
  return alert
}

/** 创建一个新的 SOS 告警（老人端打开呼叫弹层时调用） */
export function createSosAlert(elderId: string): AlertItem {
  const elder = elderOf(elderId)
  let seq = ylms.alerts.length + 1
  let id = `AL${ylms.today.replace(/-/g, '')}${String(seq).padStart(3, '0')}`
  while (ylms.alerts.some(a => a.id === id)) {
    seq += 1
    id = `AL${ylms.today.replace(/-/g, '')}${String(seq).padStart(3, '0')}`
  }
  const alert: AlertItem = {
    id,
    elderId,
    device: 'SOS 按钮',
    type: 'SOS 紧急呼叫',
    level: 1,
    time: nowClock(),
    elapsed: 0,
    status: '待响应',
    resp: '',
    result: '',
    addr: elder?.addr ?? '—',
    trace: [
      [nowClock(), '终端上报 SOS（SOS 按钮 DEV-0031）'],
      [nowClock(), '告警落库并推送调度端独立通道'],
    ],
  }
  ylms.alerts.unshift(alert)
  persist()
  return alert
}

// ──────── 服务项目 ────────

/** 首页「常用服务」六助入口（与 Excel 服务目录一致） */
export const HOME_SERVICES: { name: string, id: string, icon: string, price: string }[] = [
  { name: '助餐', id: 'IT-001', icon: '餐', price: '18 元起' },
  { name: '助浴', id: 'IT-002', icon: '浴', price: '120 元' },
  { name: '助洁', id: 'IT-003', icon: '洁', price: '60 元' },
  { name: '助医', id: 'IT-004', icon: '医', price: '90 元' },
  { name: '助行', id: 'IT-005', icon: '行', price: '50 元' },
  { name: '助急', id: 'IT-006', icon: '急', price: '免费' },
]

export const SERVICE_CATS: { title: string, cats: string[] }[] = [
  { title: '六助基础服务', cats: ['助餐', '助浴', '助洁', '助医', '助行', '助急'] },
  { title: '发展型服务', cats: ['护理', '关怀', '文娱'] },
]

export function itemsOfCats(cats: string[]): ServiceItem[] {
  return ylms.items.filter(i => cats.includes(i.cat))
}

/** 预约时段 */
export const TIME_SLOTS = ['14:00—15:00', '15:00—16:00', '16:00—17:00', '18:00—19:00']

/** 移动端日期标签（今天是 2026-12-14，明天 12-15，后天 12-16） */
export function dateLabel(offset: number) {
  const d = new Date(`${ylms.today}T00:00:00`)
  d.setDate(d.getDate() + offset)
  const md = `${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
  if (offset === 0)
    return `今天 ${md}`
  if (offset === 1)
    return `明天 ${md}`
  return `后天 ${md}`
}

/** 偏移天数对应的日期（YYYY-MM-DD），用于落库 planDate */
export function dateIso(offset: number) {
  const d = new Date(`${ylms.today}T00:00:00`)
  d.setDate(d.getDate() + offset)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

/** 计划时间展示：有 planDate 时带日期，否则沿用原 plan 文本 */
export function planText(order?: Order | null) {
  if (!order)
    return '—'
  if (order.planDate) {
    const md = order.planDate.slice(5)
    const prefix = order.planDate === ylms.today ? '今天' : md
    return `${prefix} ${order.plan}`
  }
  return order.plan
}

// ──────── 角色与 Tabbar ────────

export interface MobileTab {
  name: string
  path: string
  title: string
  icon: string
}

export const ROLE_TABS: Record<MobileRole, MobileTab[]> = {
  elder: [
    { name: 'home', path: '/pages/index/index', title: '首页', icon: 'home' },
    { name: 'orders', path: '/pages/work/index', title: '工单', icon: 'list' },
    { name: 'subsidy', path: '/pages/subsidy/index', title: '补贴', icon: 'stamp' },
    { name: 'mine', path: '/pages/mine/index', title: '我的', icon: 'user' },
  ],
  family: [
    { name: 'home', path: '/pages/index/index', title: '首页', icon: 'home' },
    { name: 'elder', path: '/pages/work/index', title: '家人', icon: 'heart' },
    { name: 'msg', path: '/pages/subsidy/index', title: '消息', icon: 'message' },
    { name: 'mine', path: '/pages/mine/index', title: '我的', icon: 'user' },
  ],
  worker: [
    { name: 'tasks', path: '/pages/index/index', title: '今日任务', icon: 'list' },
    { name: 'scan', path: '/pages/work/index', title: '扫码', icon: 'scan' },
    { name: 'mine', path: '/pages/mine/index', title: '我的', icon: 'user' },
  ],
}

export function roleTabs(role: MobileRole) {
  return ROLE_TABS[role]
}

export function setRole(role: MobileRole) {
  mobile.role = role
  persist()
}

// ──────── 护理员任务 ────────

export interface WorkerTask {
  order: Order
  title: string
  time: string
  addr: string
  extra: string
  tab: 'todo' | 'doing' | 'done'
  urgent: boolean
  remark: string
}

const WORKER_ORDER_IDS = [
  'SO20261214000028',
  'SO20261214000031',
  'SO20261214000036',
  'SO20261213000012',
]

function taskTab(status: string): WorkerTask['tab'] {
  if (status === '已完成' || status === '已结算')
    return 'done'
  if (status === '已接单' || status === '服务中')
    return 'doing'
  return 'todo'
}

export function workerTasks(): WorkerTask[] {
  const list: WorkerTask[] = []
  for (const id of WORKER_ORDER_IDS) {
    const order = orderOf(id)
    if (!order)
      continue
    // 护理员已退回调度池的工单不再出现在任务列表
    if (order.remark?.startsWith('已退回'))
      continue
    const tab = taskTab(order.status)
    const it = itemOf(order.itemId)
    let extra = ''
    if (tab === 'todo')
      extra = order.status === '已超时' ? `已超时 ${order.late ?? 12} 分钟` : '待接单'
    else if (tab === 'doing')
      extra = order.status === '服务中' ? '服务中' : '待签到'
    else
      extra = `已完成${order.rate ? ` · 评价 ${order.rate} 星` : ''}`
    list.push({
      order,
      title: `${it?.cat ?? ''} · ${elderName(order.elderId)}`,
      time: planText(order),
      addr: order.addr,
      extra,
      tab,
      urgent: order.status === '已超时',
      remark: order.elderId === '310113000001' ? '行动不便，请协助开门' : '母亲耳背，门铃后请多等一会儿',
    })
  }
  return list
}

/** 护理员当前可签到的工单（扫码入口未指定工单时的兜底） */
export function workerActiveOrder(): Order | undefined {
  const doing = workerTasks().filter(t => t.tab === 'doing')
  return doing.find(t => CHECKIN_ALLOWED.includes(t.order.status))?.order
    ?? doing.find(t => t.order.status === '服务中')?.order
    ?? doing[0]?.order
}

/** 护理员端按 id 取工单（工单必须属于本人任务列表，避免越权读写） */
export function workerOrder(id: string): Order | undefined {
  return workerTasks().find(t => t.order.id === id)?.order
}

/** 服务凭证：取展示用完成信息（签到时间/时长/照片/评分） */
export function receiptOrder(id: string): Order | undefined {
  return orderOf(id)
}

/** 允许进入「服务中」的前置状态（已接单 / 已超时） */
export const CHECKIN_ALLOWED: string[] = ['已接单', '已超时']

/**
 * 签到：把工单推进到「服务中」，并写入签到轨迹
 *
 * - 仅允许「已接单 / 已超时」进入「服务中」，其余状态返回 false 由 UI 提示
 * - 记录真实签到时间 checkinAt，供签退时计算时长
 * - detour 时额外落异常签到痕迹，进入调度复核
 * - late（迟到超 15 分钟）时在轨迹中标注，供准时率与回访核查使用
 */
export function markCheckedIn(
  order: Order,
  distance: number,
  detour?: { reason: string, text?: string },
  late = false,
): boolean {
  if (!CHECKIN_ALLOWED.includes(order.status))
    return false
  const at = nowClock()
  order.status = '服务中'
  order.checkinAt = at
  if (detour) {
    const text = `异常签到 · 原因：${detour.reason} · 距门牌 ${distance} 米，待调度复核`
    order.detour = { reason: detour.reason, distance, text }
    addTrace(order, '异常签到', `${text}${detour.text ? ` · 说明：${detour.text}` : ''}`, '王阿姨')
  }
  else {
    addTrace(order, '扫码签到', `距门牌 ${distance} 米，签到成功${late ? '（迟到超 15 分钟，纳入准时率）' : ''}`, '王阿姨')
  }
  persist()
  return true
}

/** 接单：把工单推进到「已接单」 */
export function markAccepted(order: Order) {
  order.status = '已接单'
  addTrace(order, '已接单', '护理员王阿姨接单，30 分钟内到达', '王阿姨')
  persist()
}

/** 服务时长：有签到时间时按真实分钟差计算（至少 1 分钟），否则保留演示兜底 63 分钟 */
export const SERVICE_FALLBACK_MINUTES = 63

function minutesOf(clock: string) {
  const [h, m] = clock.split(':').map(Number)
  return (h ?? 0) * 60 + (m ?? 0)
}

function clockOf(total: number) {
  const t = ((total % 1440) + 1440) % 1440
  return `${String(Math.floor(t / 60)).padStart(2, '0')}:${String(t % 60).padStart(2, '0')}`
}

/**
 * 服务时长：取「签到 → 签退」的真实分钟差；演示时钟固定，
 * 已签到但尚未签退时按项目标准时长兜底展示预期耗时。
 */
export function serviceMinutes(order?: Order | null): number {
  if (!order?.checkinAt)
    return SERVICE_FALLBACK_MINUTES
  const end = order.checkoutAt ?? nowClock()
  return Math.max(1, minutesOf(end) - minutesOf(order.checkinAt))
}

/** 尚未签退时的预计签退时间：签到时间 + 项目标准时长（演示时钟固定，不用真实等待） */
export function expectedCheckoutAt(order?: Order | null): string {
  const standard = itemOf(order?.itemId ?? '')?.dur ?? SERVICE_FALLBACK_MINUTES
  if (!order?.checkinAt)
    return clockOf(minutesOf(nowClock()) + standard)
  return clockOf(minutesOf(order.checkinAt) + standard)
}

/**
 * 签退：工单完成，推送老人评价
 *
 * 时长取「签到 → 签退」的真实分钟差；演示时钟是固定的，真实耗时常为 1 分钟，
 * 不足服务项目标准时长时按标准时长推进演示时钟（并同步写回 ylms.now），
 * 保证「签到/签退时间、服务时长、账单标准时长」三者一致。
 */
export function markCheckedOut(order: Order, minutes?: number) {
  const standard = itemOf(order.itemId)?.dur ?? SERVICE_FALLBACK_MINUTES
  const realElapsed = order.checkinAt
    ? Math.max(1, minutesOf(nowClock()) - minutesOf(order.checkinAt))
    : standard
  const used = minutes ?? Math.max(realElapsed, standard)
  const at = order.checkinAt && used > realElapsed
    ? clockOf(minutesOf(order.checkinAt) + used)
    : nowClock()
  if (used > realElapsed)
    ylms.now = at
  order.status = '已完成'
  order.checkoutAt = at
  addTrace(order, '已完成', `签退，服务 ${used} 分钟，上传照片 2 张`, '王阿姨')
  persist()
  return used
}

// ──────── 打卡定位校验 ────────

/** 时间校验：只把「迟到超过 15 分钟」计为异常（触发回访核查）；提前到达仍算准时 */
const TIME_TOLERANCE_MINUTES = 15

export interface ScanCheck {
  orderId: string
  distance: number
  detour: boolean
  timeCheck: string
  timeState: string
  timeLate: boolean
}

export function makeScanCheck(orderId: string, detour = false): ScanCheck {
  const distance = detour ? 286 : 12
  const order = orderOf(orderId)
  const planStart = order?.plan?.match(/\d{2}:\d{2}/)?.[0] ?? ''
  const now = nowClock()
  const diff = planStart ? minutesOf(now) - minutesOf(planStart) : 0
  // 「已超时」工单即便当前偏差在容忍度内，也按超时口径展示，与任务卡一致
  const late = diff > TIME_TOLERANCE_MINUTES || order?.status === '已超时'
  return {
    orderId,
    distance,
    detour: distance > 100,
    timeCheck: `${planStart ? `计划 ${planStart}` : '无计划时间'}，当前 ${now}`,
    timeState: late ? '超时' : diff < -TIME_TOLERANCE_MINUTES ? '提前' : '准时',
    timeLate: late,
  }
}
