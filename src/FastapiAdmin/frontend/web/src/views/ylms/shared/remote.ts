/**
 * 居家养老管理端 · 后端数据适配层（纯函数）
 *
 * 目标：把后端 DTO（snake_case / 金额「分」/ 枚举整数）映射成
 * `data/seed.ts` 里导出的展示形态（camelCase / 金额「元」/ 中文标签），
 * 让 10 个页面在「演示种子」与「已连接后端」两种数据源下渲染同一套结构。
 *
 * 三条硬约束
 * ==========
 * 1. **金额只在边界换算一次。** 后端一律「分」（int），种子一律「元」（number）；
 *    `fenToYuan` 用 `Math.round(fen) / 100`，结果天然 ≤2 位小数，页面不再二次取整。
 * 2. **每个字段都必须有值。** 页面在这些结构上直接 `.slice()` / `.filter()` /
 *    字符串拼接，任何 `undefined` 都会在运行时炸掉，因此缺失字段用 `"—"`/0/空数组
 *    兜底，并在注释里写明「后端无此字段」。
 * 3. **不猜字段。** 后端没有的语义（任务距离、今日单量、单项封顶…）只做展示占位，
 *    不按业务规则反推；派生值都标了「派生」。
 *
 * 本文件不依赖 Vue / store / axios，便于单测（见 `__tests__/remote.spec.ts`）。
 */
import type {
  AddressOut,
  AlertOut,
  AssessmentOut,
  BillOut,
  CaregiverOut,
  CommunityOut,
  ComplaintOut,
  CreditOut,
  DeviceOut,
  ElderOut,
  FamilyOut,
  OperationLogOut,
  OrderLogOut,
  OrderOut,
  PriceRuleOut,
  ProviderOut,
  ServiceItemOut,
  SubsidyOut,
  VisitOut,
} from "@/api/module_eldercare/types";
import type {
  AlertItem,
  AuditRow,
  Caregiver,
  Complaint,
  Elder,
  Order,
  OrderStatus,
  OrderTrace,
  Provider,
  ServiceItem,
  Subsidy,
} from "../data/seed";

// ════════════════════════ 通用工具 ════════════════════════

/** 分 → 元（边界换算，结果最多 2 位小数） */
export function fenToYuan(fen?: number | null): number {
  return Math.round(Number(fen ?? 0)) / 100;
}

/** 元 → 分（反向换算，用于后续把页面表单写回后端） */
export function yuanToFen(yuan?: number | null): number {
  return Math.round(Number(yuan ?? 0) * 100);
}

/** 解析 `YYYY-MM-DD`（可带时间后缀），失败返回 undefined */
function parseDate(value?: string | null): { y: number; m: number; d: number } | undefined {
  if (!value) return undefined;
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(value);
  if (!match) return undefined;
  const [, y = "0", m = "0", d = "0"] = match;
  return { y: Number(y), m: Number(m), d: Number(d) };
}

/** 解析 `HH:mm[:ss]`（兼容日期时间串），失败返回 undefined */
function parseClock(value?: string | null): { h: string; m: string; s: string } | undefined {
  if (!value) return undefined;
  const match = /(?:^|[ T])(\d{2}):(\d{2})(?::(\d{2}))?/.exec(value);
  if (!match) return undefined;
  const [, h = "00", m = "00", s = "00"] = match;
  return { h, m, s };
}

/** ISO-ish 字符串 → `YYYY-MM-DD`；无效返回 `"—"` */
export function dateLabel(value?: string | null): string {
  return parseDate(value) ? value!.slice(0, 10) : "—";
}

/** ISO-ish 字符串 → `HH:mm`；无效返回 `"—"` */
export function timeLabel(value?: string | null): string {
  const clock = parseClock(value);
  return clock ? `${clock.h}:${clock.m}` : "—";
}

/** ISO-ish 字符串 → `HH:mm:ss`；无效返回 `"—"` */
function clockLabel(value?: string | null): string {
  const clock = parseClock(value);
  return clock ? `${clock.h}:${clock.m}:${clock.s}` : "—";
}

/** ISO-ish 字符串 → `MM-DD HH:mm`；无效返回 `"—"` */
function monthDayTimeLabel(value?: string | null): string {
  const date = parseDate(value);
  const clock = parseClock(value);
  if (!date || !clock) return "—";
  return `${String(date.m).padStart(2, "0")}-${String(date.d).padStart(2, "0")} ${clock.h}:${clock.m}`;
}

/**
 * 年龄：按出生日期到基准日做「整年差」，闰年安全。
 * 比较 (月, 日) 而非天数：2 月 29 日出生的人在平年 2 月 28 日仍未满岁，3 月 1 日才满。
 * 出生日期解析失败时返回 0（页面仍需渲染数字）。
 */
export function ageFromBirth(birth?: string | null, at?: string | null): number {
  const born = parseDate(birth);
  const now = parseDate(at);
  if (!born || !now) return 0;
  let age = now.y - born.y;
  if (now.m < born.m || (now.m === born.m && now.d < born.d)) age -= 1;
  return Math.max(0, age);
}

const pad3 = (n: number) => String(n).padStart(3, "0");

/** 取第一条匹配记录（等价于 find，但把 `undefined` 收口在一处） */
function first<T>(list: T[] | null | undefined, predicate: (item: T) => boolean): T | undefined {
  return (list ?? []).find(predicate);
}

// ════════════════════════ 标签字典（枚举 → 中文） ════════════════════════

/** 后端 gender：F=女 / M=男；种子用 F/M */
export const GENDER_LABEL: Record<string, "F" | "M"> = { F: "F", M: "M" };

export const ABILITY_LABEL = ["自理", "轻度失能", "中度失能", "重度失能"];

/** 后端 subsidy_type：0=无 / 1=高龄 / 2=失能护理 / 3=政府购买服务 */
export const SUBSIDY_TYPE_LABEL = ["无", "高龄津贴", "失能护理补贴", "政府购买服务"];

/** 后端 living_arrange：0=独居 / 1=与配偶同住 / 2=与子女同住 / 3=子女异地 / 4=机构居住 */
export const LIVING_LABEL = ["独居", "与配偶同住", "与子女同住", "子女异地", "机构居住"];

/** 后端 main_supporter：0=子女 / 1=配偶 / 2=社会供养 */
export const SUPPORTER_LABEL = ["子女", "配偶", "社会供养"];

/**
 * 后端 service_status：0=待建档 / 1=在服务 / 2=暂停 / 3=终止。
 * 种子只有「在服务 / 待评估 / 停用」，这里把 0 收敛为「待评估」以复用页面的
 * 「待评估 / 已到期」筛选（该筛选同时看 `overdue`），2/3 保留各自的语义。
 */
export const SERVICE_STATUS_LABEL = ["待评估", "在服务", "暂停", "终止"];

/** 后端 category：1-6 六助；种子另有「关怀 / 护理 / 文娱」等扩展分类 */
export const ITEM_CATEGORY_LABEL = ["", "助餐", "助浴", "助洁", "助医", "助行", "助急"];

/** 后端 order.status：0待派/1已派/2已接/3服务中/4完成/5已结算/9取消 */
export const ORDER_STATUS_LABEL: Record<number, OrderStatus> = {
  0: "待派单",
  1: "已派单",
  2: "已接单",
  3: "服务中",
  4: "已完成",
  5: "已结算",
  9: "已取消",
};

/** 反向：种子状态 → 后端枚举（后续工单写回用） */
export const ORDER_STATUS_ENUM: Record<string, number> = {
  待派单: 0,
  已派单: 1,
  已接单: 2,
  服务中: 3,
  已完成: 4,
  已结算: 5,
  已取消: 9,
};

/** 后端 source：1=小程序 / 2=电话 / 3=网格员代办 / 4=一键呼叫 */
export const SOURCE_LABEL = ["", "小程序", "电话", "网格员代录", "一键呼叫"];

/** 后端 alert_type：1=SOS / 2=跌倒 / 3=体征异常 / 4=设备离线 */
export const ALERT_TYPE_LABEL = ["", "SOS 紧急呼叫", "跌倒检测", "体征异常", "设备离线"];

/**
 * 后端 alert.status：0=待响应 / 1=已响应 / 2=已处置 / 3=误报。
 * 种子用 待响应/处置中/已转派/已关闭 四态；「已响应」落到「处置中」，
 * 「已处置 / 误报」都视为闭环（页面以「已关闭」判断是否显示处置按钮）。
 * 种子特有的「已转派」在后端没有独立状态，远端模式下不会出现。
 */
export const ALERT_STATUS_LABEL: Record<number, AlertItem["status"]> = {
  0: "待响应",
  1: "处置中",
  2: "已关闭",
  3: "已关闭",
};

/** 反向：种子告警状态 → 后端枚举（近似映射，误报无法从标签还原为 3） */
export const ALERT_STATUS_ENUM: Record<string, number> = {
  待响应: 0,
  处置中: 1,
  已转派: 1,
  已关闭: 2,
};

/** 后端 complaint_type：1=服务态度 / 2=服务质量 / 3=超时 / 4=收费 / 5=其他 */
export const COMPLAINT_TYPE_LABEL = ["", "服务态度", "服务质量", "超时未到", "费用争议", "其他"];

/**
 * 后端 complaint.status：0=待受理 / 1=处理中 / 2=已办结 / 3=已回退。
 * 种子用 处理中/已完成/已驳回；「待受理」同样归入「处理中」，
 * 因为页面只在「处理中」时展示处置入口。
 */
export const COMPLAINT_STATUS_LABEL: Record<number, Complaint["status"]> = {
  0: "处理中",
  1: "处理中",
  2: "已完成",
  3: "已驳回",
};

export const COMPLAINT_STATUS_ENUM: Record<string, number> = {
  处理中: 1,
  已完成: 2,
  已驳回: 3,
};

/**
 * 后端 provider.status：0=正常 / 1=暂停 / 2=退出。
 * 种子用 正常/观察；「暂停」映射为「观察」（对应页面的 warning 样式），
 * 「退出」映射为「停用」（statusType 为 info）。
 */
export const PROVIDER_STATUS_LABEL = ["正常", "观察", "停用"];

/** 后端 caregiver.work_status：0=空闲 / 1=服务中 / 2=休假 / 3=离职 */
export const WORK_STATUS_LABEL = ["在岗", "在岗", "休假", "离职"];

/** 后端 caregiver.cert_level：1=初级 / 2=中级 / 3=高级 / 4=技师 */
export const CERT_LEVEL_LABEL = [
  "",
  "养老护理员初级",
  "养老护理员中级",
  "养老护理员高级",
  "养老护理员技师",
];

/** 后端 device_type：1=SOS按钮 / 2=手环 / 3=门磁 / 4=烟感 / 5=红外 */
export const DEVICE_TYPE_LABEL = ["", "SOS 按钮", "智能手环", "门磁", "烟感", "红外感应"];

/** 后端 family.relation：0=子女 / 1=配偶 / 2=其他亲属 / 3=监护人 / 4=邻里 */
export const FAMILY_RELATION_LABEL = ["子女", "配偶", "其他亲属", "监护人", "邻里"];

/** 后端 subsidy.audit_status：0=待审 / 1=通过 / 2=驳回 */
export const SUBSIDY_AUDIT_LABEL = ["待审", "通过", "驳回"];

/** 后端 order_log.event_type：1=创建 / 2=派单 / 3=接单 / 4=签到 / 5=签退 / 6=完成 / 7=取消 / 8=改派 */
export const ORDER_EVENT_LABEL = [
  "",
  "已下单",
  "已派单",
  "已接单",
  "服务中",
  "已签退",
  "已完成",
  "已取消",
  "已改派",
];

function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value));
}

/** 按标签反查枚举值（找不到返回 undefined，由调用方决定兜底） */
export function labelToEnum(
  map: Record<string, number>,
  label?: string | null
): number | undefined {
  if (!label) return undefined;
  return map[label];
}

// ════════════════════════ 地址 / 设备等拼接工具 ════════════════════════

/**
 * 住址展示串：楼栋 + 单元 + 门牌。后端三列均可空，全部为空时返回 `"—"`。
 * 例：`24号楼 3单元 724室`。
 */
export function addressLabel(addresses: AddressOut[] | null | undefined, elderId: string): string {
  const address = first(addresses, (item) => item.elder_id === elderId);
  if (!address) return "—";
  const parts = [address.building, address.unit_no, address.room_no]
    .map((part) => (part ?? "").trim())
    .filter(Boolean);
  return parts.length ? parts.join(" ") : "—";
}

/** 设备展示串：同一位老人的多台设备用 ` + ` 连接（与种子 `SOS 按钮 + 手环` 同形） */
export function deviceLabel(devices: DeviceOut[] | null | undefined, elderId: string): string {
  const names = (devices ?? [])
    .filter((device) => device.elder_id === elderId)
    .map((device) => DEVICE_TYPE_LABEL[device.device_type] ?? "")
    .filter(Boolean);
  return names.length ? [...new Set(names)].join(" + ") : "—";
}

/** 社区名 → 街道展示串（后端只有 street_code，没有街道名称） */
function streetOf(communityName: string | undefined, fallback: string): string {
  if (!communityName) return fallback;
  const match = /^(.+?街道)/.exec(communityName);
  return match?.[1] ?? fallback;
}

function communityOf(
  communities: CommunityOut[] | null | undefined,
  communityId: string | null | undefined
): CommunityOut | undefined {
  if (!communityId) return undefined;
  return first(communities, (item) => item.community_id === communityId);
}

// ════════════════════════ 老人 ════════════════════════

export interface ElderContext {
  /** 基准日（YYYY-MM-DD），用于算年龄与复评逾期 */
  today: string;
  communities?: CommunityOut[] | null;
  addresses?: AddressOut[] | null;
  devices?: DeviceOut[] | null;
  assessments?: AssessmentOut[] | null;
  families?: FamilyOut[] | null;
  subsidies?: SubsidyOut[] | null;
}

/**
 * 老人档案：`ElderOut` → `seed.Elder`。
 *
 * 派生字段（后端无直接字段）：
 * - `age`：由 `birth_date` 与 `today` 计算（闰年安全见 `ageFromBirth`）；
 * - `street` / `community`：由 `community_id` 关联社区名，街道从社区名前缀截取；
 * - `addr`：由 `addresses` 按 `elder_id` 关联，拼 楼栋+单元+门牌；
 * - `subsidyAmt`：取该老人最新一个月的补贴台账金额（元），无台账则 0；
 * - `family` / `familyPhone`：优先监护人，其次第一位家属；
 * - `device`：按 `elder_id` 关联设备类型名；
 * - `lastAssess` / `nextAssess`：取评估日期最新的一条，`overdue` 由 `next_date < today` 推出；
 * - `conditions`：复用档案备注 `remark`（后端没有独立的病史字段）；
 * - `tag`：后端无标签体系，固定为空数组（页面不消费）。
 */
export function adaptElder(dto: ElderOut, ctx: ElderContext): Elder {
  const community = communityOf(ctx.communities, dto.community_id);
  const familyList = (ctx.families ?? []).filter((item) => item.elder_id === dto.elder_id);
  const family = familyList.find((item) => item.is_guardian === 1) ?? familyList[0];
  const assessment = (ctx.assessments ?? [])
    .filter((item) => item.elder_id === dto.elder_id)
    .sort((a, b) =>
      a.assess_date < b.assess_date ? 1 : a.assess_date > b.assess_date ? -1 : 0
    )[0];
  const subsidy = (ctx.subsidies ?? [])
    .filter((item) => item.elder_id === dto.elder_id)
    .sort((a, b) =>
      a.subsidy_month < b.subsidy_month ? 1 : a.subsidy_month > b.subsidy_month ? -1 : 0
    )[0];
  const nextAssess = assessment?.next_date ? dateLabel(assessment.next_date) : "—";
  const ability = clamp(Number(dto.ability_level ?? 0), 0, 3);

  return {
    id: dto.elder_id,
    name: dto.name,
    gender: GENDER_LABEL[dto.gender] ?? "M",
    age: ageFromBirth(dto.birth_date, ctx.today),
    birth: dateLabel(dto.birth_date),
    phone: dto.phone ?? "—",
    street: streetOf(community?.community_name, community?.community_id ?? "—"),
    community: community?.community_name ?? "—",
    addr: addressLabel(ctx.addresses, dto.elder_id),
    living: LIVING_LABEL[dto.living_arrange] ?? "—",
    supporter: SUPPORTER_LABEL[dto.main_supporter] ?? "—",
    ability,
    subsidy: SUBSIDY_TYPE_LABEL[dto.subsidy_type] ?? "—",
    subsidyAmt: subsidy ? fenToYuan(subsidy.amount) : 0,
    family: family ? `${family.name}（${FAMILY_RELATION_LABEL[family.relation] ?? "家属"}）` : "—",
    familyPhone: family?.phone ?? "—",
    status: SERVICE_STATUS_LABEL[dto.service_status] ?? "—",
    tag: [],
    device: deviceLabel(ctx.devices, dto.elder_id),
    lastAssess: assessment?.assess_date ? dateLabel(assessment.assess_date) : "—",
    nextAssess,
    overdue: nextAssess !== "—" && nextAssess < ctx.today,
    ...(dto.remark ? { conditions: dto.remark } : {}),
  };
}

// ════════════════════════ 服务项目 ════════════════════════

/**
 * 服务项目：`ServiceItemOut` → `seed.ServiceItem`。
 * - `price` 分 → 元；
 * - `cap`（单项补贴封顶）后端没有该列，固定 0 表示不封顶；`hot` 无来源，置空。
 */
export function adaptServiceItem(dto: ServiceItemOut): ServiceItem {
  return {
    id: dto.item_id,
    name: dto.item_name,
    cat: ITEM_CATEGORY_LABEL[dto.category] ?? "其他",
    price: fenToYuan(dto.price),
    dur: dto.duration,
    subRate: Number(dto.subsidy_ratio ?? 0),
    cap: 0,
  };
}

// ════════════════════════ 服务商 ════════════════════════

export interface ProviderContext {
  caregivers?: CaregiverOut[] | null;
  credits?: CreditOut[] | null;
  orders?: OrderOut[] | null;
}

/**
 * 服务商：`ProviderOut` → `seed.Provider`。
 *
 * 派生字段（展示用）：
 * - `staff`：该服务商名下护理员数量；
 * - `ontime`：最新季度信用的 `on_time_rate / 100`（后端是百分数，种子是 0—1 小数）；
 * - `complaints`：最新季度信用的 `complaint_count`；
 * - `settled`：该服务商已结算工单（status=5）金额合计（分累加后换成元）；
 * - `score`：四维评分是页面展示用的拆分，后端只有总分与准时率，按
 *   `准时率 / 评级×20 / 100−投诉×4 / 信用分` 派生并夹在 0—100；
 * - `scope`：后端服务范围是逗号分隔，展示时换成顿号。
 */
export function adaptProvider(dto: ProviderOut, ctx: ProviderContext = {}): Provider {
  const staff = (ctx.caregivers ?? []).filter(
    (item) => item.provider_id === dto.provider_id
  ).length;
  const credit = (ctx.credits ?? [])
    .filter((item) => item.provider_id === dto.provider_id)
    .sort((a, b) => (a.quarter < b.quarter ? 1 : a.quarter > b.quarter ? -1 : 0))[0];
  const ontimeRate = Number(credit?.on_time_rate ?? 0);
  const rating = Number(dto.rating ?? 0);
  const complaints = credit?.complaint_count ?? 0;
  const settledFen = (ctx.orders ?? [])
    .filter((order) => order.provider_id === dto.provider_id && order.status === 5)
    .reduce((sum, order) => sum + Number(order.amount ?? 0), 0);

  return {
    id: dto.provider_id,
    name: dto.provider_name,
    credit: dto.credit_score,
    rating,
    scope: (dto.service_scope ?? "").split(",").filter(Boolean).join("、") || "—",
    staff,
    ontime: Math.round((ontimeRate / 100) * 1000) / 1000,
    complaints,
    status: PROVIDER_STATUS_LABEL[dto.status] ?? "—",
    license: dto.license_no,
    settled: fenToYuan(settledFen),
    quarter: credit?.quarter ?? "—",
    score: {
      ontime: clamp(Math.round(ontimeRate), 0, 100),
      quality: clamp(Math.round((rating / 5) * 100), 0, 100),
      complaint: clamp(100 - complaints * 4, 0, 100),
      credit: dto.credit_score,
    },
  };
}

// ════════════════════════ 护理员 ════════════════════════

export interface CaregiverContext {
  providers?: ProviderOut[] | null;
}

/**
 * 护理员：`CaregiverOut` → `seed.Caregiver`。
 *
 * 后端无「实时距离 / 评分 / 今日单量」，三者都只影响派单推荐排序：
 * - `dist` 置 0（未知，不虚构距离）；
 * - `rating` 取所属服务商的评级作为展示代理值（页面显示 `x.x ★`）；
 * - `today` 置 0（当日排班不在本表）。
 * `skills` 由 `skill_tags` 按逗号拆分；`cert` 由 `cert_level` 映射。
 */
export function adaptCaregiver(dto: CaregiverOut, ctx: CaregiverContext = {}): Caregiver {
  const provider = first(ctx.providers, (item) => item.provider_id === dto.provider_id);
  return {
    id: dto.caregiver_id,
    name: dto.name,
    provider: dto.provider_id,
    cert: CERT_LEVEL_LABEL[dto.cert_level] ?? "—",
    phone: dto.phone ?? "—",
    status: WORK_STATUS_LABEL[dto.work_status] ?? "—",
    dist: 0,
    rating: Number(provider?.rating ?? 0),
    today: 0,
    skills: (dto.skill_tags ?? "")
      .split(",")
      .map((tag) => tag.trim())
      .filter(Boolean),
  };
}

// ════════════════════════ 工单 ════════════════════════

export interface OrderContext {
  today: string;
  caregivers?: CaregiverOut[] | null;
  bills?: BillOut[] | null;
  logs?: OrderLogOut[] | null;
  addresses?: AddressOut[] | null;
}

/** 工单轨迹：`t_order_log` → `seed.OrderTrace`（按事件时间升序） */
export function adaptOrderTrace(dto: OrderLogOut, today: string): OrderTrace {
  const eventDate = dateLabel(dto.event_time);
  return {
    name: ORDER_EVENT_LABEL[dto.event_type] ?? "状态变更",
    // 同日只显示 HH:mm，跨日保留 MM-DD，避免长列表里时间无法对齐（与种子口径一致）
    time: eventDate === today ? timeLabel(dto.event_time) : monthDayTimeLabel(dto.event_time),
    desc: dto.remark ?? "",
    ...(dto.operator ? { operator: dto.operator } : {}),
  };
}

/**
 * 工单：`OrderOut` → `seed.Order`。
 *
 * 映射规则：
 * - `plan` 取 `plan_time` 的 `HH:mm`，`planDate` 取 `YYYY-MM-DD`（契约指定）；
 * - `created` 取 `created_time` 的 `HH:mm`（契约指定）；
 * - `caregiver` 由 `caregiver_id` 在护理员表中查到姓名，查不到返回 `""`（页面显示「待分配」）；
 * - `provider` 直接是 `provider_id`（页面用 `providerName()` 再查名称）；
 * - `pay` 由该工单的账单 `pay_status` 推出（1=已付，其余=未付），无账单按未付；
 * - `status` 是枚举映射；后端没有种子里的「已超时」状态，远端模式不会产生该值；
 * - `late` / `rate` 后端无字段，置空；
 * - `trace` 来自 `order-log`，按事件时间升序。
 */
export function adaptOrder(dto: OrderOut, ctx: OrderContext): Order {
  const caregiver = dto.caregiver_id
    ? first(ctx.caregivers, (item) => item.caregiver_id === dto.caregiver_id)
    : undefined;
  const bill = dto.order_id
    ? first(ctx.bills, (item) => item.order_id === dto.order_id)
    : undefined;
  const trace = (ctx.logs ?? [])
    .filter((log) => log.order_id === dto.order_id)
    .sort((a, b) => (a.event_time < b.event_time ? -1 : a.event_time > b.event_time ? 1 : 0))
    .map((log) => adaptOrderTrace(log, ctx.today));

  return {
    id: dto.order_id,
    elderId: dto.elder_id,
    itemId: dto.item_id,
    provider: dto.provider_id ?? "",
    caregiver: caregiver?.name ?? "",
    plan: timeLabel(dto.plan_time),
    status: ORDER_STATUS_LABEL[dto.status] ?? "待派单",
    pay: bill?.pay_status === 1 ? "已付" : "未付",
    amount: fenToYuan(dto.amount),
    subsidy: fenToYuan(dto.subsidy_amount),
    self: fenToYuan(dto.self_amount),
    created: timeLabel(dto.created_time),
    planDate: dateLabel(dto.plan_time),
    source: SOURCE_LABEL[dto.source] ?? "—",
    addr: addressLabel(ctx.addresses, dto.elder_id),
    trace,
    ...(dto.cancel_reason ? { remark: dto.cancel_reason } : {}),
  };
}

// ════════════════════════ 告警 ════════════════════════

export interface AlertContext {
  devices?: DeviceOut[] | null;
  addresses?: AddressOut[] | null;
}

/**
 * 告警：`AlertOut` → `seed.AlertItem`。
 *
 * - `type` 由 `alert_type` 映射中文标签；`level` 保持 1—4（页面按数值着色）；
 * - `time` 取触发时刻 `HH:mm`（页面会拿它与演示时钟实时算等待时长）；
 * - `resp` 由响应时间 + 响应人拼出，未响应为 `""`；
 * - `elapsed` 为「触发 → 响应」的秒数（未响应 0），页面运行时会重新计算；
 * - `trace` 由生命周期派生，最多 2 条：触发一条、响应一条。
 */
export function adaptAlert(dto: AlertOut, ctx: AlertContext = {}): AlertItem {
  const device = dto.device_id
    ? first(ctx.devices, (item) => item.device_id === dto.device_id)
    : undefined;
  const deviceName = (device && DEVICE_TYPE_LABEL[device.device_type]) || (dto.device_id ?? "—");
  const type = ALERT_TYPE_LABEL[dto.alert_type] ?? "设备告警";
  const trace: [string, string][] = [
    [clockLabel(dto.trigger_time), `${type}上报（设备 ${deviceName}）`],
  ];
  if (dto.resp_time) {
    trace.push([
      clockLabel(dto.resp_time),
      `${dto.handler ?? "调度员"}响应${dto.result ? `：${dto.result}` : ""}`,
    ]);
  }

  return {
    id: dto.alert_id,
    elderId: dto.elder_id,
    device: deviceName,
    type,
    level: clamp(Number(dto.alert_level ?? 1), 1, 4) as AlertItem["level"],
    time: timeLabel(dto.trigger_time),
    elapsed: responseSeconds(dto.trigger_time, dto.resp_time),
    status: ALERT_STATUS_LABEL[dto.status] ?? "已关闭",
    resp: dto.resp_time ? `${timeLabel(dto.resp_time)} ${dto.handler ?? ""}`.trim() : "",
    result: dto.result ?? "",
    addr: addressLabel(ctx.addresses, dto.elder_id),
    trace,
  };
}

/** 触发 → 响应 的秒数（解析失败返回 0） */
function responseSeconds(trigger?: string | null, resp?: string | null): number {
  if (!trigger || !resp) return 0;
  const start = Date.parse(trigger.replace(" ", "T"));
  const end = Date.parse(resp.replace(" ", "T"));
  if (Number.isNaN(start) || Number.isNaN(end)) return 0;
  return Math.max(0, Math.round((end - start) / 1000));
}

// ════════════════════════ 投诉 ════════════════════════

export interface ComplaintContext {
  orders?: OrderOut[] | null;
  visits?: VisitOut[] | null;
}

/**
 * 投诉：`ComplaintOut` → `seed.Complaint`。
 *
 * 派生字段：
 * - `provider`：投诉单本身不存服务商，由关联工单 `order_id` 反查；
 * - `level`：后端没有投诉级别，按类型派生（超时 / 收费视为「较重」，其余「一般」），
 *   仅用于列表标签着色；
 * - `time`：取受理时间 `created_time` 的 `MM-DD HH:mm`；
 * - `visit`：取该工单最近一条回访记录的结果；`reply` 即 `handle_result`。
 */
export function adaptComplaint(dto: ComplaintOut, ctx: ComplaintContext = {}): Complaint {
  const order = dto.order_id
    ? first(ctx.orders, (item) => item.order_id === dto.order_id)
    : undefined;
  const visit = dto.order_id
    ? (ctx.visits ?? [])
        .filter((item) => item.order_id === dto.order_id)
        .sort((a, b) => (a.visit_time < b.visit_time ? 1 : a.visit_time > b.visit_time ? -1 : 0))[0]
    : undefined;

  return {
    id: dto.complaint_id,
    orderId: dto.order_id ?? "—",
    elderId: dto.elder_id,
    provider: order?.provider_id ?? "",
    type: COMPLAINT_TYPE_LABEL[dto.complaint_type] ?? "其他",
    content: dto.content,
    time: monthDayTimeLabel(dto.created_time),
    level: dto.complaint_type === 3 || dto.complaint_type === 4 ? "较重" : "一般",
    status: COMPLAINT_STATUS_LABEL[dto.status] ?? "处理中",
    owner: dto.handler ?? "—",
    visit: visit ? `${monthDayTimeLabel(visit.visit_time)} 回访：${visit.visit_result ?? "—"}` : "",
    reply: dto.handle_result ?? "",
  };
}

// ════════════════════════ 补贴台账 ════════════════════════

/**
 * 补贴台账：`SubsidyOut` → `seed.Subsidy`。
 *
 * ⚠️ `used` 与 `status` 是**展示用派生值**：
 * - 后端只记「应补金额 / 审核状态」，没有「已核销金额」字段，`used` 恒为 0；
 * - `status` 由 `audit_status` 映射为 待审 / 通过 / 驳回（种子里的「已核销 / 部分核销」
 *   属于资金执行态，远端模式下无法得知，故不出现）。
 * `id` 用 `SB-<yyyymm>-<主键>` 拼装，保证列表 `row-key` 唯一。
 */
export function adaptSubsidy(dto: SubsidyOut): Subsidy {
  const month = dto.subsidy_month || "—";
  return {
    id: `SB-${month.replace("-", "")}-${pad3(dto.id)}`,
    elderId: dto.elder_id,
    type: SUBSIDY_TYPE_LABEL[dto.subsidy_type] ?? "—",
    month,
    amount: fenToYuan(dto.amount),
    used: 0,
    status: SUBSIDY_AUDIT_LABEL[dto.audit_status] ?? "待审",
    orderId: dto.order_id ?? "—",
  };
}

// ════════════════════════ 审计 ════════════════════════

/**
 * 审计日志：`/system/log/operation` → `seed.AuditRow`。
 *
 * 操作日志没有「角色」列，`role` 置 `"—"`；`action` 取 `description`（后端由路由摘要生成），
 * 缺失时回退为「方法 + 路径」；`result` 按 `status`（0=成功）映射。
 */
export function adaptAudit(dto: OperationLogOut): AuditRow {
  const action = dto.description?.trim() || `${dto.request_method} ${dto.request_path}`;
  return {
    time: clockLabel(dto.created_time),
    user: dto.username || "—",
    role: "—",
    action,
    target: dto.request_path || "—",
    ip: dto.request_ip || "—",
    result: dto.status === 0 || dto.status == null ? "成功" : "失败",
    ...(dto.description ? { detail: dto.description } : {}),
  };
}

// ════════════════════════ 快照 → 页面状态 ════════════════════════

/** 后端全量快照（`/all` 接口 + 操作日志一页） */
export interface RemoteSnapshot {
  communities?: CommunityOut[] | null;
  elders?: ElderOut[] | null;
  families?: FamilyOut[] | null;
  addresses?: AddressOut[] | null;
  assessments?: AssessmentOut[] | null;
  devices?: DeviceOut[] | null;
  alerts?: AlertOut[] | null;
  providers?: ProviderOut[] | null;
  caregivers?: CaregiverOut[] | null;
  items?: ServiceItemOut[] | null;
  priceRules?: PriceRuleOut[] | null;
  orders?: OrderOut[] | null;
  orderLogs?: OrderLogOut[] | null;
  bills?: BillOut[] | null;
  subsidies?: SubsidyOut[] | null;
  complaints?: ComplaintOut[] | null;
  visits?: VisitOut[] | null;
  credits?: CreditOut[] | null;
  audit?: OperationLogOut[] | null;
}

/** 可被远端数据替换的页面状态片段（其余字段保持种子值） */
export interface RemoteData {
  elders: Elder[];
  items: ServiceItem[];
  providers: Provider[];
  caregivers: Caregiver[];
  orders: Order[];
  alerts: AlertItem[];
  complaints: Complaint[];
  subsidies: Subsidy[];
  audit: AuditRow[];
  ruleVersion: string;
}

/**
 * 全量适配入口：把一次后端快照转换成 `ylms` 的可覆盖字段。
 *
 * 纯函数：不读全局状态、不写 localStorage、不抛异常（空快照 → 空数组）。
 * 基准日由调用方传入（通常沿用种子的 `ylms.today`），保证同一快照多次适配结果一致。
 */
export function adaptSnapshot(snapshot: RemoteSnapshot, today: string): RemoteData {
  const communities = snapshot.communities ?? [];
  const providers = snapshot.providers ?? [];
  const caregivers = snapshot.caregivers ?? [];
  const credits = snapshot.credits ?? [];
  const orders = snapshot.orders ?? [];
  const bills = snapshot.bills ?? [];
  const logs = snapshot.orderLogs ?? [];
  const addresses = snapshot.addresses ?? [];
  const items = snapshot.items ?? [];
  const subsidies = snapshot.subsidies ?? [];
  const families = snapshot.families ?? [];
  const assessments = snapshot.assessments ?? [];
  const devices = snapshot.devices ?? [];
  const visits = snapshot.visits ?? [];
  const complaints = snapshot.complaints ?? [];

  const elderContext: ElderContext = {
    today,
    communities,
    addresses,
    devices,
    assessments,
    families,
    subsidies,
  };
  const providerContext: ProviderContext = { caregivers, credits, orders };
  const orderContext: OrderContext = { today, caregivers, bills, logs, addresses };

  // 价格规则取生效日期最新的一条作为「当前规则版本」
  const latestRule = [...(snapshot.priceRules ?? [])].sort((a, b) =>
    a.effective_date < b.effective_date ? 1 : a.effective_date > b.effective_date ? -1 : 0
  )[0];

  return {
    elders: (snapshot.elders ?? []).map((dto) => adaptElder(dto, elderContext)),
    items: items.map(adaptServiceItem),
    providers: providers.map((dto) => adaptProvider(dto, providerContext)),
    caregivers: caregivers.map((dto) => adaptCaregiver(dto, { providers })),
    orders: orders.map((dto) => adaptOrder(dto, orderContext)),
    alerts: (snapshot.alerts ?? []).map((dto) => adaptAlert(dto, { devices, addresses })),
    complaints: complaints.map((dto) => adaptComplaint(dto, { orders, visits })),
    subsidies: subsidies.map(adaptSubsidy),
    audit: (snapshot.audit ?? []).map(adaptAudit),
    ruleVersion: latestRule?.rule_version ?? "—",
  };
}
