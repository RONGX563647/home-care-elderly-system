/**
 * 居家养老业务 API（H5 演示端只读为主）
 *
 * 路由前缀 `/eldercare`，与后端 `app/modules/eldercare/<module>/controller.py` 对齐：
 * - `GET  /eldercare/<slug>/list`                  分页列表
 * - `GET  /eldercare/<slug>/all`                   全量列表
 * - `GET  /eldercare/<slug>/detail-by-code/<code>` 按业务码取详情（仅编码类模块提供）
 * - `POST /eldercare/<slug>/create`                新建
 * - `PUT  /eldercare/<slug>/update/{id}`           更新
 * - `GET  /eldercare/stats/overview`               工作台总览
 *
 * 说明（与既有 module_system 的差异）：
 * 1. 查询参数必须放进 `params` 配置项。alova 的 `Get(url, config)` 第二参是
 *    **请求配置**，不是查询串；直接传 `{ page_no: 1 }` 不会拼进 URL。
 * 2. 该域全部接口需要登录态，演示端无 token 时由 `@/ylms/api.ts` 提前短路，
 *    不会触发 http 层的「未登录」跳转。
 * 3. 业务时间字段为 `YYYY-MM-DD HH:mm:ss` 字符串，金额字段单位为「分」。
 */
import type {
  AddressDto,
  AlertDto,
  AssessmentDto,
  BillDto,
  CaregiverDto,
  CommunityDto,
  DeviceDto,
  EldercareCreate,
  EldercareListParams,
  ElderDto,
  FamilyDto,
  OrderDto,
  OrderLogDto,
  OverviewDto,
  PaymentDto,
  ProviderDto,
  ServiceItemDto,
  SubsidyDto,
} from './types'
import { http } from '@/http'

const ELDERCARE_BASE = '/eldercare'

/** 查询参数放 `params`，由 alova 拼到 URL 上（见文件头说明） */
type Query = Record<string, any>

/**
 * 生成一组标准 CRUD 方法。
 *
 * `codeKey` 为业务码字段名；无 `detail-by-code` 路由的模块（family / order-log /
 * payment / subsidy 等）传空串，此时只提供 id 详情。
 */
function createModuleApi<T, C = EldercareCreate<T>>(slug: string, codeKey = '') {
  const base = `${ELDERCARE_BASE}/${slug}`
  return {
    /** 分页列表 */
    getPage(params?: EldercareListParams<T>) {
      return http.Get<PageResult<T>>(`${base}/list`, { params: (params ?? {}) as Query })
    },
    /**
     * 全量列表（H5 演示端数据量可控，统一走 all 避免翻页）。
     *
     * `silent` 用于数据水合：后端未启动 / 无权限时由调用方降级到种子数据，
     * 不应弹出全局错误提示，更不能触发登录跳转。
     */
    getAll(params?: EldercareListParams<T>, silent = false) {
      return http.Get<T[]>(`${base}/all`, {
        params: (params ?? {}) as Query,
        ...(silent ? { meta: { silent: true } } : {}),
      })
    },
    /** 按主键取详情；关闭缓存，避免详情页读到旧数据 */
    getDetail(id: number) {
      const method = http.Get<T>(`${base}/detail/${id}`)
      method.config.cacheFor = 0
      return method
    },
    /** 按业务码取详情（仅编码类模块） */
    getByCode(code: string) {
      if (!codeKey)
        throw new Error(`[eldercare] ${slug} 不支持按业务码查询`)
      const method = http.Get<T>(`${base}/detail-by-code/${code}`)
      method.config.cacheFor = 0
      return method
    },
    /** 新建 */
    create(data: C): Promise<T> {
      return http.Post<T>(`${base}/create`, data as Record<string, any>)
    },
    /** 按主键更新（PATCH 语义，只提交差异字段） */
    update(id: number, data: Partial<C>): Promise<T> {
      return http.Put<T>(`${base}/update/${id}`, data as Record<string, any>)
    },
  }
}

/** 老人档案 */
export const ElderAPI = createModuleApi<ElderDto>('elder', 'elder_id')
/** 服务工单 */
export const OrderAPI = createModuleApi<OrderDto>('order', 'order_id')
/** 工单轨迹（分区表，无 detail-by-code） */
export const OrderLogAPI = createModuleApi<OrderLogDto>('order-log')
/** 预警记录 */
export const AlertAPI = createModuleApi<AlertDto>('alert', 'alert_id')
/** 服务项目 */
export const ServiceItemAPI = createModuleApi<ServiceItemDto>('service-item', 'item_id')
/** 服务商 */
export const ProviderAPI = createModuleApi<ProviderDto>('provider', 'provider_id')
/** 服务人员 */
export const CaregiverAPI = createModuleApi<CaregiverDto>('caregiver', 'caregiver_id')
/** 账单 */
export const BillAPI = createModuleApi<BillDto>('bill', 'bill_id')
/** 支付流水 */
export const PaymentAPI = createModuleApi<PaymentDto>('payment')
/** 补贴台账 */
export const SubsidyAPI = createModuleApi<SubsidyDto>('subsidy')
/** 家属联系人 */
export const FamilyAPI = createModuleApi<FamilyDto>('family')
/** 住址网格 */
export const AddressAPI = createModuleApi<AddressDto>('address', 'address_id')
/** 能力评估 */
export const AssessmentAPI = createModuleApi<AssessmentDto>('assessment', 'assess_id')
/** 社区网格（只读辅助） */
export const CommunityAPI = createModuleApi<CommunityDto>('community', 'community_id')
/** 智能设备（只读辅助） */
export const DeviceAPI = createModuleApi<DeviceDto>('device', 'device_id')

/** 统计报表（只读） */
export const StatsAPI = {
  /** 工作台总览：老人 / 工单 / 预警 / 护理员 / 服务商 / 近 7 天工单量 */
  overview(): Promise<OverviewDto> {
    return http.Get<OverviewDto>(`${ELDERCARE_BASE}/stats/overview`, { meta: { silent: true } })
  },
}

/**
 * 支付结清：后端没有单独的「支付」路由，账单支付即把 `pay_status` 改为 1。
 * 使用账单主键 id（非 bill_id 业务码，路由为 `/update/{id}`）。
 */
export async function payBill(id: number, data: { pay_channel?: number, pay_time?: string } = {}): Promise<BillDto> {
  return http.Put<BillDto>(`${ELDERCARE_BASE}/bill/update/${id}`, { pay_status: 1, ...data })
}
