/**
 * 移动端演示文案与静态数据
 *
 * 与原型 `prototype/js/mobile.js` 保持一致：这些是「读多写少」的展示数据
 * （消息、家庭成员、排班、证书等），不需要进入持久化状态。
 */
import type { MobileRole } from './store'

export interface Msg {
  title: string
  body: string
  time: string
  tone: 'danger' | 'primary' | 'warning' | 'success' | 'violet'
  cat: '告警' | '服务' | '补贴' | '社区'
}

export const ELDER_MESSAGES: Msg[] = [
  { title: '到达提醒', body: '王阿姨已出发，预计 14:05 到达您家', time: '13:40', tone: 'primary', cat: '服务' },
  { title: '工单动态', body: '您的助洁工单已超时，系统已自动催单', time: '14:02', tone: 'warning', cat: '服务' },
  { title: '补贴到账', body: '12 月失能护理补贴 ¥600 已到账', time: '12-10', tone: 'success', cat: '补贴' },
  { title: '社区活动', body: '周六上午社区驿站举办中医义诊，欢迎参加', time: '12-09', tone: 'violet', cat: '社区' },
]

export const FAMILY_MESSAGES: Msg[] = [
  { title: 'SOS 告警', body: '母亲于 13:58 触发 SOS，调度员已接听，网格员已上门核实。', time: '13:58', tone: 'danger', cat: '告警' },
  { title: '到达提醒', body: '王阿姨已出发，预计 14:05 到达母亲家。', time: '13:40', tone: 'primary', cat: '服务' },
  { title: '账单提醒', body: '12-13 压疮护理账单待支付 ¥15.00。', time: '12-14 09:00', tone: 'warning', cat: '服务' },
  { title: '补贴到账', body: '12 月失能护理补贴 ¥600.00 已到账。', time: '12-10', tone: 'success', cat: '补贴' },
  { title: '评估到期', body: '母亲的失能等级将于 12-18 到期，请预约复评。', time: '12-08', tone: 'violet', cat: '服务' },
]

export interface FamilyMember {
  name: string
  rel: string
  phone: string
  tag: string
  tone: 'primary' | 'success' | 'warning' | 'info'
  desc: string
}

export const FAMILY_MEMBERS: FamilyMember[] = [
  { name: '王小军', rel: '本人', phone: '139****8812', tag: '主监护人', tone: 'primary', desc: '已实名认证 · 可代办' },
  { name: '王小丽', rel: '妹妹', phone: '137****6620', tag: '已授权', tone: 'success', desc: '限查看进度与代付' },
  { name: '周敏', rel: '网格员', phone: '021-6xxx 8800', tag: '社区', tone: 'info', desc: '紧急联系与上门核实' },
  { name: '刘阿姨', rel: '邻居', phone: '138****9032', tag: '紧急联系人', tone: 'warning', desc: '仅告警时通知' },
]

export const WEEK_VISITS = [
  { day: '周三', time: '14:00—15:00', who: '志愿者 李阿姨', what: '陪伴聊天', st: '已确认', ok: true },
  { day: '周五', time: '10:00—11:00', who: '社区驿站', what: '书法小组', st: '待确认', ok: false },
]

export const WORKER_CERTS = [
  { name: '养老护理员四级', until: '至 2028-05' },
  { name: '健康证', until: '至 2027-03' },
  { name: '急救培训合格证', until: '至 2027-09' },
]

export const WORKER_SCHEDULE = [
  { day: '周一', count: '3 单', st: '已排', rest: false },
  { day: '周二', count: '2 单', st: '已排', rest: false },
  { day: '周三', count: '休息', st: '休', rest: true },
  { day: '周四', count: '3 单', st: '已排', rest: false },
  { day: '周五', count: '2 单', st: '已排', rest: false },
]

export const EQUIPMENTS = [
  { name: 'SOS 按钮', desc: '客厅床头 · 电量 86%', online: true, extra: '在线' },
  { name: '智能手环', desc: '心率 72 · 电量 41%', online: true, extra: '在线' },
  { name: '门磁', desc: '离线 2 天', online: false, extra: '待巡检' },
]

export const ASSESS_ADL = [
  { name: '进食', level: '需部分协助' },
  { name: '穿衣', level: '需部分协助' },
  { name: '洗澡', level: '完全依赖' },
  { name: '如厕', level: '需部分协助' },
  { name: '转移', level: '可独立' },
  { name: '控制二便', level: '需协助' },
]

export const CONTACTS = [
  { order: '1', name: '王小军（长子）', phone: '139****8812', st: '已授权' },
  { order: '2', name: '周敏（网格员）', phone: '021-6xxx 8800', st: '已授权' },
  { order: '3', name: '刘阿姨（邻居）', phone: '138****9032', st: '已授权' },
]

export const ROLE_TITLE: Record<MobileRole, { who: string, desc: string }> = {
  elder: { who: '王秀英 · 82 岁', desc: '老人端 · 长者模式' },
  family: { who: '王小军 · 长子', desc: '家属端 · 代办与知情' },
  worker: { who: '王阿姨 · 康乐家政', desc: '护理员端 · 过程留痕' },
}
