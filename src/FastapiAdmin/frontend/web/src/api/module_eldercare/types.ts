/**
 * 居家养老业务域 —— 后端 DTO 类型（与 `backend/app/modules/eldercare/<模块>` 下的
 * `schema.py` 中 `*OutSchema` 一一对应）。
 *
 * 约定（容错口径，来自后端 Pydantic 配置）：
 * - 金额字段一律为「分」（int），前端展示前需 `/100`；
 * - `Decimal` 字段（`subsidy_ratio` / `rating` / `on_time_rate`）在 JSON 中可能是
 *   number 也可能是 string（取决于序列化路径），因此统一声明为 `Decimalish`；
 * - `date` 序列化为 `YYYY-MM-DD`，`datetime` 序列化为 `YYYY-MM-DD HH:mm:ss`；
 * - 时间范围查询为平铺 GET 参数 `field=[start, end]`（由 `BaseQueryParam` 解析）。
 *
 * 本文件只放类型，不放请求实现（见 `base.ts` / `index.ts`）。
 */

/** Decimal 字段的 JSON 容错类型 */
export type Decimalish = number | string;

/** 分页查询参数：分页 + 时间范围 + 关键字 + 任意等值过滤字段 */
export interface EldercarePageQuery extends PageQuery {
  /** 跨列 OR 模糊检索（后端各模块 `search_columns` 决定覆盖列） */
  keyword?: string;
  [field: string]: unknown;
}

/** 全量查询参数：无分页，仅过滤字段 */
export type EldercareFilterQuery = Record<string, unknown>;

/** 所有业务表共有的审计字段（`EldercareOutSchema`） */
export interface EldercareOutBase {
  id: number;
  created_time?: string | null;
  updated_time?: string | null;
  is_deleted?: boolean;
  deleted_time?: string | null;
}

/** 社区网格 */
export interface CommunityOut extends EldercareOutBase {
  community_id: string;
  community_name: string;
  street_code: string;
  grid_code: string;
  lng?: number | null;
  lat?: number | null;
  elder_count: number;
  status: number;
}

/** 老人档案 */
export interface ElderOut extends EldercareOutBase {
  elder_id: string;
  name: string;
  gender: string;
  birth_date: string;
  id_card: string;
  phone?: string | null;
  ability_level: number;
  subsidy_type: number;
  living_arrange: number;
  main_supporter: number;
  community_id?: string | null;
  service_status: number;
  archive_date?: string | null;
  remark?: string | null;
}

/** 家属联系人 */
export interface FamilyOut extends EldercareOutBase {
  elder_id: string;
  name: string;
  relation: number;
  phone: string;
  is_guardian: number;
  is_emergency: number;
  address?: string | null;
}

/** 住址网格 */
export interface AddressOut extends EldercareOutBase {
  address_id: string;
  elder_id: string;
  community_id: string;
  grid_code: string;
  building?: string | null;
  unit_no?: string | null;
  room_no?: string | null;
  lng?: number | null;
  lat?: number | null;
}

/** 能力评估 */
export interface AssessmentOut extends EldercareOutBase {
  assess_id: string;
  elder_id: string;
  assess_date: string;
  next_date?: string | null;
  adl_score: number;
  iadl_score: number;
  level: number;
  assessor: string;
  assess_org?: string | null;
  status: number;
  remark?: string | null;
}

/** 智能设备 */
export interface DeviceOut extends EldercareOutBase {
  device_id: string;
  elder_id?: string | null;
  device_type: number;
  device_sn: string;
  vendor?: string | null;
  install_date?: string | null;
  online_status: number;
  last_online?: string | null;
  battery?: number | null;
  status: number;
}

/** 设备事件 */
export interface DeviceEventOut extends EldercareOutBase {
  device_id: string;
  event_time: string;
  event_type: number;
  payload?: Record<string, unknown> | null;
}

/** 预警记录 */
export interface AlertOut extends EldercareOutBase {
  alert_id: string;
  elder_id: string;
  device_id?: string | null;
  alert_type: number;
  alert_level: number;
  trigger_time: string;
  resp_time?: string | null;
  handler?: string | null;
  result?: string | null;
  status: number;
}

/** 服务商 */
export interface ProviderOut extends EldercareOutBase {
  provider_id: string;
  provider_name: string;
  license_no: string;
  service_scope: string;
  contact_name?: string | null;
  contact_phone?: string | null;
  address?: string | null;
  rating: Decimalish;
  credit_score: number;
  status: number;
}

/** 服务人员（护理员） */
export interface CaregiverOut extends EldercareOutBase {
  caregiver_id: string;
  provider_id: string;
  name: string;
  gender: string;
  phone: string;
  cert_no?: string | null;
  cert_level: number;
  skill_tags?: string | null;
  work_status: number;
}

/** 服务项目 */
export interface ServiceItemOut extends EldercareOutBase {
  item_id: string;
  item_name: string;
  category: number;
  unit: string;
  duration: number;
  price: number;
  subsidy_ratio: Decimalish;
  status: number;
}

/** 计费规则 */
export interface PriceRuleOut extends EldercareOutBase {
  rule_version: string;
  item_id: string;
  subsidy_type: number;
  price: number;
  subsidy_ratio: Decimalish;
  effective_date: string;
  expire_date?: string | null;
  status: number;
}

/** 服务工单 */
export interface OrderOut extends EldercareOutBase {
  order_id: string;
  elder_id: string;
  item_id: string;
  provider_id?: string | null;
  caregiver_id?: string | null;
  plan_time: string;
  start_time?: string | null;
  end_time?: string | null;
  status: number;
  amount: number;
  subsidy_amount: number;
  self_amount: number;
  rule_version?: string | null;
  source: number;
  creator?: string | null;
  cancel_reason?: string | null;
}

/** 工单轨迹 */
export interface OrderLogOut extends EldercareOutBase {
  order_id: string;
  event_time: string;
  event_type: number;
  operator?: string | null;
  from_status?: number | null;
  to_status?: number | null;
  lng?: number | null;
  lat?: number | null;
  photo_url?: string | null;
  remark?: string | null;
}

/** 账单 */
export interface BillOut extends EldercareOutBase {
  bill_id: string;
  order_id: string;
  elder_id: string;
  total_amt: number;
  subsidy_amt: number;
  self_amt: number;
  pay_status: number;
  pay_time?: string | null;
  pay_channel?: number | null;
  settle_date?: string | null;
}

/** 支付流水 */
export interface PaymentOut extends EldercareOutBase {
  bill_id: string;
  pay_channel: number;
  pay_amt: number;
  trade_no?: string | null;
  pay_time: string;
  status: number;
}

/** 补贴台账 */
export interface SubsidyOut extends EldercareOutBase {
  elder_id: string;
  order_id?: string | null;
  subsidy_type: number;
  subsidy_month: string;
  amount: number;
  audit_status: number;
  auditor?: string | null;
  audit_time?: string | null;
}

/** 投诉工单 */
export interface ComplaintOut extends EldercareOutBase {
  complaint_id: string;
  order_id?: string | null;
  elder_id: string;
  complaint_type: number;
  content: string;
  channel: number;
  status: number;
  handler?: string | null;
  handle_result?: string | null;
  handle_time?: string | null;
}

/** 回访记录 */
export interface VisitOut extends EldercareOutBase {
  order_id: string;
  elder_id: string;
  visit_type: number;
  visit_time: string;
  visitor?: string | null;
  satisfaction?: number | null;
  visit_result?: string | null;
}

/** 信用评分 */
export interface CreditOut extends EldercareOutBase {
  provider_id: string;
  quarter: string;
  score: number;
  order_count: number;
  complaint_count: number;
  on_time_rate: Decimalish;
  deduct_reason?: string | null;
  rank_no?: number | null;
}

/** 监管检查 */
export interface SupervisionOut extends EldercareOutBase {
  provider_id: string;
  check_type: number;
  check_date: string;
  inspector: string;
  result: number;
  issue_desc?: string | null;
  rectify_date?: string | null;
  status: number;
}

/** 操作日志（`/system/log/operation`，审计页使用） */
export interface OperationLogOut {
  id: number;
  username: string;
  status?: number | null;
  description?: string | null;
  request_path: string;
  request_method: string;
  request_payload?: Record<string, unknown> | string | null;
  response_code: number;
  response_json?: Record<string, unknown> | string | null;
  process_time?: string | null;
  request_ip?: string | null;
  created_time?: string | null;
}

/** 操作日志分页查询 */
export interface OperationLogPageQuery extends PageQuery, UserByQueryParams {
  request_path?: string;
  request_method?: string;
  username?: string;
  status?: number;
  request_ip?: string;
}

// ──────── 统计（`/eldercare/stats/*`） ────────

/** 总览 */
export interface StatsOverview {
  today: string;
  elder: { total: number; in_service: number };
  order: {
    total: number;
    unpaid: number;
    by_status: { status: number; label: string; count: number }[];
  };
  alert: { total: number; open: number; overtime: number };
  caregiver: { total: number; on_duty: number };
  provider: { total: number; active: number };
  week: { labels: string[]; counts: number[] };
  pending_settle: number;
}

/** 结算汇总 */
export interface StatsSettle {
  month: string;
  totals: { orders: number; amount: number; subsidy: number; self: number };
  rows: {
    provider_id: string;
    provider_name: string;
    orders: number;
    amount: number;
    subsidy: number;
    self: number;
    status: string;
  }[];
}

/** 对账结果 */
export interface StatsReconcile {
  month: string;
  checks: {
    key: string;
    label: string;
    total: number;
    passed: number;
    failed: number;
    ok: boolean;
  }[];
  discrepancies: {
    kind: string;
    order_id?: string | null;
    bill_id?: string | null;
    payment_id?: string | null;
    expected: number;
    actual: number;
    detail: string;
  }[];
}

/** 运营报表 */
export interface StatsReport {
  start: string;
  end: string;
  order: {
    total: number;
    amount: number;
    subsidy: number;
    self: number;
    by_category: { category: number; label: string; count: number; amount: number }[];
    by_status: { status: number; label: string; count: number }[];
  };
  alert: { total: number; avg_response_minutes: number; overtime: number };
  provider: {
    provider_id: string;
    provider_name: string;
    score: number;
    orders: number;
    amount: number;
  }[];
  months: { month: string; orders: number; amount: number }[];
}
