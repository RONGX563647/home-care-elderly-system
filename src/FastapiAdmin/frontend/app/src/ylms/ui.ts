/**
 * 移动端全局弹层状态
 *
 * 全部二级流程（预约 / 支付 / 扫码 / 评价 / 各类档案与明细）统一放在布局层的
 * YlmsSheets 中渲染，页面只负责把对应的开关置为 true，避免每个 tab 页重复挂弹层。
 */
import { reactive } from 'vue'

export interface InfoAction {
  text: string
  type?: 'primary' | 'success' | 'warning' | 'danger' | 'info'
  variant?: 'base' | 'plain' | 'soft' | 'text'
  action: string
}

export const ui = reactive({
  // 工单相关
  orderDetailId: '',
  rateId: '',
  billId: '',
  payTarget: '' as '' | 'bill' | string,
  // 老人端
  booking: false,
  bookingItemId: '',
  bookingMode: 'elder' as 'elder' | 'family',
  bookingSuccessId: '',
  services: false,
  messages: false,
  careVisit: false,
  sos: false,
  /** 本次 SOS 会话创建的告警 id（多布局实例共用，避免重复落库） */
  sosAlertId: '',
  subsidyApply: false,
  appeal: false,
  // 家属端
  switchElder: false,
  addMember: false,
  address: false,
  authorize: false,
  quota: false,
  familyPayOrderId: '',
  // 护理员端
  workerAcceptId: '',
  workerRejectId: '',
  scan: false,
  /** 本次扫码绑定的工单 id（由入口传入，避免写死演示单） */
  scanOrderId: '',
  serviceId: '',
  checkoutId: '',
  receiptId: '',
  // 通用信息弹层（档案 / 设备 / 联系人 / 隐私 / 评估 / 帮助 / 证书 / 结算 / 排班 …）
  infoKey: '',
  infoActions: [] as InfoAction[],
  roleSwitch: false,
})

export function openInfo(key: string, actions: InfoAction[] = []) {
  ui.infoKey = key
  ui.infoActions = actions
}

export function closeInfo() {
  ui.infoKey = ''
  ui.infoActions = []
}

export function openOrderDetail(id: string) {
  ui.orderDetailId = id
}

export function openBooking(itemId: string, mode: 'elder' | 'family' = 'elder') {
  ui.bookingItemId = itemId
  ui.bookingMode = mode
  ui.booking = true
}

export function openPay(orderId: string) {
  ui.payTarget = orderId
}

export function openPayBill() {
  ui.payTarget = 'bill'
}

export function closeAllTransient() {
  ui.orderDetailId = ''
  ui.rateId = ''
  ui.billId = ''
  ui.payTarget = ''
  ui.booking = false
  ui.services = false
  ui.messages = false
  ui.careVisit = false
  ui.switchElder = false
  ui.addMember = false
  ui.address = false
  ui.authorize = false
  ui.quota = false
  ui.familyPayOrderId = ''
  ui.sosAlertId = ''
  ui.workerAcceptId = ''
  ui.workerRejectId = ''
  ui.scanOrderId = ''
  ui.serviceId = ''
  ui.checkoutId = ''
  ui.receiptId = ''
  ui.roleSwitch = false
  closeInfo()
}

export function openScan(orderId?: string) {
  ui.scanOrderId = orderId ?? ''
  ui.scan = true
}

// ──────── 弹层开关（组件内一行拿到 v-model） ────────

export type BoolSheetKey =
  | 'booking'
  | 'services'
  | 'messages'
  | 'careVisit'
  | 'sos'
  | 'subsidyApply'
  | 'appeal'
  | 'switchElder'
  | 'addMember'
  | 'address'
  | 'authorize'
  | 'quota'
  | 'scan'
  | 'roleSwitch'

export type IdSheetKey =
  | 'orderDetailId'
  | 'rateId'
  | 'billId'
  | 'payTarget'
  | 'familyPayOrderId'
  | 'workerAcceptId'
  | 'workerRejectId'
  | 'serviceId'
  | 'checkoutId'
  | 'receiptId'

export function useSheet(key: BoolSheetKey) {
  return computed<boolean>({
    get: () => Boolean(ui[key]),
    set: (value: boolean) => {
      const state = ui as unknown as Record<string, unknown>
      state[key] = value
    },
  })
}

/** 以 id 字段是否存在作为开关：关闭时清空 id */
export function useIdSheet(key: IdSheetKey) {
  return computed<boolean>({
    get: () => Boolean(ui[key]),
    set: (value: boolean) => {
      if (!value) {
        const state = ui as unknown as Record<string, unknown>
        state[key] = ''
      }
    },
  })
}
