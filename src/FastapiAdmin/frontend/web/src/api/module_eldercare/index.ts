/**
 * 居家养老业务域 —— 接口出口。
 *
 * 21 个模块均为后端生成的标准 CRUD 形态，差异只有「路由前缀」与「业务码字段」，
 * 因此统一由 `createEldercareApi` 构造；本文件只做模块清单声明。
 *
 * 使用示例：
 * ```ts
 * const { data } = await EldercareAPI.elder.list({ page_no: 1, page_size: 100 });
 * const elders = data.data?.items ?? [];
 * ```
 */
import { request } from "@utils";
import { createEldercareApi, type EldercareRequestOptions } from "./base";
import { StatsAPI } from "./stats";
import type {
  AddressOut,
  AlertOut,
  AssessmentOut,
  BillOut,
  CaregiverOut,
  CommunityOut,
  ComplaintOut,
  CreditOut,
  DeviceEventOut,
  DeviceOut,
  ElderOut,
  FamilyOut,
  OperationLogOut,
  OperationLogPageQuery,
  OrderLogOut,
  OrderOut,
  PaymentOut,
  PriceRuleOut,
  ProviderOut,
  ServiceItemOut,
  SubsidyOut,
  SupervisionOut,
  VisitOut,
} from "./types";

// ──────── 21 个业务模块 ────────

export const CommunityAPI = createEldercareApi<CommunityOut>({
  path: "community",
  codeField: "community_id",
});

export const ElderAPI = createEldercareApi<ElderOut>({
  path: "elder",
  codeField: "elder_id",
});

/** 家属联系人没有业务码（主键即 id） */
export const FamilyAPI = createEldercareApi<FamilyOut>({ path: "family" });

export const AddressAPI = createEldercareApi<AddressOut>({
  path: "address",
  codeField: "address_id",
});

export const AssessmentAPI = createEldercareApi<AssessmentOut>({
  path: "assessment",
  codeField: "assess_id",
});

export const DeviceAPI = createEldercareApi<DeviceOut>({
  path: "device",
  codeField: "device_id",
});

/** 设备事件没有业务码 */
export const DeviceEventAPI = createEldercareApi<DeviceEventOut>({ path: "device-event" });

export const AlertAPI = createEldercareApi<AlertOut>({
  path: "alert",
  codeField: "alert_id",
});

export const ProviderAPI = createEldercareApi<ProviderOut>({
  path: "provider",
  codeField: "provider_id",
});

export const CaregiverAPI = createEldercareApi<CaregiverOut>({
  path: "caregiver",
  codeField: "caregiver_id",
});

export const ServiceItemAPI = createEldercareApi<ServiceItemOut>({
  path: "service-item",
  codeField: "item_id",
});

/** 计费规则无业务码（`rule_version` 非唯一，一行 = 版本×项目×补贴类型） */
export const PriceRuleAPI = createEldercareApi<PriceRuleOut>({ path: "price-rule" });

export const OrderAPI = createEldercareApi<OrderOut>({
  path: "order",
  codeField: "order_id",
});

/** 工单轨迹无业务码 */
export const OrderLogAPI = createEldercareApi<OrderLogOut>({ path: "order-log" });

export const BillAPI = createEldercareApi<BillOut>({
  path: "bill",
  codeField: "bill_id",
});

/** 支付流水无业务码 */
export const PaymentAPI = createEldercareApi<PaymentOut>({ path: "payment" });

/** 补贴台账无业务码 */
export const SubsidyAPI = createEldercareApi<SubsidyOut>({ path: "subsidy" });

export const ComplaintAPI = createEldercareApi<ComplaintOut>({
  path: "complaint",
  codeField: "complaint_id",
});

/** 回访记录无业务码 */
export const VisitAPI = createEldercareApi<VisitOut>({ path: "visit" });

/** 信用评分无业务码（服务商×季度） */
export const CreditAPI = createEldercareApi<CreditOut>({ path: "credit" });

/** 监管检查无业务码 */
export const SupervisionAPI = createEldercareApi<SupervisionOut>({ path: "supervision" });

// ──────── 系统操作日志（审计页） ────────

const AUDIT_PATH = "/system/log/operation";

/**
 * 审计页使用的操作日志接口。
 *
 * 复用框架 `/system/log/operation/list`（无构建期契约变化），返回结构与
 * `PageResult<OperationLogOut>` 一致；本模块放在 elercare 目录下是因为只有
 * 居家养老审计页消费它，避免 `module_system` 里出现跨模块用途的导出。
 */
export const AuditAPI = {
  list(query?: OperationLogPageQuery, options?: EldercareRequestOptions) {
    return request<ApiResponse<PageResult<OperationLogOut>>>({
      url: `${AUDIT_PATH}/list`,
      method: "get",
      params: query,
      ...(options?.silent ? { showErrorMessage: false } : {}),
    });
  },

  detail(id: number) {
    return request<ApiResponse<OperationLogOut>>({
      url: `${AUDIT_PATH}/detail/${id}`,
      method: "get",
    });
  },
};

// ──────── 汇总出口 ────────

export const EldercareAPI = {
  community: CommunityAPI,
  elder: ElderAPI,
  family: FamilyAPI,
  address: AddressAPI,
  assessment: AssessmentAPI,
  device: DeviceAPI,
  deviceEvent: DeviceEventAPI,
  alert: AlertAPI,
  provider: ProviderAPI,
  caregiver: CaregiverAPI,
  serviceItem: ServiceItemAPI,
  priceRule: PriceRuleAPI,
  order: OrderAPI,
  orderLog: OrderLogAPI,
  bill: BillAPI,
  payment: PaymentAPI,
  subsidy: SubsidyAPI,
  complaint: ComplaintAPI,
  visit: VisitAPI,
  credit: CreditAPI,
  supervision: SupervisionAPI,
  audit: AuditAPI,
  stats: StatsAPI,
};

export default EldercareAPI;

export * from "./base";
export * from "./stats";
export * from "./types";
