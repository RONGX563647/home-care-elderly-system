/**
 * `@/ylms/api.ts` 纯映射函数断言脚本（无需 vitest）
 *
 * 运行：`node --experimental-strip-types src/ylms/__tests__/api.check.ts`
 *
 * 为什么用 Node 24 的原生类型剥离：
 * - 本包没有 vitest 依赖，也不允许为课程作业新增依赖；
 * - `api.ts` 顶层的 import 全部是 `import type`（类型导入会被剥离），
 *   因此无需解析 `@/` 别名即可直接执行；
 * - 唯一的运行时依赖（store / API 模块）都在 `hydrateMobileData()` 内部动态导入，
 *   断言导入本文件不会触碰 uni / alova。
 *
 * 类型安全：`typeof import('../api')` 为纯类型查询（不产生运行时导入），
 * 断言里调用映射函数时仍受 vue-tsc 检查。
 */

type ApiModule = typeof import('../api')

const api = await import(new URL('../api.ts', import.meta.url).href) as unknown as ApiModule

let failed = 0
let passed = 0

function check(name: string, actual: unknown, expected: unknown) {
  const a = JSON.stringify(actual)
  const e = JSON.stringify(expected)
  if (a === e) {
    passed += 1
    console.log(`PASS  ${name}`)
  }
  else {
    failed += 1
    console.log(`FAIL  ${name}\n      expected ${e}\n      actual   ${a}`)
  }
}

function truthy(name: string, actual: unknown) {
  check(name, Boolean(actual), true)
}

/* ==================== 分 → 元 ==================== */

check('fenToYuan(1800) = 18', api.fenToYuan(1800), 18)
check('fenToYuan(1260) = 12.6', api.fenToYuan(1260), 12.6)
check('fenToYuan(5) = 0.05', api.fenToYuan(5), 0.05)
check('fenToYuan(723) = 7.23', api.fenToYuan(723), 7.23)
check('fenToYuan(null) = 0', api.fenToYuan(null), 0)
check('fenToYuan(undefined) = 0', api.fenToYuan(undefined), 0)
check('fenToYuan(199.999) rounds to 2dp', api.fenToYuan(199.999), 2)

/* ==================== 时间 / 年龄 ==================== */

check('dateOf keeps date part', api.dateOf('2025-12-01 08:00:00'), '2025-12-01')
check('clockOf keeps HH:mm', api.clockOf('2025-12-01 08:07:09'), '08:07')
check('clockOf(empty) = ""', api.clockOf(null), '')
check('ageOf birthday passed already', api.ageOf('1930-01-01', '2026-12-14'), 96)
check('ageOf birthday not reached', api.ageOf('1930-12-31', '2026-12-14'), 95)
check('ageOf same day', api.ageOf('2000-12-14', '2026-12-14'), 26)
check('ageOf missing birth', api.ageOf(null, '2026-12-14'), 0)
check('addMinutes(14:00, 60) = 15:00', api.addMinutes('14:00', 60), '15:00')
check('addMinutes(23:30, 90) wraps', api.addMinutes('23:30', 90), '01:00')
check('minutesBetween 09:00->09:25 = 25', api.minutesBetween('2025-12-01 09:00:00', '2025-12-01 09:25:00'), 25)
check('minutesBetween missing end = 0', api.minutesBetween('2025-12-01 09:00:00', null), 0)

/* ==================== 服务项目 ==================== */

const item = api.mapServiceItem({
  item_id: 'SI000003',
  item_name: '居家保洁',
  category: 3,
  duration: 60,
  price: 6000,
  subsidy_ratio: '0.60',
  status: 0,
})

check('serviceItem id', item.id, 'SI000003')
check('serviceItem category 3 -> 助洁', item.cat, '助洁')
check('serviceItem price 6000分 -> 60元', item.price, 60)
check('serviceItem subsidy_ratio "0.60" -> 0.6', item.subRate, 0.6)
check('serviceItem duration', item.dur, 60)
check('serviceItem cap = 0 (后端无封顶字段)', item.cap, 0)

/* ==================== 服务商 / 护理员 ==================== */

const provider = api.mapProvider({
  provider_id: 'P00310000',
  provider_name: '康乐家政',
  license_no: '沪家政2019-0082',
  service_scope: '助餐、助洁',
  rating: '4.70',
  credit_score: 92,
  status: 0,
})
check('provider rating string -> number', provider.rating, 4.7)
check('provider credit', provider.credit, 92)
check('provider status 0 -> 正常', provider.status, '正常')

const caregiver = api.mapCaregiver({
  caregiver_id: 'C003100000',
  provider_id: 'P00310000',
  name: '王阿姨',
  cert_no: null,
  cert_level: 3,
  skill_tags: '助餐,助洁、助浴',
  work_status: 1,
})
check('caregiver skills split', caregiver.skills, ['助餐', '助洁', '助浴'])
check('caregiver cert fallback', caregiver.cert, '养老护理员高级')
check('caregiver status 1 -> 服务中', caregiver.status, '服务中')

/* ==================== 工单 ==================== */

const order = api.mapOrder(
  {
    order_id: '2025120100000001',
    elder_id: '310101000001',
    item_id: 'SI000003',
    provider_id: 'P00310000',
    caregiver_id: 'C003100000',
    plan_time: '2025-12-01 14:00:00',
    start_time: '2025-12-01 14:02:00',
    end_time: '2025-12-01 15:05:00',
    status: 5,
    amount: 6000,
    subsidy_amount: 3600,
    self_amount: 2400,
    source: 3,
    cancel_reason: null,
  },
  {
    bills: [{ order_id: '2025120100000001', pay_status: 1 }],
    caregiverNames: { C003100000: '王阿姨' },
    elderAddrs: { 310101000001: '24号楼3单元724室' },
    itemDurations: { SI000003: 60 },
  },
)

check('order id', order.id, '2025120100000001')
check('order status 5 -> 已结算', order.status, '已结算')
check('order source 3 -> 网格员代办', order.source, '网格员代办')
check('order amount 6000分 -> 60元', order.amount, 60)
check('order subsidy 3600分 -> 36元', order.subsidy, 36)
check('order self 2400分 -> 24元', order.self, 24)
check('order plan from plan_time + duration', order.plan, '14:00—15:00')
check('order planDate', order.planDate, '2025-12-01')
check('order pay 由账单 pay_status 推导', order.pay, '已付')
check('order caregiver id -> name', order.caregiver, '王阿姨')
check('order addr 继承老人住址', order.addr, '24号楼3单元724室')
check('order checkinAt', order.checkinAt, '14:02')
check('order checkoutAt', order.checkoutAt, '15:05')
check('order trace 保持空数组（不懒加载轨迹）', order.trace, [])

const unpaidOrder = api.mapOrder({
  order_id: '2025120200000002',
  elder_id: '310104000002',
  item_id: 'SI000001',
  plan_time: '2025-12-02 09:15:00',
  status: 0,
  amount: 1800,
  subsidy_amount: 0,
  self_amount: 1800,
  source: 1,
})
check('order without bill -> 未付', unpaidOrder.pay, '未付')
check('order status 0 -> 待派单', unpaidOrder.status, '待派单')
check('order source 1 -> 小程序', unpaidOrder.source, '小程序')

/* ==================== 预警 ==================== */

const alert = api.mapAlert(
  {
    alert_id: 'AL20251203000000',
    elder_id: '310101000001',
    device_id: 'D20250000',
    alert_type: 1,
    alert_level: 4,
    trigger_time: '2025-12-03 09:00:00',
    resp_time: null,
    handler: null,
    result: null,
    status: 0,
  },
  {
    devices: [{ device_id: 'D20250000', device_type: 1, device_sn: 'SN001' }],
    elderAddrs: { 310101000001: '24号楼3单元724室' },
    now: '2025-12-03 09:14:00',
  },
)
check('alert type 1 -> SOS 紧急呼叫', alert.type, 'SOS 紧急呼叫')
check('alert level 4', alert.level, 4)
check('alert status 0 -> 待响应', alert.status, '待响应')
check('alert elapsed minutes', alert.elapsed, 14)
check('alert device label', alert.device, 'SOS 按钮（SN001）')
check('alert addr', alert.addr, '24号楼3单元724室')
check('alert trace 保留触发记录', alert.trace.length, 1)

/* ==================== 补贴 ==================== */

const subsidy = api.mapSubsidy(
  { id: 3, elder_id: '310101000001', order_id: '2025120100000001', subsidy_type: 2, subsidy_month: '2025-12', amount: 1080, audit_status: 1 },
  0,
  { usedByElderMonth: { '310101000001|2025-12': 10.8 } },
)
check('subsidy id uses month + pk', subsidy.id, 'SB-202512-003')
check('subsidy type 2 -> 失能护理补贴', subsidy.type, '失能护理补贴')
check('subsidy amount 1080分 -> 10.8元', subsidy.amount, 10.8)
check('subsidy used from context', subsidy.used, 10.8)
check('subsidy audit 1 -> 已核销', subsidy.status, '已核销')

/* ==================== 老人（含关联数据） ==================== */

const elders = api.mapElders(
  [
    {
      elder_id: '310101000001',
      name: '钱建国',
      gender: 'M',
      birth_date: '1930-01-01',
      phone: '18106959357',
      ability_level: 0,
      subsidy_type: 2,
      living_arrange: 0,
      main_supporter: 0,
      community_id: '3101010101',
      service_status: 1,
    },
  ],
  {
    today: '2026-12-14',
    communities: [{ community_id: '3101010101', community_name: '黄浦区1街道第1社区', street_code: '310101010' }],
    addresses: [{ elder_id: '310101000001', building: '24号楼', unit_no: '3单元', room_no: '724室' }],
    assessments: [
      { elder_id: '310101000001', assess_date: '2025-01-01', next_date: '2026-01-01' },
      { elder_id: '310101000001', assess_date: '2026-06-01', next_date: '2026-12-01' },
    ],
    families: [
      { elder_id: '310101000001', name: '冯长庚', relation: 0, phone: '19140473481', is_guardian: 1 },
    ],
    devices: [{ elder_id: '310101000001', device_type: 1 }],
    subsidies: [{ elder_id: '310101000001', subsidy_month: '2025-12', amount: 1080 }],
  },
)

check('elders count', elders.length, 1)
const elder = elders[0]!
check('elder gender M', elder.gender, 'M')
check('elder age from birth_date', elder.age, 96)
check('elder living 0 -> 独居', elder.living, '独居')
check('elder supporter 0 -> 子女', elder.supporter, '子女')
check('elder subsidy type 2 -> 失能护理补贴', elder.subsidy, '失能护理补贴')
check('elder subsidyAmt 1080分 -> 10.8元', elder.subsidyAmt, 10.8)
check('elder street strips 第N社区', elder.street, '黄浦区1街道')
check('elder community name', elder.community, '黄浦区1街道第1社区')
check('elder addr composed', elder.addr, '24号楼3单元724室')
check('elder latest assessment', elder.lastAssess, '2026-06-01')
check('elder next assessment', elder.nextAssess, '2026-12-01')
check('elder overdue when next_date < today', elder.overdue, true)
check('elder family label', elder.family, '冯长庚（子女）')
check('elder device label', elder.device, 'SOS 按钮')
check('elder status 1 -> 在服务', elder.status, '在服务')
check('elder tags include living', elder.tag[0], '独居')

/* ==================== 当前老人 ID 重映射 ==================== */

const remapped = api.remapElderIds(['310101000001', '310104000002'], {
  elderId: '310113000001',
  familyElderId: '310113000001',
})
check('remap elderId -> first returned', remapped.elderId, '310101000001')
check('remap familyElderId -> first returned', remapped.familyElderId, '310101000001')

const kept = api.remapElderIds(['310101000001', '310104000002'], {
  elderId: '310104000002',
  familyElderId: '310101000001',
})
check('remap keeps existing elderId', kept.elderId, '310104000002')
check('remap keeps existing familyElderId', kept.familyElderId, '310101000001')

const noElders = api.remapElderIds([], { elderId: '310113000001', familyElderId: '310113000003' })
check('remap with empty list keeps prefs', noElders, { elderId: '310113000001', familyElderId: '310113000003' })

/* ==================== 汇总 ==================== */

truthy('hydrateMobileData 导出为函数', typeof api.hydrateMobileData === 'function')

console.log(`\n${failed ? 'FAILED' : 'OK'}  passed=${passed} failed=${failed}`)
if (failed)
  process.exitCode = 1
