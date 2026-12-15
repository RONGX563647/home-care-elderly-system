/**
 * 后端 DTO → 移动端演示数据模型 的纯映射层
 *
 * 职责边界：
 * - 本文件顶部的映射函数一律是**纯函数**：输入后端 snake_case DTO，输出 `./seed.ts`
 *   里的界面模型，不做请求、不读写全局状态，便于用 Node 直接跑断言。
 * - 末尾的 `hydrateMobileData()` 才负责并发拉取并把结果写回 `ylms` 响应式仓库；
 *   它通过**动态导入**拿到 store 与 API 模块，因此本文件自身可以在 Node 下被导入
 *   （`node --experimental-strip-types`，无需 vite 别名解析）。
 *
 * 单位口径：后端金额为「分」，`seed.ts` 内部为「元」。换算只发生在本文件
 * （`fenToYuan`），业务函数（calcBill / money / 累计）继续沿用「元」。
 */
import type { AlertItem, Caregiver, Elder, Order, OrderStatus, Provider, ServiceItem, Subsidy } from './seed'
import type {
  AddressDto,
  AlertDto,
  AssessmentDto,
  BillDto,
  CaregiverDto,
  CommunityDto,
  DeviceDto,
  ElderDto,
  FamilyDto,
  OrderDto,
  ProviderDto,
  ServiceItemDto,
  SubsidyDto,
} from '@/api/module_eldercare/types'

/* ==================== 通用换算 ==================== */

/** 分 → 元，保留 2 位小数（只在映射边界调用一次） */
export function fenToYuan(fen?: number | null): number {
  return round2(Number(fen ?? 0) / 100)
}

/** 保留 2 位小数，规避浮点尾差 */
export function round2(value: number): number {
  return Math.round(value * 100) / 100
}

/** 取日期部分：`2025-12-01 08:00:00` → `2025-12-01` */
export function dateOf(value?: string | null): string {
  return (value ?? '').slice(0, 10)
}

/** 取时间部分：`2025-12-01 08:00:00` → `08:00` */
export function clockOf(value?: string | null): string {
  return (value ?? '').slice(11, 16)
}

/** 按出生日期与基准日计算年龄（纯函数，基准日显式传入，便于测试） */
export function ageOf(birth?: string | null, today?: string | null): number {
  const b = dateOf(birth)
  const t = dateOf(today)
  if (!b || !t)
    return 0
  const [by, bm, bd] = b.split('-').map(Number)
  const [ty, tm, td] = t.split('-').map(Number)
  let age = ty - by
  if (tm < bm || (tm === bm && td < bd))
    age -= 1
  return Math.max(0, age)
}

/** `HH:mm` 加分钟，跨零点回绕 */
export function addMinutes(clock: string, minutes: number): string {
  const [h, m] = clock.split(':').map(Number)
  const total = (((h * 60 + m + minutes) % 1440) + 1440) % 1440
  return `${String(Math.floor(total / 60)).padStart(2, '0')}:${String(total % 60).padStart(2, '0')}`
}

/** 两个 `YYYY-MM-DD HH:mm:ss` 之间的分钟差（无法解析时返回 0） */
export function minutesBetween(start?: string | null, end?: string | null): number {
  if (!start || !end)
    return 0
  const a = new Date(start.replace(' ', 'T')).getTime()
  const b = new Date(end.replace(' ', 'T')).getTime()
  if (Number.isNaN(a) || Number.isNaN(b))
    return 0
  return Math.max(0, Math.round((b - a) / 60000))
}

/** 按 key 取 Map 值，空 key 直接返回 undefined */
function pick<T>(map: Map<string, T>, key?: string | null): T | undefined {
  return key ? map.get(key) : undefined
}

/* ==================== 字典映射 ==================== */

export const ORDER_STATUS_LABEL: Record<number, OrderStatus> = {
  0: '待派单',
  1: '已派单',
  2: '已接单',
  3: '服务中',
  4: '已完成',
  5: '已结算',
  9: '已取消',
}

export const ORDER_SOURCE_LABEL: Record<number, string> = {
  1: '小程序',
  2: '电话',
  3: '网格员代办',
  4: '一键呼叫',
}

export const SERVICE_CATEGORY_LABEL: Record<number, string> = {
  1: '助餐',
  2: '助浴',
  3: '助洁',
  4: '助医',
  5: '助行',
  6: '助急',
}

export const ALERT_TYPE_LABEL: Record<number, string> = {
  1: 'SOS 紧急呼叫',
  2: '跌倒检测',
  3: '体征异常',
  4: '设备离线',
}

export const ALERT_STATUS_LABEL: Record<number, AlertItem['status']> = {
  0: '待响应',
  1: '已接听',
  2: '已关闭',
  3: '已关闭',
}

export const SUBSIDY_TYPE_LABEL: Record<number, string> = {
  0: '无',
  1: '高龄津贴',
  2: '失能护理补贴',
  3: '政府购买服务',
}

export const SUBSIDY_AUDIT_LABEL: Record<number, string> = {
  0: '记账中',
  1: '已核销',
  2: '已驳回',
}

export const LIVING_LABEL: Record<number, string> = {
  0: '独居',
  1: '与配偶同住',
  2: '与子女同住',
  3: '子女异地',
  4: '机构居住',
}

export const SUPPORTER_LABEL: Record<number, string> = {
  0: '子女',
  1: '配偶',
  2: '社会供养',
}

export const ELDER_STATUS_LABEL: Record<number, string> = {
  0: '待建档',
  1: '在服务',
  2: '暂停',
  3: '终止',
}

export const PROVIDER_STATUS_LABEL: Record<number, string> = {
  0: '正常',
  1: '暂停',
  2: '退出',
}

export const CAREGIVER_STATUS_LABEL: Record<number, string> = {
  0: '在岗',
  1: '服务中',
  2: '休假',
  3: '离职',
}

export const CERT_LEVEL_LABEL: Record<number, string> = {
  1: '初级',
  2: '中级',
  3: '高级',
  4: '技师',
}

export const RELATION_LABEL: Record<number, string> = {
  0: '子女',
  1: '配偶',
  2: '其他亲属',
  3: '监护人',
  4: '邻里',
}

export const DEVICE_TYPE_LABEL: Record<number, string> = {
  1: 'SOS 按钮',
  2: '智能手环',
  3: '门磁',
  4: '烟感',
  5: '红外',
}

/* ==================== 服务 / 服务商 / 护理员 ==================== */

/** 服务项目 */
export function mapServiceItem(dto: ServiceItemDto): ServiceItem {
  const ratio = Number(dto.subsidy_ratio ?? 0)
  return {
    id: dto.item_id ?? '',
    name: dto.item_name ?? '—',
    cat: SERVICE_CATEGORY_LABEL[dto.category ?? 0] ?? '其他',
    price: fenToYuan(dto.price),
    dur: Number(dto.duration ?? 0),
    subRate: Math.min(1, Math.max(0, Number.isFinite(ratio) ? ratio : 0)),
    // 后端无「单项补贴封顶」字段，演示端按 0（不封顶）处理
    cap: 0,
  }
}

export function mapServiceItems(list: ServiceItemDto[]): ServiceItem[] {
  return list.map(mapServiceItem)
}

/** 服务商；后端未提供的考核字段（人员数/准时率/投诉数）以 0 占位 */
export function mapProvider(dto: ProviderDto): Provider {
  return {
    id: dto.provider_id ?? '',
    name: dto.provider_name ?? '—',
    credit: Number(dto.credit_score ?? 0),
    rating: Number(dto.rating ?? 0),
    scope: dto.service_scope ?? '—',
    staff: 0,
    ontime: 0,
    complaints: 0,
    status: PROVIDER_STATUS_LABEL[dto.status ?? 0] ?? '—',
    license: dto.license_no ?? '—',
    settled: 0,
    quarter: '',
    score: { ontime: 0, quality: 0, complaint: 0, credit: Number(dto.credit_score ?? 0) },
  }
}

export function mapProviders(list: ProviderDto[]): Provider[] {
  return list.map(mapProvider)
}

/** 服务人员 */
export function mapCaregiver(dto: CaregiverDto): Caregiver {
  const skills = (dto.skill_tags ?? '')
    .split(/[,，、\s]+/)
    .map(item => item.trim())
    .filter(Boolean)
  const level = CERT_LEVEL_LABEL[dto.cert_level ?? 0]
  return {
    id: dto.caregiver_id ?? '',
    name: dto.name ?? '—',
    provider: dto.provider_id ?? '',
    cert: dto.cert_no || (level ? `养老护理员${level}` : '—'),
    phone: dto.phone ?? '—',
    status: CAREGIVER_STATUS_LABEL[dto.work_status ?? 0] ?? '—',
    // 距离/评分/今日单量为调度端实时口径，后端列表不提供，占位 0
    dist: 0,
    rating: 0,
    today: 0,
    skills,
  }
}

export function mapCaregivers(list: CaregiverDto[]): Caregiver[] {
  return list.map(mapCaregiver)
}

/* ==================== 老人 ==================== */

/** 老人映射上下文（社区/住址/评估/家属/设备/补贴均为可选，缺失时降级占位） */
export interface ElderMapContext {
  /** 演示基准日 YYYY-MM-DD，用于年龄与复评逾期判断 */
  today?: string
  communities?: CommunityDto[]
  addresses?: AddressDto[]
  assessments?: AssessmentDto[]
  families?: FamilyDto[]
  devices?: DeviceDto[]
  subsidies?: SubsidyDto[]
}

/** 组装老人映射需要的索引（批量映射时只建一次） */
interface ElderIndex {
  communityById: Map<string, CommunityDto>
  addressByElder: Map<string, AddressDto>
  assessmentByElder: Map<string, AssessmentDto>
  familyByElder: Map<string, FamilyDto>
  devicesByElder: Map<string, DeviceDto[]>
  subsidyByElder: Map<string, SubsidyDto>
  today: string
}

function buildElderIndex(ctx: ElderMapContext): ElderIndex {
  const communityById = new Map<string, CommunityDto>()
  for (const item of ctx.communities ?? []) {
    if (item.community_id)
      communityById.set(item.community_id, item)
  }

  const addressByElder = new Map<string, AddressDto>()
  for (const item of ctx.addresses ?? []) {
    if (item.elder_id)
      addressByElder.set(item.elder_id, item)
  }

  // 评估取最近一次（assess_date 最大）
  const assessmentByElder = new Map<string, AssessmentDto>()
  for (const item of ctx.assessments ?? []) {
    if (!item.elder_id)
      continue
    const prev = assessmentByElder.get(item.elder_id)
    if (!prev || dateOf(item.assess_date) > dateOf(prev.assess_date))
      assessmentByElder.set(item.elder_id, item)
  }

  // 家属优先监护人，其次紧急联系人，最后任意一位
  const familyByElder = new Map<string, FamilyDto>()
  for (const item of ctx.families ?? []) {
    if (!item.elder_id)
      continue
    const prev = familyByElder.get(item.elder_id)
    if (!prev || (item.is_guardian ?? 0) > (prev.is_guardian ?? 0) || ((item.is_guardian ?? 0) === (prev.is_guardian ?? 0) && (item.is_emergency ?? 0) > (prev.is_emergency ?? 0)))
      familyByElder.set(item.elder_id, item)
  }

  const devicesByElder = new Map<string, DeviceDto[]>()
  for (const item of ctx.devices ?? []) {
    if (!item.elder_id)
      continue
    const list = devicesByElder.get(item.elder_id) ?? []
    list.push(item)
    devicesByElder.set(item.elder_id, list)
  }

  // 补贴取最近月份
  const subsidyByElder = new Map<string, SubsidyDto>()
  for (const item of ctx.subsidies ?? []) {
    if (!item.elder_id)
      continue
    const prev = subsidyByElder.get(item.elder_id)
    if (!prev || (item.subsidy_month ?? '') > (prev.subsidy_month ?? ''))
      subsidyByElder.set(item.elder_id, item)
  }

  return {
    communityById,
    addressByElder,
    assessmentByElder,
    familyByElder,
    devicesByElder,
    subsidyByElder,
    today: dateOf(ctx.today),
  }
}

function toElder(dto: ElderDto, idx: ElderIndex): Elder {
  const community = pick(idx.communityById, dto.community_id)
  const address = pick(idx.addressByElder, dto.elder_id)
  const assess = pick(idx.assessmentByElder, dto.elder_id)
  const family = pick(idx.familyByElder, dto.elder_id)
  const subsidy = pick(idx.subsidyByElder, dto.elder_id)
  const devices = pick(idx.devicesByElder, dto.elder_id) ?? []

  // 社区名形如「黄浦区1街道第1社区」，街道取去掉「第N社区」后的前缀
  const communityName = community?.community_name ?? '—'
  const street = community?.community_name?.replace(/第\d+社区$/, '') || community?.street_code || '—'

  // 门牌由 楼栋 + 单元 + 门牌号 拼装
  const addr = [address?.building, address?.unit_no, address?.room_no].filter(Boolean).join('')

  const living = LIVING_LABEL[dto.living_arrange ?? 0] ?? '未知'
  const ability = Number(dto.ability_level ?? 0)
  const nextAssess = dateOf(assess?.next_date) || '—'
  const lastAssess = dateOf(assess?.assess_date) || '—'

  const tag: string[] = []
  if (living !== '未知')
    tag.push(living)
  if (ability >= 3)
    tag.push('重度失能')
  else if (ability >= 2)
    tag.push('失能')

  return {
    id: dto.elder_id ?? '',
    name: dto.name ?? '—',
    gender: dto.gender === 'M' ? 'M' : 'F',
    age: ageOf(dto.birth_date, idx.today),
    birth: dateOf(dto.birth_date) || '—',
    phone: dto.phone || '—',
    street,
    community: communityName,
    addr: addr || '—',
    living,
    supporter: SUPPORTER_LABEL[dto.main_supporter ?? 0] ?? '—',
    ability,
    subsidy: SUBSIDY_TYPE_LABEL[dto.subsidy_type ?? 0] ?? '无',
    subsidyAmt: fenToYuan(subsidy?.amount),
    family: family ? `${family.name}（${RELATION_LABEL[family.relation ?? 0] ?? '家属'}）` : '—',
    familyPhone: family?.phone || '—',
    status: ELDER_STATUS_LABEL[dto.service_status ?? 0] ?? '—',
    tag,
    device: devices.length
      ? [...new Set(devices.map(item => DEVICE_TYPE_LABEL[item.device_type ?? 0] ?? '设备'))].join(' + ')
      : '—',
    lastAssess,
    nextAssess,
    overdue: nextAssess !== '—' && Boolean(idx.today) && nextAssess < idx.today,
  }
}

/** 单个老人映射（内部会按 ctx 现建索引，批量场景请用 `mapElders`） */
export function mapElder(dto: ElderDto, ctx: ElderMapContext = {}): Elder {
  return toElder(dto, buildElderIndex(ctx))
}

/** 批量老人映射 */
export function mapElders(list: ElderDto[], ctx: ElderMapContext = {}): Elder[] {
  const idx = buildElderIndex(ctx)
  return list.map(dto => toElder(dto, idx))
}

/* ==================== 工单 ==================== */

export interface OrderMapContext {
  bills?: BillDto[]
  caregiverNames?: Record<string, string>
  elderAddrs?: Record<string, string>
  itemDurations?: Record<string, number>
}

/** 工单映射：金额分→元；轨迹不从 /order-log 拉取（见下方说明） */
export function mapOrder(dto: OrderDto, ctx: OrderMapContext = {}): Order {
  const duration = ctx.itemDurations?.[dto.item_id ?? ''] ?? 60
  const start = clockOf(dto.plan_time)
  const plan = start ? `${start}—${addMinutes(start, duration)}` : '待定'

  const bill = (ctx.bills ?? []).find(item => item.order_id && item.order_id === dto.order_id)
  const pay: Order['pay'] = bill && bill.pay_status === 1 ? '已付' : '未付'

  return {
    id: dto.order_id ?? '',
    elderId: dto.elder_id ?? '',
    itemId: dto.item_id ?? '',
    provider: dto.provider_id ?? '',
    caregiver: ctx.caregiverNames?.[dto.caregiver_id ?? ''] ?? '',
    plan,
    planDate: dateOf(dto.plan_time) || undefined,
    status: ORDER_STATUS_LABEL[dto.status ?? 0] ?? '待派单',
    pay,
    amount: fenToYuan(dto.amount),
    subsidy: fenToYuan(dto.subsidy_amount),
    self: fenToYuan(dto.self_amount),
    created: clockOf(dto.created_time) || '—',
    source: ORDER_SOURCE_LABEL[dto.source ?? 1] ?? '小程序',
    addr: ctx.elderAddrs?.[dto.elder_id ?? ''] ?? '—',
    /**
     * 工单轨迹决策：保持空数组，不做懒加载。
     * 轨迹表 t_order_log 是分区表，且演示端动作（签到/评价/支付）仍由本地 store 追加；
     * 若在此逐单拉取会形成 N+1，若一次性拉全量又会把上百张工单的轨迹全部读进内存。
     * 因此后端工单详情页的「服务进度」为空，本地新产生的轨迹照常显示。
     */
    trace: [],
    remark: dto.cancel_reason ?? undefined,
    checkinAt: clockOf(dto.start_time) || undefined,
    checkoutAt: clockOf(dto.end_time) || undefined,
  }
}

export function mapOrders(list: OrderDto[], ctx: OrderMapContext = {}): Order[] {
  return list.map(dto => mapOrder(dto, ctx))
}

/* ==================== 预警 ==================== */

export interface AlertMapContext {
  devices?: DeviceDto[]
  elderAddrs?: Record<string, string>
  /** 当前时刻（`YYYY-MM-DD HH:mm:ss`）；缺省时 elapsed 记 0 */
  now?: string
}

export function mapAlert(dto: AlertDto, ctx: AlertMapContext = {}): AlertItem {
  const device = (ctx.devices ?? []).find(item => item.device_id && item.device_id === dto.device_id)
  const deviceText = device
    ? `${DEVICE_TYPE_LABEL[device.device_type ?? 0] ?? '设备'}（${device.device_sn ?? dto.device_id}）`
    : dto.device_id || '—'
  const type = ALERT_TYPE_LABEL[dto.alert_type ?? 0] ?? '设备告警'
  const level = [1, 2, 3, 4].includes(dto.alert_level ?? 0) ? dto.alert_level as 1 | 2 | 3 | 4 : 1
  const time = clockOf(dto.trigger_time) || '—'
  const handler = dto.handler ?? ''

  return {
    id: dto.alert_id ?? '',
    elderId: dto.elder_id ?? '',
    device: deviceText,
    type,
    level,
    time,
    elapsed: minutesBetween(dto.trigger_time, ctx.now),
    status: ALERT_STATUS_LABEL[dto.status ?? 0] ?? '待响应',
    resp: handler ? `${clockOf(dto.resp_time) || time} ${handler}` : '',
    result: dto.result ?? '',
    addr: ctx.elderAddrs?.[dto.elder_id ?? ''] ?? '—',
    // 预警无独立轨迹表，只保留一条触发记录，避免详情页误以为「无任何留痕」
    trace: dto.trigger_time ? [[dto.trigger_time, `${type}触发（${deviceText}）`]] : [],
  }
}

export function mapAlerts(list: AlertDto[], ctx: AlertMapContext = {}): AlertItem[] {
  return list.map(dto => mapAlert(dto, ctx))
}

/* ==================== 补贴 ==================== */

export interface SubsidyMapContext {
  /** key = `${elderId}|${yyyy-MM}`，值为该老人当月已核销的补贴（元） */
  usedByElderMonth?: Record<string, number>
}

export function mapSubsidy(dto: SubsidyDto, index: number, ctx: SubsidyMapContext = {}): Subsidy {
  const month = dto.subsidy_month ?? ''
  const elderId = dto.elder_id ?? ''
  const used = ctx.usedByElderMonth?.[`${elderId}|${month}`] ?? 0
  return {
    // 后端补贴台账无业务码，用「月份 + 主键」拼一个稳定 id
    id: `SB-${month.replace('-', '')}-${String(dto.id ?? index + 1).padStart(3, '0')}`,
    elderId,
    type: SUBSIDY_TYPE_LABEL[dto.subsidy_type ?? 0] ?? '—',
    month,
    amount: fenToYuan(dto.amount),
    used: round2(used),
    status: SUBSIDY_AUDIT_LABEL[dto.audit_status ?? 0] ?? '记账中',
    orderId: dto.order_id ?? '—',
  }
}

export function mapSubsidies(list: SubsidyDto[], ctx: SubsidyMapContext = {}): Subsidy[] {
  return list.map((dto, index) => mapSubsidy(dto, index, ctx))
}

/* ==================== 当前老人重映射 ==================== */

export interface ElderIdSelection {
  elderId: string
  familyElderId: string
}

/**
 * 后端种子老人 ID（如 310101000001）与演示端偏好（310113000001）不同。
 * 水合后若偏好里的 ID 不存在，则回落到后端返回的第一位老人，避免整页空白。
 */
export function remapElderIds(ids: string[], current: ElderIdSelection): ElderIdSelection {
  if (!ids.length)
    return current
  const elderId = ids.includes(current.elderId) ? current.elderId : ids[0] ?? ''
  const familyElderId = ids.includes(current.familyElderId) ? current.familyElderId : elderId
  return { elderId, familyElderId }
}

/* ==================== 后端水合 ==================== */

interface Slice<T> {
  ok: boolean
  data?: T
}

/** 把请求结果折叠成不会抛错的切片（失败时 ok=false，由调用方保留原数据） */
async function settle<T>(task: Promise<T>): Promise<Slice<T>> {
  try {
    return { ok: true, data: await task }
  }
  catch {
    return { ok: false }
  }
}

function nonEmpty<T>(slice: Slice<T[]>): T[] | undefined {
  return slice.ok && slice.data && slice.data.length > 0 ? slice.data : undefined
}

function toRecord<T, V>(list: T[], keyOf: (item: T) => string, valueOf: (item: T) => V): Record<string, V> {
  const record: Record<string, V> = {}
  for (const item of list) {
    const key = keyOf(item)
    if (key)
      record[key] = valueOf(item)
  }
  return record
}

/**
 * 从后端拉取演示端需要的全部数据并写回 `ylms`。
 *
 * 策略（与 `hydrate()` 的约定）：
 * - 全部请求并发；任何单个请求失败只影响自己的切片，原（种子）数据保留；
 * - 空数组同样视为「无有效数据」，不覆盖种子，避免演示页面突然空白；
 * - 返回 `true` 表示全部请求成功且至少应用了一个切片。
 */
export async function hydrateMobileData(): Promise<boolean> {
  const [{ ylms, mobile, persist }, api] = await Promise.all([
    import('./store'),
    import('@/api/module_eldercare'),
  ])

  // 两批并发启动（每批 ≤ 10 个，保证 TS 元组类型可推断），实际同时飞行
  const secondWave = Promise.all([
    settle(api.SubsidyAPI.getAll(undefined, true)),
    settle(api.FamilyAPI.getAll(undefined, true)),
    settle(api.AddressAPI.getAll(undefined, true)),
    settle(api.AssessmentAPI.getAll(undefined, true)),
    settle(api.CommunityAPI.getAll(undefined, true)),
    settle(api.DeviceAPI.getAll(undefined, true)),
    settle(api.StatsAPI.overview()),
  ] as const)

  const [
    elderSlice,
    itemSlice,
    providerSlice,
    caregiverSlice,
    orderSlice,
    alertSlice,
    billSlice,
  ] = await Promise.all([
    settle(api.ElderAPI.getAll(undefined, true)),
    settle(api.ServiceItemAPI.getAll(undefined, true)),
    settle(api.ProviderAPI.getAll(undefined, true)),
    settle(api.CaregiverAPI.getAll(undefined, true)),
    settle(api.OrderAPI.getAll(undefined, true)),
    settle(api.AlertAPI.getAll(undefined, true)),
    settle(api.BillAPI.getAll(undefined, true)),
  ] as const)

  const [
    subsidySlice,
    familySlice,
    addressSlice,
    assessmentSlice,
    communitySlice,
    deviceSlice,
    statsSlice,
  ] = await secondWave

  let applied = 0

  // 1. 服务项目 / 服务商 / 护理员
  const items = nonEmpty(itemSlice)
  if (items) {
    ylms.items = mapServiceItems(items)
    applied += 1
  }

  const providers = nonEmpty(providerSlice)
  if (providers) {
    ylms.providers = mapProviders(providers)
    applied += 1
  }

  const caregivers = nonEmpty(caregiverSlice)
  if (caregivers) {
    ylms.caregivers = mapCaregivers(caregivers)
    applied += 1
  }

  // 2. 老人（依赖社区/住址/评估/家属/设备/补贴，取不到时降级占位）
  const elders = nonEmpty(elderSlice)
  if (elders) {
    ylms.elders = mapElders(elders, {
      today: ylms.today,
      communities: communitySlice.ok ? communitySlice.data : undefined,
      addresses: addressSlice.ok ? addressSlice.data : undefined,
      assessments: assessmentSlice.ok ? assessmentSlice.data : undefined,
      families: familySlice.ok ? familySlice.data : undefined,
      devices: deviceSlice.ok ? deviceSlice.data : undefined,
      subsidies: subsidySlice.ok ? subsidySlice.data : undefined,
    })
    // 偏好里的演示 ID 在后端不存在时回落到第一位老人，避免首页空白
    const selected = remapElderIds(
      ylms.elders.map(item => item.id),
      { elderId: mobile.elderId, familyElderId: mobile.familyElderId },
    )
    mobile.elderId = selected.elderId
    mobile.familyElderId = selected.familyElderId
    applied += 1
  }

  // 3. 工单（依赖老人地址、项目时长、护理员姓名、账单支付状态）
  const orders = nonEmpty(orderSlice)
  if (orders) {
    const elderAddrs = toRecord(ylms.elders, item => item.id, item => item.addr)
    const itemDurations = toRecord(ylms.items, item => item.id, item => item.dur)
    const caregiverNames = toRecord(ylms.caregivers, item => item.id, item => item.name)
    ylms.orders = mapOrders(orders, {
      bills: billSlice.ok ? billSlice.data : undefined,
      caregiverNames,
      elderAddrs,
      itemDurations,
    })
    applied += 1
  }

  // 4. 预警
  const alerts = nonEmpty(alertSlice)
  if (alerts) {
    ylms.alerts = mapAlerts(alerts, {
      devices: deviceSlice.ok ? deviceSlice.data : undefined,
      elderAddrs: toRecord(ylms.elders, item => item.id, item => item.addr),
    })
    applied += 1
  }

  // 5. 补贴（已用额度按同老人同月已完成工单的补贴额估算）
  const subsidies = nonEmpty(subsidySlice)
  if (subsidies) {
    const usedByElderMonth: Record<string, number> = {}
    for (const order of ylms.orders) {
      if (order.status !== '已完成' && order.status !== '已结算')
        continue
      const month = (order.planDate ?? ylms.today).slice(0, 7)
      const key = `${order.elderId}|${month}`
      usedByElderMonth[key] = round2((usedByElderMonth[key] ?? 0) + order.subsidy)
    }
    ylms.subsidies = mapSubsidies(subsidies, { usedByElderMonth })
    applied += 1
  }

  // 6. 总览统计：只更新图表数据；ylms.today 保持演示基准日，避免演示时钟与服务端日期错位
  if (statsSlice.ok && statsSlice.data) {
    ylms.charts = { week: statsSlice.data.week.counts, weeks: statsSlice.data.week.labels }
    applied += 1
  }

  if (applied > 0)
    persist()

  // 全部请求成功且确有数据落库，才认为处于「后端数据源」
  return applied > 0 && [
    elderSlice,
    itemSlice,
    providerSlice,
    caregiverSlice,
    orderSlice,
    alertSlice,
    billSlice,
    subsidySlice,
    familySlice,
    addressSlice,
    assessmentSlice,
    communitySlice,
    deviceSlice,
    statsSlice,
  ].every(slice => slice.ok)
}
