/**
 * 居家养老管理端 · 前端示范数据仓库
 *
 * 与原型 `prototype/js/store.js` 保持同一口径：
 * - 金额按「元」展示、按「分」思维取整（避免浮点误差导致账单不一致）
 * - 补贴计算规则：无补贴 → 不抵扣；高龄津贴 → 比例不超过 50%（关怀类除外）；
 *   单项封顶（cap）与老人月额度（subsidyAmt）双重约束
 * - 所有状态变更写入工单轨迹（对应 t_order_log）
 */
import { computed, reactive, ref } from "vue";
import type { AlertItem, AuditRow, Order, OrderStatus, YlmsState } from "../data/seed";
import { seed } from "../data/seed";
import {
  AssessmentAPI,
  AddressAPI,
  AlertAPI,
  AuditAPI,
  BillAPI,
  CaregiverAPI,
  CommunityAPI,
  ComplaintAPI,
  CreditAPI,
  DeviceAPI,
  ElderAPI,
  FamilyAPI,
  OrderAPI,
  OrderLogAPI,
  PriceRuleAPI,
  ProviderAPI,
  ServiceItemAPI,
  SubsidyAPI,
  VisitAPI,
} from "@/api/module_eldercare";
import type { RemoteSnapshot } from "./remote";
import { adaptSnapshot } from "./remote";

/** 数据版本：种子结构变化时 +1，旧版本缓存自动失效，避免整段种子数据被旧数组覆盖 */
const STORAGE_VERSION = 2;
const STORAGE_KEY = `ylms_web_state_v${STORAGE_VERSION}`;

function cloneSeed(): YlmsState {
  return JSON.parse(JSON.stringify(seed)) as YlmsState;
}

function loadState(): YlmsState {
  const base = cloneSeed();
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return base;
    const saved = JSON.parse(raw) as Partial<YlmsState>;
    // 数组类数据按 id 合并：旧缓存缺失的种子项（新增工单/告警/服务商）不会被整体抹掉
    const merged = { ...base, ...saved } as YlmsState;
    merged.orders = mergeById(base.orders, saved.orders);
    merged.alerts = mergeById(base.alerts, saved.alerts);
    merged.elders = mergeById(base.elders, saved.elders);
    merged.complaints = mergeById(base.complaints, saved.complaints);
    merged.subsidies = mergeById(base.subsidies, saved.subsidies);
    merged.providers = mergeById(base.providers, saved.providers);
    merged.items = mergeById(base.items, saved.items);
    return merged;
  } catch {
    return base;
  }
}

/** 以种子的顺序为基准，用缓存中的同 id 记录覆盖；缓存里新增的记录追加在后面 */
function mergeById<T extends { id?: string }>(base: T[], saved?: T[]): T[] {
  if (!Array.isArray(saved)) return base;
  const byId = new Map(saved.filter(x => x && x.id).map(x => [x.id as string, x]));
  const merged = base.map(x => (x.id && byId.has(x.id) ? { ...x, ...byId.get(x.id) } : x));
  const baseIds = new Set(base.map(x => x.id));
  for (const x of saved) {
    if (x && x.id && !baseIds.has(x.id)) merged.push(x);
  }
  return merged as T[];
}

export const ylms = reactive<YlmsState>(loadState());

let persistTimer: ReturnType<typeof setTimeout> | undefined;

/** 本地持久化（刷新页面后保持处置结果，便于演示完整闭环） */
export function persist() {
  // 已连接后端时不再把远端数据写进演示缓存：否则下次以种子模式启动会把
  // 真实数据混进示范数据，且「恢复示范数据」也无法回到干净状态。
  if (dataSource.value === "remote") return;
  clearTimeout(persistTimer);
  persistTimer = setTimeout(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(ylms));
    } catch {
      /* 忽略隐私模式下的写入异常 */
    }
  }, 120);
}

/** 恢复示范数据 */
export function resetDemoData() {
  Object.assign(ylms, cloneSeed());
  dataSource.value = "seed";
  hydration = null;
  try {
    localStorage.removeItem(STORAGE_KEY);
  } catch {
    /* noop */
  }
}

// ──────── 数据源：演示种子 / 后端 ────────

export type DataSource = "seed" | "remote";

/** 当前数据源：`seed` = 本地示范数据；`remote` = 已由后端数据整体替换 */
export const dataSource = ref<DataSource>("seed");

/** 后端数据加载中（用于页头状态标签） */
export const hydrating = ref(false);

/** 是否已连接后端（模板里可直接用） */
export const isRemote = computed(() => dataSource.value === "remote");

/** 数据源标签文案 */
export const dataSourceLabel = computed(() => (isRemote.value ? "已连接后端" : "演示数据"));

/** 后端全量快照的拉取：任一接口失败都会抛出，由 `hydrateFromBackend` 统一兜底 */
async function fetchSnapshot(): Promise<RemoteSnapshot> {
  const page = { page_no: 1, page_size: 100 };
  const [
    communities,
    elders,
    families,
    addresses,
    assessments,
    devices,
    alerts,
    providers,
    caregivers,
    items,
    priceRules,
    orders,
    orderLogs,
    bills,
    subsidies,
    complaints,
    visits,
    credits,
    audit,
  ] = await Promise.all([
    CommunityAPI.all(undefined, { silent: true }),
    ElderAPI.all(undefined, { silent: true }),
    FamilyAPI.all(undefined, { silent: true }),
    AddressAPI.all(undefined, { silent: true }),
    AssessmentAPI.all(undefined, { silent: true }),
    DeviceAPI.all(undefined, { silent: true }),
    AlertAPI.all(undefined, { silent: true }),
    ProviderAPI.all(undefined, { silent: true }),
    CaregiverAPI.all(undefined, { silent: true }),
    ServiceItemAPI.all(undefined, { silent: true }),
    PriceRuleAPI.all(undefined, { silent: true }),
    OrderAPI.all(undefined, { silent: true }),
    OrderLogAPI.all(undefined, { silent: true }),
    BillAPI.all(undefined, { silent: true }),
    SubsidyAPI.all(undefined, { silent: true }),
    ComplaintAPI.all(undefined, { silent: true }),
    VisitAPI.all(undefined, { silent: true }),
    CreditAPI.all(undefined, { silent: true }),
    AuditAPI.list(page, { silent: true }),
  ]);

  return {
    communities: communities.data.data ?? [],
    elders: elders.data.data ?? [],
    families: families.data.data ?? [],
    addresses: addresses.data.data ?? [],
    assessments: assessments.data.data ?? [],
    devices: devices.data.data ?? [],
    alerts: alerts.data.data ?? [],
    providers: providers.data.data ?? [],
    caregivers: caregivers.data.data ?? [],
    items: items.data.data ?? [],
    priceRules: priceRules.data.data ?? [],
    orders: orders.data.data ?? [],
    orderLogs: orderLogs.data.data ?? [],
    bills: bills.data.data ?? [],
    subsidies: subsidies.data.data ?? [],
    complaints: complaints.data.data ?? [],
    visits: visits.data.data ?? [],
    credits: credits.data.data ?? [],
    audit: audit.data.data?.items ?? [],
  };
}

/** 水合的进行中/已完成 Promise（模块级守卫，见 `hydrateFromBackend`） */
let hydration: Promise<boolean> | null = null;

/** 实际执行一次拉取 + 适配 + 覆盖；失败时保持当前种子数据并返回 false */
async function runHydration(baseDate: string): Promise<boolean> {
  hydrating.value = true;
  try {
    const snapshot = await fetchSnapshot();

    // 后端能连通但业务库是空的（只跑了框架迁移、还没导入 02_test_data.sql）时，
    // 整体替换会把 10 个页面全部换成空数组——演示直接白屏。这种情况按「后端没数据」
    // 处理，继续用演示数据，并在控制台说明原因，比静默替换更可诊断。
    // 判据只看核心四类：老人、工单、服务商、服务项目。其余表（账单/补贴/设备…）
    // 允许为空，缺了它们页面仍能渲染，且不能因此退回种子数据造成主键混用。
    const core = (snapshot.elders?.length ?? 0) + (snapshot.orders?.length ?? 0) + (snapshot.providers?.length ?? 0) + (snapshot.items?.length ?? 0);
    if (core === 0) {
      console.warn("[ylms] 后端业务数据为空（老人/工单/服务商/服务项目均为 0 条），继续使用演示数据。导入 backend/sql/02_test_data.sql 后可切换为真实数据。");
      dataSource.value = "seed";
      return false;
    }

    const data = adaptSnapshot(snapshot, baseDate);

    // 整体替换（而不是按 id 合并）：远端数据与种子是两套主键，混在一起会出现
    // 同名老人在两个社区、工单引用不到服务商等不一致状态。
    ylms.elders = data.elders;
    ylms.items = data.items;
    ylms.providers = data.providers;
    ylms.caregivers = data.caregivers;
    ylms.orders = data.orders;
    ylms.alerts = data.alerts;
    ylms.complaints = data.complaints;
    ylms.subsidies = data.subsidies;
    ylms.audit = data.audit;
    if (data.ruleVersion !== "—") ylms.ruleVersion = data.ruleVersion;

    dataSource.value = "remote";
    return true;
  } catch (error) {
    // 不抛出：任何网络 / 鉴权 / 后端未就绪（接口未部署、权限不足）都退回演示数据，
    // 页面不需要为「后端不可用」写分支。
    console.warn("[ylms] 后端数据加载失败，继续使用演示数据：", error);
    dataSource.value = "seed";
    return false;
  } finally {
    hydrating.value = false;
  }
}

/**
 * 从后端加载全部业务数据。
 *
 * - **幂等**：模块级 Promise 缓存，10 个页面依次挂载也只发一次请求；
 * - **不抛异常**：失败时保持种子数据、`dataSource` 回到 `seed`，返回 `false`；
 * - **整体替换**：成功后 `ylms` 的业务数组被替换为后端数据，`dataSource = "remote"`。
 *
 * 页面只需在 `onMounted` 里调用一次（`ylms-page.vue` 已统一处理）。
 */
export function hydrateFromBackend(baseDate = ylms.today): Promise<boolean> {
  if (!hydration) hydration = runHydration(baseDate);
  return hydration;
}

/** 测试 / 演示复位：清掉幂等守卫，允许下一次重新拉取 */
export function resetHydrationGuard() {
  hydration = null;
  dataSource.value = "seed";
}

// ──────── 角色与权限（FR-16：功能权限 + 数据权限分离） ────────

export type YlmsRole =
  | "dispatcher"
  | "grid"
  | "assessor"
  | "supervisor"
  | "caregiver"
  | "sysadmin";

export const ROLE_LIST: {
  value: YlmsRole;
  label: string;
  name: string;
  desc: string;
  /** 数据权限（数据范围）说明，与功能权限分栏表达 */
  scope: string;
}[] = [
  {
    value: "dispatcher",
    label: "平台调度员",
    name: "张敏",
    desc: "工单受理、派单、改派、资源调度",
    scope: "仅所辖街道工单与老人",
  },
  {
    value: "grid",
    label: "社区网格员",
    name: "周敏",
    desc: "建档、代录、上门核实",
    scope: "仅所辖社区老人与告警",
  },
  {
    value: "assessor",
    label: "持证评估员",
    name: "王静",
    desc: "能力评估、服务包建议",
    scope: "仅本人承接的评估任务",
  },
  {
    value: "supervisor",
    label: "民政监管员",
    name: "张莉",
    desc: "结算审批、投诉回访、监管看板",
    scope: "全区全量数据（脱敏视图）",
  },
  {
    value: "caregiver",
    label: "护理员",
    name: "王阿姨",
    desc: "接单、签到签退、服务留痕",
    scope: "仅本人承接的工单",
  },
  {
    value: "sysadmin",
    label: "系统管理员",
    name: "陈昊",
    desc: "权限配置、审计与安全域",
    scope: "无业务数据；仅审计日志只读（脱敏）",
  },
];

export const ROLE_PERMISSIONS: Record<YlmsRole, string[]> = {
  dispatcher: ["dashboard", "orders", "resources", "elders", "alerts", "reports"],
  grid: ["dashboard", "orders", "elders", "alerts"],
  assessor: ["dashboard", "orders", "elders", "resources"],
  supervisor: ["dashboard", "orders", "elders", "settle", "complaints", "reports", "audit"],
  caregiver: ["dashboard", "orders"],
  sysadmin: ["config", "audit"],
};

export const currentRole = ref<YlmsRole>("dispatcher");
export const currentRoleInfo = computed(
  () => ROLE_LIST.find((r) => r.value === currentRole.value) ?? ROLE_LIST[0]!
);
export const canDispatch = computed(() => currentRole.value === "dispatcher");
export const currentPermissions = computed(() => ROLE_PERMISSIONS[currentRole.value]);

/** 拥有某页面功能权限的角色中文名列表（用于越权提示） */
export function rolesWithPermission(pageKey: string) {
  return ROLE_LIST.filter((r) => ROLE_PERMISSIONS[r.value].includes(pageKey)).map((r) => r.label);
}

// ──────── 通用格式化 ────────

export const money = (n?: number) =>
  "¥" +
  Number(n ?? 0).toLocaleString("zh-CN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export const money0 = (n?: number) => "¥" + Number(n ?? 0).toLocaleString("zh-CN");

export const ABILITY = ["自理", "轻度失能", "中度失能", "重度失能"];
const ABILITY_TYPE = ["success", "primary", "warning", "danger"] as const;

export const abilityText = (n: number) => ABILITY[n] ?? "未评估";
export const abilityType = (n: number) => ABILITY_TYPE[n] ?? "info";

const STATUS_TYPE: Record<string, "primary" | "success" | "warning" | "danger" | "info"> = {
  待派单: "warning",
  已派单: "primary",
  已接单: "primary",
  服务中: "success",
  已超时: "danger",
  已完成: "info",
  已结算: "success",
  已取消: "info",
  待评估: "warning",
  在服务: "success",
  停用: "info",
  待响应: "danger",
  处置中: "warning",
  已转派: "warning",
  已关闭: "info",
  处理中: "warning",
  已完成_投诉: "success",
  已驳回: "info",
  已对账: "success",
  差异挂起: "danger",
  待对账: "warning",
  已核销: "success",
  部分核销: "primary",
  记账中: "warning",
  未付: "warning",
  已付: "success",
  正常: "success",
  观察: "warning",
  成功: "success",
};

export const statusType = (s: string) => STATUS_TYPE[s] ?? "info";

// ──────── 演示时钟（告警 elapsed 按 alert.time 与当前时钟实时计算） ────────

const CLOCK_START = (() => {
  const [h = 0, m = 0] = ylms.now.split(":").map(Number);
  return h * 3600 + m * 60;
})();
const CLOCK_EPOCH = Date.now();

/** 演示时钟的秒数（以 seed.now 为基准随真实时间推进，跨天回绕） */
export function demoNowSeconds() {
  return (CLOCK_START + Math.floor((Date.now() - CLOCK_EPOCH) / 1000)) % 86400;
}

const pad2 = (n: number) => String(n).padStart(2, "0");

/** 当前演示时钟 HH:mm:ss */
export function nowClock() {
  const t = demoNowSeconds();
  return `${pad2(Math.floor(t / 3600))}:${pad2(Math.floor((t % 3600) / 60))}:${pad2(t % 60)}`;
}

function clockSeconds(s: string) {
  const parts = s.split(":").map(Number);
  return (parts[0] ?? 0) * 3600 + (parts[1] ?? 0) * 60 + (parts[2] ?? 0);
}

/**
 * 告警已等待秒数：
 * - 未闭环（待响应 / 处置中）：当前时钟 − 触发时间
 * - 已闭环：按轨迹首末时间计算实际响应时长
 */
export function alertElapsed(alert: AlertItem, nowSec = demoNowSeconds()) {
  if (alert.status === "待响应" || alert.status === "处置中") {
    const d = nowSec - clockSeconds(alert.time);
    return d < 0 ? d + 86400 : d;
  }
  const first = alert.trace[0]?.[0];
  const last = alert.trace[alert.trace.length - 1]?.[0];
  if (first && last) {
    const d = clockSeconds(last) - clockSeconds(first);
    return d < 0 ? d + 86400 : d;
  }
  return alert.elapsed;
}

// ──────── 审计日志写入（FR-16 / NFR-06） ────────

export interface AuditInput {
  /** 操作人，缺省取当前演示角色 */
  actor?: string;
  action: string;
  target: string;
  detail?: string;
  result?: string;
}

const ROLE_IP: Record<YlmsRole, string> = {
  dispatcher: "10.12.4.31",
  grid: "172.20.8.17",
  assessor: "10.12.5.22",
  supervisor: "10.12.2.5",
  caregiver: "172.20.8.41",
  sysadmin: "10.12.1.9",
};

/** 写入一条审计日志（新记录置顶，时间取演示时钟） */
export function logAudit({ actor, action, target, detail, result }: AuditInput): AuditRow {
  const info = currentRoleInfo.value;
  const row: AuditRow = {
    time: nowClock(),
    user: actor ?? `${info.label} ${info.name}`,
    role: info.label,
    action,
    target,
    ip: ROLE_IP[currentRole.value],
    result: result ?? "成功",
    ...(detail ? { detail } : {}),
  };
  ylms.audit.unshift(row);
  persist();
  return row;
}

/** 审计日志按时间倒序（新记录始终在最上方） */
export const auditRows = computed(() =>
  [...ylms.audit].sort((a, b) => (a.time < b.time ? 1 : a.time > b.time ? -1 : 0))
);

export const elderOf = (id: string) => ylms.elders.find((e) => e.id === id);
export const itemOf = (id: string) => ylms.items.find((i) => i.id === id);
export const providerOf = (id: string) => ylms.providers.find((p) => p.id === id);

export const elderName = (id: string) => elderOf(id)?.name ?? "—";
export const itemName = (id: string) => itemOf(id)?.name ?? "—";
export const providerName = (id: string, len = 0) => {
  const name = providerOf(id)?.name ?? "—";
  return len > 0 ? name.slice(0, len) : name;
};

// ──────── 计费规则（FR-09） ────────

export interface Bill {
  total: number;
  subsidy: number;
  self: number;
  rate: number;
}

export function calcBill(itemId: string, elderId: string): Bill {
  const it = itemOf(itemId);
  const el = elderOf(elderId);
  if (!it || !el) return { total: 0, subsidy: 0, self: 0, rate: 0 };
  const total = it.price;
  let rate = it.subRate;
  if (!el.subsidy || el.subsidy === "无") rate = 0;
  // 高龄津贴仅对基础服务按 50% 兜底，关怀类不额外下调
  if (el.subsidy === "高龄津贴" && it.cat !== "关怀") rate = Math.min(rate, 0.5);
  let subsidy = Math.round(total * rate * 100) / 100;
  if (it.cap) subsidy = Math.min(subsidy, it.cap);
  subsidy = Math.min(subsidy, Math.max(0, el.subsidyAmt || 0));
  subsidy = Math.round(subsidy * 100) / 100;
  return { total, subsidy, self: Math.round((total - subsidy) * 100) / 100, rate };
}

// ──────── 工单状态机（待派单 → 已派单 → 已接单 → 服务中 → 已完成 → 已结算） ────────

export const ORDER_FLOW: OrderStatus[] = ["待派单", "已派单", "已接单", "服务中", "已完成", "已结算"];

/** 终止态及其允许的兜底流转（已超时 → 重新派单 / 已取消） */
const TRANSITION_WHITELIST: Partial<Record<OrderStatus, OrderStatus[]>> = {
  已超时: ["已派单", "已取消"],
  服务中: ["已完成", "已超时"],
};

/** 白名单校验：只允许沿 ORDER_FLOW 前进一步，或进入终止态 */
export function canTransition(from: OrderStatus, to: OrderStatus): boolean {
  if (TRANSITION_WHITELIST[from]?.includes(to)) return true;
  const i = ORDER_FLOW.indexOf(from);
  const j = ORDER_FLOW.indexOf(to);
  return i >= 0 && j === i + 1;
}

export function addOrderTrace(order: Order, name: string, desc: string, operator?: string) {
  order.trace.push({ name, time: nowClock(), desc, operator });
  persist();
}

/** 状态迁移：白名单校验 → 改状态 → 写轨迹 → 持久化 */
export function transitionOrder(order: Order, to: OrderStatus, extra?: { desc?: string; operator?: string }) {
  if (!canTransition(order.status, to)) {
    return { ok: false as const, message: `不允许从「${order.status}」直接变为「${to}」` };
  }
  const from = order.status;
  order.status = to;
  addOrderTrace(
    order,
    to,
    extra?.desc ?? `状态由「${from}」流转为「${to}」`,
    extra?.operator ?? currentRoleInfo.value.name
  );
  persist();
  return { ok: true as const };
}

export function makeOrderId() {
  const n = String(ylms.orders.length + 40).padStart(4, "0");
  return `SO${ylms.today.replace(/-/g, "")}${n}`;
}

export function appendAlertTrace(alert: AlertItem, time: string, text: string) {
  alert.trace.push([time, text]);
  persist();
}

// ──────── 结算聚合（FR-09 / FR-10）：所有金额从订单汇总，服务商维度取 providers ────────

const round2 = (n: number) => Math.round(n * 100) / 100;

/** 订单金额校验：amount ≠ subsidy + self 时以 amount 为准修正展示 */
export function orderAmounts(order: Order) {
  const amount = round2(order.amount);
  let subsidy = round2(order.subsidy);
  let self = round2(order.self);
  if (Math.abs(round2(subsidy + self) - amount) > 0.001) {
    subsidy = Math.min(Math.max(subsidy, 0), amount);
    self = round2(amount - subsidy);
  }
  return { amount, subsidy, self };
}

/** 订单归属月份：优先 planDate，缺省回落到种子的 today */
export function orderMonth(order: Order) {
  return (order.planDate ?? ylms.today).slice(0, 7);
}

export const formatMonth = (month: string) => {
  const [y = "", m = ""] = month.split("-");
  return `${y}年${Number(m)}月`;
};

/** 有工单的月份（倒序），用于结算页月份选择器 */
export const settleMonths = computed(() => {
  const set = new Set(ylms.orders.map((o) => orderMonth(o)));
  set.add(ylms.today.slice(0, 7));
  return [...set].sort((a, b) => (a < b ? 1 : -1));
});

export const settleStatusKey = (month: string, providerId: string) => `${month}:${providerId}`;

export function settleRowStatus(month: string, providerId: string) {
  return ylms.settleStatus[settleStatusKey(month, providerId)] ?? "待对账";
}

export function setSettleStatus(month: string, providerId: string, status: string) {
  ylms.settleStatus[settleStatusKey(month, providerId)] = status;
  persist();
}

export interface ProviderSettleRow {
  provider: string;
  name: string;
  orders: number;
  amount: number;
  subsidy: number;
  self: number;
  status: string;
}

/** 按月份聚合服务商结算行（仅统计当月未取消工单） */
export function providerSettleRows(month: string): ProviderSettleRow[] {
  const agg = new Map<string, { orders: number; amount: number; subsidy: number; self: number }>();
  for (const o of ylms.orders) {
    // 未派单工单尚未产生结算关系；取消单不计入
    if (!o.provider || orderMonth(o) !== month || o.status === "已取消") continue;
    const pid = o.provider;
    const cur = agg.get(pid) ?? { orders: 0, amount: 0, subsidy: 0, self: 0 };
    const a = orderAmounts(o);
    cur.orders += 1;
    cur.amount = round2(cur.amount + a.amount);
    cur.subsidy = round2(cur.subsidy + a.subsidy);
    cur.self = round2(cur.self + a.self);
    agg.set(pid, cur);
  }
  return [...agg.entries()]
    .map(([provider, v]) => ({
      provider,
      name: providerOf(provider)?.name ?? "待分配服务商",
      ...v,
      status: settleRowStatus(month, provider),
    }))
    .sort((a, b) => b.amount - a.amount);
}

export function monthTotals(month: string) {
  return providerSettleRows(month).reduce(
    (acc, p) => ({
      orders: acc.orders + p.orders,
      amount: round2(acc.amount + p.amount),
      subsidy: round2(acc.subsidy + p.subsidy),
      self: round2(acc.self + p.self),
    }),
    { orders: 0, amount: 0, subsidy: 0, self: 0 }
  );
}

export interface SettleDiffRow {
  orderId: string;
  item: string;
  sys: number;
  pv: number;
  diff: number;
  reason: string;
}

/** 差异明细：由该服务商当月助餐订单与服务商旧价（+¥2/单）逐笔比对生成 */
export function settleDiffRows(month: string, providerId: string): SettleDiffRow[] {
  return ylms.orders
    .filter(
      (o) =>
        o.provider === providerId &&
        orderMonth(o) === month &&
        o.status !== "已取消" &&
        itemOf(o.itemId)?.cat === "助餐"
    )
    .map((o) => {
      const sys = orderAmounts(o).amount;
      const pv = round2(sys + 2);
      return {
        orderId: o.id,
        item: itemName(o.itemId),
        sys,
        pv,
        diff: round2(pv - sys),
        reason: "未按新价格目录 R-2026Q4",
      };
    });
}

export function settleDiffTotal(month: string, providerId: string) {
  return round2(settleDiffRows(month, providerId).reduce((a, r) => a + r.diff, 0));
}

/** 当月挂起差异合计（所有差异挂起服务商求和） */
export function monthDiffTotal(month: string) {
  return round2(
    providerSettleRows(month)
      .filter((p) => p.status === "差异挂起")
      .reduce((a, p) => a + settleDiffTotal(month, p.provider), 0)
  );
}

/** 可生成拨付单的服务商：已确认对账（差异已处置，状态为已对账） */
export function payableProviders(month: string) {
  return providerSettleRows(month).filter((p) => p.status === "已对账");
}

/** 按四维加权计算候选护理员推荐分（距离 40% / 资质 30% / 信用 20% / 排班 10%） */
export function rankCaregivers(category: string) {
  return ylms.caregivers
    .filter((c) => c.status === "在岗")
    .map((c) => {
      const skillMatch = c.skills.includes(category);
      const distScore = Math.max(10, 100 - c.dist * 25);
      const scheduleScore = c.today >= 4 ? 55 : c.today >= 3 ? 75 : 100;
      const credit = providerOf(c.provider)?.credit ?? 80;
      const score = Math.round(
        distScore * 0.4 + (skillMatch ? 100 : 55) * 0.3 + credit * 0.2 + scheduleScore * 0.1
      );
      return { ...c, skillMatch, score };
    })
    .sort((a, b) => b.score - a.score);
}
