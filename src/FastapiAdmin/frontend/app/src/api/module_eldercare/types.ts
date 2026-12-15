/**
 * 居家养老业务域 —— 前端数据契约
 *
 * 与后端 `app/modules/eldercare/<module>/schema.py` 的 `*OutSchema` 一一对应（snake_case）。
 * 后端金额字段单位一律为「分」，由 `@/ylms/api.ts` 在映射层统一换算为「元」；
 * 本文件只描述接口原样，不做任何单位转换。
 *
 * 审计字段（id / created_time / updated_time / is_deleted / deleted_time）由
 * 全局 `BaseType` 提供，与既有 module_system 的写法保持一致。
 */

/** 业务主键与审计字段（后端 `EldercareOutSchema`） */
export type EldercareAudited = BaseType

/** 列表分页查询参数：业务字段 + 分页 + 时间范围（数组形式由后端 search_to_dict 转 between） */
export type EldercareListParams<T> = Omit<Partial<T>, 'created_time' | 'updated_time'> & {
  page_no?: number
  page_size?: number
  /** 排序字段 JSON 字符串，例如 `[{"id":"asc"}]` */
  order_by?: string
  created_time?: string[]
  updated_time?: string[]
}

/** 创建载荷：去掉后端自动生成的主键与审计字段 */
export type EldercareCreate<T> = Omit<
  Partial<T>,
  'id' | 'uuid' | 'created_time' | 'updated_time' | 'is_deleted' | 'deleted_time'
>

/** 老人档案 */
export interface ElderDto extends EldercareAudited {
  elder_id?: string
  name?: string
  /** F=女 / M=男 */
  gender?: string
  /** YYYY-MM-DD */
  birth_date?: string
  id_card?: string
  phone?: string | null
  /** 0=自理 / 1=轻度失能 / 2=中度失能 / 3=重度失能 */
  ability_level?: number
  /** 0=无 / 1=高龄 / 2=失能护理 / 3=政府购买服务 */
  subsidy_type?: number
  /** 0=独居 / 1=与配偶同住 / 2=与子女同住 / 3=子女异地 / 4=机构居住 */
  living_arrange?: number
  /** 0=子女 / 1=配偶 / 2=社会供养 */
  main_supporter?: number
  community_id?: string | null
  /** 0=待建档 / 1=在服务 / 2=暂停 / 3=终止 */
  service_status?: number
  archive_date?: string | null
  remark?: string | null
}

/** 服务工单 */
export interface OrderDto extends EldercareAudited {
  order_id?: string
  elder_id?: string
  item_id?: string
  provider_id?: string | null
  caregiver_id?: string | null
  /** YYYY-MM-DD HH:mm:ss */
  plan_time?: string
  start_time?: string | null
  end_time?: string | null
  /** 0=待派 / 1=已派 / 2=已接 / 3=服务中 / 4=完成 / 5=已结算 / 9=取消 */
  status?: number
  /** 分 */
  amount?: number
  /** 分 */
  subsidy_amount?: number
  /** 分 */
  self_amount?: number
  rule_version?: string | null
  /** 1=小程序 / 2=电话 / 3=网格员代办 / 4=一键呼叫 */
  source?: number
  creator?: string | null
  cancel_reason?: string | null
}

/** 工单轨迹 */
export interface OrderLogDto extends EldercareAudited {
  order_id?: string
  event_time?: string
  /** 1=创建 / 2=派单 / 3=接单 / 4=签到 / 5=签退 / 6=完成 / 7=取消 / 8=改派 */
  event_type?: number
  operator?: string | null
  from_status?: number | null
  to_status?: number | null
  lng?: number | null
  lat?: number | null
  photo_url?: string | null
  remark?: string | null
}

/** 预警记录 */
export interface AlertDto extends EldercareAudited {
  alert_id?: string
  elder_id?: string
  device_id?: string | null
  /** 1=SOS / 2=跌倒 / 3=体征异常 / 4=设备离线 */
  alert_type?: number
  /** 1=一般 / 2=较重 / 3=紧急 / 4=危急 */
  alert_level?: number
  trigger_time?: string
  resp_time?: string | null
  handler?: string | null
  result?: string | null
  /** 0=待响应 / 1=已响应 / 2=已处置 / 3=误报 */
  status?: number
}

/** 服务项目 */
export interface ServiceItemDto extends EldercareAudited {
  item_id?: string
  item_name?: string
  /** 1=助餐 / 2=助浴 / 3=助洁 / 4=助医 / 5=助行 / 6=助急 */
  category?: number
  unit?: string
  /** 分钟 */
  duration?: number
  /** 分 */
  price?: number
  /** 0~1 小数（后端 Decimal 可能序列化为字符串） */
  subsidy_ratio?: number | string
  /** 0=上架 / 1=下架 */
  status?: number
}

/** 服务商 */
export interface ProviderDto extends EldercareAudited {
  provider_id?: string
  provider_name?: string
  license_no?: string
  service_scope?: string
  contact_name?: string | null
  contact_phone?: string | null
  address?: string | null
  /** Decimal，可能序列化为字符串 */
  rating?: number | string
  credit_score?: number
  /** 0=正常 / 1=暂停 / 2=退出 */
  status?: number
}

/** 服务人员 */
export interface CaregiverDto extends EldercareAudited {
  caregiver_id?: string
  provider_id?: string
  name?: string
  gender?: string
  phone?: string
  cert_no?: string | null
  /** 1=初级 / 2=中级 / 3=高级 / 4=技师 */
  cert_level?: number
  skill_tags?: string | null
  /** 0=空闲 / 1=服务中 / 2=休假 / 3=离职 */
  work_status?: number
}

/** 账单 */
export interface BillDto extends EldercareAudited {
  bill_id?: string
  order_id?: string
  elder_id?: string
  /** 分 */
  total_amt?: number
  /** 分 */
  subsidy_amt?: number
  /** 分 */
  self_amt?: number
  /** 0=未付 / 1=已付 / 2=已退 */
  pay_status?: number
  pay_time?: string | null
  /** 1=微信 / 2=支付宝 / 3=现金 / 4=银行卡 */
  pay_channel?: number | null
  settle_date?: string | null
}

/** 支付流水 */
export interface PaymentDto extends EldercareAudited {
  bill_id?: string
  pay_channel?: number
  /** 分 */
  pay_amt?: number
  trade_no?: string | null
  pay_time?: string
  /** 0=待支付 / 1=成功 / 2=失败 / 3=已退款 */
  status?: number
}

/** 补贴台账 */
export interface SubsidyDto extends EldercareAudited {
  elder_id?: string
  order_id?: string | null
  /** 1=高龄 / 2=失能护理 / 3=政府购买服务 */
  subsidy_type?: number
  /** yyyy-MM */
  subsidy_month?: string
  /** 分 */
  amount?: number
  /** 0=待审 / 1=通过 / 2=驳回 */
  audit_status?: number
  auditor?: string | null
  audit_time?: string | null
}

/** 家属联系人 */
export interface FamilyDto extends EldercareAudited {
  elder_id?: string
  name?: string
  /** 0=子女 / 1=配偶 / 2=其他亲属 / 3=监护人 / 4=邻里 */
  relation?: number
  phone?: string
  is_guardian?: number
  is_emergency?: number
  address?: string | null
}

/** 住址网格 */
export interface AddressDto extends EldercareAudited {
  address_id?: string
  elder_id?: string
  community_id?: string
  grid_code?: string
  building?: string | null
  unit_no?: string | null
  room_no?: string | null
  lng?: number | null
  lat?: number | null
}

/** 能力评估 */
export interface AssessmentDto extends EldercareAudited {
  assess_id?: string
  elder_id?: string
  assess_date?: string
  next_date?: string | null
  adl_score?: number
  iadl_score?: number
  /** 0=自理 / 1=轻度失能 / 2=中度失能 / 3=重度失能 */
  level?: number
  assessor?: string
  assess_org?: string | null
  /** 0=草稿 / 1=待复核 / 2=已公示 / 3=已确认 / 9=作废 */
  status?: number
  remark?: string | null
}

/** 社区网格（老人住址/街道展示所需，移动端只读） */
export interface CommunityDto extends EldercareAudited {
  community_id?: string
  community_name?: string
  street_code?: string
  grid_code?: string
  lng?: number | null
  lat?: number | null
  elder_count?: number
  /** 0=启用 / 1=停用 */
  status?: number
}

/** 智能设备（老人端展示设备类型所需，移动端只读） */
export interface DeviceDto extends EldercareAudited {
  device_id?: string
  elder_id?: string | null
  /** 1=SOS 按钮 / 2=手环 / 3=门磁 / 4=烟感 / 5=红外 */
  device_type?: number
  device_sn?: string
  vendor?: string | null
  install_date?: string | null
  online_status?: number
  last_online?: string | null
  battery?: number | null
  status?: number
}

/* ==================== 统计（/eldercare/stats/overview） ==================== */

export interface StatusCountDto {
  status: number
  label: string
  count: number
}

export interface OverviewDto {
  /** 统计基准日 YYYY-MM-DD */
  today: string
  elder: { total: number, in_service: number }
  order: { total: number, unpaid: number, by_status: StatusCountDto[] }
  alert: { total: number, open: number, overtime: number }
  caregiver: { total: number, on_duty: number }
  provider: { total: number, active: number }
  /** labels 与 counts 一一对应，末位为今天 */
  week: { labels: string[], counts: number[] }
  pending_settle: number
}
