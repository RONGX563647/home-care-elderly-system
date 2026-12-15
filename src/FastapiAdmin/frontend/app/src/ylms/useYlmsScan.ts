/**
 * 扫码签到（护理员端）
 *
 * 底部导航「扫码」与任务卡「扫码签到」共用一个弹层状态，
 * 扫码 + 定位双校验：偏差超 100 米进入异常签到说明流程。
 */
import { openScan as openScanSheet, ui } from './ui'

export function useYlmsScan() {
  /** 打开扫码弹层；传入 orderId 时绑定该工单，缺省时由弹层取当前在服务工单 */
  function openScan(orderId?: string) {
    openScanSheet(orderId)
  }

  function closeScan() {
    ui.scan = false
    ui.scanOrderId = ''
  }

  return { openScan, closeScan }
}
