<script setup lang="ts">
/**
 * 护理员端弹层：接单 / 拒单 / 扫码签到 / 服务留痕 / 签退 / 服务凭证
 *
 * FR-07 / FR-18 / NFR-06：
 * - 扫码 + 定位双校验，偏差超 100 米进入异常签到说明，交调度复核
 * - 服务留痕照片仅绑定本工单，签退自动计算时长
 * - 护理员只读写本人名下工单，不看费用明细
 */
import type { ScanCheck } from '@/ylms/store'
import {
  CHECKIN_ALLOWED,
  elderName,
  expectedCheckoutAt,
  itemOf,
  makeScanCheck,
  markAccepted,
  markCheckedIn,
  markCheckedOut,
  nowClock,
  planText,
  receiptOrder,
  serviceMinutes,
  ui,
  useIdSheet,
  useSheet,
  workerActiveOrder,
  workerOrder,
} from '@/ylms'

const toast = useToast()

/** 本人名下当前在服务的工单（扫码入口未指定工单时的兜底） */
const activeOrder = computed(() => workerActiveOrder())

/* ---------- 接单 ---------- */
const acceptVisible = useIdSheet('workerAcceptId')
const acceptOrder = computed(() => workerOrder(ui.workerAcceptId))

function confirmAccept() {
  if (acceptOrder.value)
    markAccepted(acceptOrder.value)
  acceptVisible.value = false
  toast.success('接单成功，请按时上门')
}

/* ---------- 拒单 ---------- */
const rejectVisible = useIdSheet('workerRejectId')
const rejectOrder = computed(() => workerOrder(ui.workerRejectId))
const REJECT_REASONS = ['身体不适', '交通受阻', '时间冲突', '超出服务技能范围', '其他']
const rejectForm = reactive({ reason: REJECT_REASONS[0]!, text: '' })

watch(rejectVisible, (open) => {
  if (open) {
    rejectForm.reason = REJECT_REASONS[0]!
    rejectForm.text = ''
  }
})

function submitReject() {
  const order = rejectOrder.value
  if (order) {
    // 退回调度池：标记备注，任务列表据此隐藏
    order.remark = `已退回调度：${rejectForm.reason}`
    order.status = '待派单'
    order.caregiver = ''
  }
  rejectVisible.value = false
  toast.success('已退回调度池')
}

/* ---------- 扫码签到 ---------- */
const scanVisible = useSheet('scan')
const scanPhase = ref<'scan' | 'detour' | 'ok' | 'invalid'>('scan')
const scanOrderId = ref('')
const check = ref<ScanCheck>({ orderId: '', distance: 12, detour: false, timeCheck: '', timeState: '准时', timeLate: false })

/** 工单必须属于本人名下，避免越权读写 */
const scanOrder = computed(() => workerOrder(scanOrderId.value))
const detourReasons = ['信号漂移', '门牌位置不准', '先到社区驿站取物']
const detourForm = reactive({ reason: detourReasons[0]!, text: '' })

function resolveScanOrderId() {
  const wanted = ui.scanOrderId || activeOrder.value?.id || ''
  return workerOrder(wanted)?.id ?? activeOrder.value?.id ?? ''
}

function refreshScan(detour = false) {
  check.value = makeScanCheck(scanOrderId.value, detour)
  scanPhase.value = 'scan'
}

watch(scanVisible, (open) => {
  if (open) {
    scanPhase.value = 'scan'
    detourForm.reason = detourReasons[0]!
    detourForm.text = ''
    scanOrderId.value = resolveScanOrderId()
    check.value = makeScanCheck(scanOrderId.value)
  }
  else {
    ui.scanOrderId = ''
  }
})

function finishScan() {
  if (!scanOrder.value || !CHECKIN_ALLOWED.includes(scanOrder.value.status)) {
    scanPhase.value = 'invalid'
    toast.warning('当前工单状态不允许签到')
    return
  }
  if (check.value.detour) {
    scanPhase.value = 'detour'
    return
  }
  markCheckedIn(scanOrder.value, check.value.distance, undefined, check.value.timeLate)
  scanPhase.value = 'ok'
  toast.success('签到成功')
}

function submitDetour() {
  if (!detourForm.text.trim()) {
    toast.warning('请补充异常签到说明')
    return
  }
  if (!scanOrder.value) {
    scanPhase.value = 'invalid'
    return
  }
  const ok = markCheckedIn(scanOrder.value, check.value.distance, {
    reason: detourForm.reason,
    text: detourForm.text.trim(),
  }, check.value.timeLate)
  if (!ok) {
    scanPhase.value = 'invalid'
    toast.warning('当前工单状态不允许签到')
    return
  }
  scanVisible.value = false
  toast.success('异常签到已提交，等待调度复核')
}

function startServiceFromScan() {
  const id = scanOrderId.value
  scanVisible.value = false
  setTimeout(() => {
    ui.serviceId = id
  }, 120)
}

/* ---------- 服务留痕 ---------- */
const serviceVisible = useIdSheet('serviceId')
const serviceOrder = computed(() => workerOrder(ui.serviceId))
const SERVICE_ITEMS = ['居室清扫（地面、桌面）', '厨房油污清理', '卫生间清洁消毒', '垃圾清运']
const doneItems = ref<number[]>([0, 1])

watch(serviceVisible, (open) => {
  if (open)
    doneItems.value = [0, 1]
})

function toggleServiceItem(i: number) {
  const idx = doneItems.value.indexOf(i)
  if (idx >= 0)
    doneItems.value.splice(idx, 1)
  else
    doneItems.value.push(i)
}

function reportIssue() {
  toast.success('已向调度报备')
}

function goCheckout() {
  const id = ui.serviceId
  serviceVisible.value = false
  setTimeout(() => {
    ui.checkoutId = id
  }, 120)
}

/* ---------- 确认签退 ---------- */
const checkoutVisible = useIdSheet('checkoutId')
const checkoutOrder = computed(() => workerOrder(ui.checkoutId))
const checkoutDone = ref(false)
const checkoutMinutes = ref(0)

watch(checkoutVisible, (open) => {
  if (open) {
    checkoutDone.value = false
    checkoutMinutes.value = serviceMinutes(checkoutOrder.value)
  }
})

const liveMinutes = computed(() => {
  if (checkoutDone.value)
    return checkoutMinutes.value
  // 未签退：按项目标准时长预告，避免固定演示时钟显示 0/1 分钟
  return itemOf(checkoutOrder.value?.itemId ?? '')?.dur ?? serviceMinutes(checkoutOrder.value)
})

const expectedCheckout = computed(() => expectedCheckoutAt(checkoutOrder.value))

function confirmCheckout() {
  if (!checkoutOrder.value) {
    toast.warning('未找到本人名下的该工单')
    return
  }
  checkoutMinutes.value = markCheckedOut(checkoutOrder.value)
  checkoutDone.value = true
  toast.success(`签退成功，服务 ${checkoutMinutes.value} 分钟，工单已推送评价`)
}

/* ---------- 服务凭证 ---------- */
const receiptVisible = useIdSheet('receiptId')
const receipt = computed(() => receiptOrder(ui.receiptId))
const receiptItem = computed(() => (receipt.value ? itemOf(receipt.value.itemId) : undefined))
const receiptElder = computed(() => (receipt.value ? elderName(receipt.value.elderId) : '—'))
const receiptMinutes = computed(() => serviceMinutes(receipt.value))
</script>

<template>
  <!-- 确认接单 -->
  <YlSheet v-model="acceptVisible" title="确认接单" sub="接单后 30 分钟内需到达并签到">
    <template v-if="acceptOrder">
      <view class="yl-kv">
        <text class="yl-kv__k">服务对象</text>
        <text class="yl-kv__v">{{ elderName(acceptOrder.elderId) }}</text>
      </view>
      <view class="yl-kv">
        <text class="yl-kv__k">服务项目</text>
        <text class="yl-kv__v">{{ itemOf(acceptOrder.itemId)?.name }}</text>
      </view>
      <view class="yl-kv">
        <text class="yl-kv__k">计划时间</text>
        <text class="yl-kv__v">{{ planText(acceptOrder) }}</text>
      </view>
      <view class="yl-kv">
        <text class="yl-kv__k">服务地址</text>
        <text class="yl-kv__v">{{ acceptOrder.addr }}</text>
      </view>
      <view class="yl-kv">
        <text class="yl-kv__k">路程预估</text>
        <text class="yl-kv__v">0.8 公里 · 约 10 分钟</text>
      </view>
      <view class="yl-kv">
        <text class="yl-kv__k">注意事项</text>
        <text class="yl-kv__v">行动不便，请协助开门</text>
      </view>
      <YlNote type="warn" text="接单后请勿私下更换服务人员，变更需经调度员改派。" />
    </template>

    <template #footer>
      <view class="yl-btn yl-btn--ghost" @click="acceptVisible = false">
        稍后
      </view>
      <view class="yl-btn yl-btn--primary" @click="confirmAccept">
        确认接单
      </view>
    </template>
  </YlSheet>

  <!-- 无法接单 -->
  <YlSheet v-model="rejectVisible" title="无法接单" sub="工单将退回调度池并重新派单">
    <view class="yl-field">
      <view class="yl-field__label">
        原因 <text class="req">*</text>
      </view>
      <view class="yl-chips">
        <view
          v-for="r in REJECT_REASONS" :key="r" class="yl-chip"
          :class="{ 'is-on': rejectForm.reason === r }" @click="rejectForm.reason = r"
        >
          {{ r }}
        </view>
      </view>
    </view>
    <view class="yl-field">
      <view class="yl-field__label">
        补充说明
      </view>
      <textarea v-model="rejectForm.text" class="yl-input yl-input--area" placeholder="请简要说明，便于调度协调…" />
    </view>
    <YlNote type="warn" text="本次拒单将计入个人准时率统计，调度员会与您电话确认。" />

    <template #footer>
      <view class="yl-btn yl-btn--ghost" @click="rejectVisible = false">
        返回
      </view>
      <view class="yl-btn yl-btn--danger" @click="submitReject">
        提交
      </view>
    </template>
  </YlSheet>

  <!-- 扫码签到 -->
  <YlSheet
    v-model="scanVisible"
    :title="scanPhase === 'detour' ? '定位偏差超阈值' : scanPhase === 'ok' ? '签到成功' : scanPhase === 'invalid' ? '无法签到' : '扫码签到'"
    :sub="scanPhase === 'detour' ? '需填写异常签到说明，由调度员复核' : scanPhase === 'ok' ? '已推送到场提醒给老人及家属' : scanPhase === 'invalid' ? '仅「已接单 / 已超时」工单可签到' : '扫码 + 定位双校验，生成不可补造的到岗证据'"
  >
    <template v-if="scanPhase === 'scan'">
      <view class="yl-scan-box">
        <view class="yl-scan-frame">
          <view class="yl-scan-frame__i" />
          <view class="yl-scan-line" />
        </view>
        <text class="yl-scan-cap">
          将门牌二维码置于取景框内
        </text>
      </view>

      <view class="yl-checks yl-mt12">
        <view class="yl-check" :class="scanOrder ? 'is-ok' : 'is-no'">
          <text class="yl-check__mark">{{ scanOrder ? '✓' : '✕' }}</text>
          <text class="yl-check__text">
            工单校验：{{ scanOrder ? scanOrder.id : '未找到本人名下工单' }}
            <template v-if="scanOrder">
              <br>{{ elderName(scanOrder.elderId) }} · {{ itemOf(scanOrder.itemId)?.name }} · {{ planText(scanOrder) }}
            </template>
          </text>
          <text class="yl-check__st">{{ scanOrder ? scanOrder.status : '无效' }}</text>
        </view>
        <view class="yl-check" :class="check.detour ? 'is-no' : 'is-ok'">
          <text class="yl-check__mark">{{ check.detour ? '✕' : '✓' }}</text>
          <text class="yl-check__text">本次定位：距门牌 {{ check.distance }} 米</text>
          <text class="yl-check__st">{{ check.detour ? '偏差超阈值' : '通过' }}</text>
        </view>
        <view class="yl-check" :class="check.timeLate ? 'is-no' : 'is-ok'">
          <text class="yl-check__mark">{{ check.timeLate ? '✕' : '✓' }}</text>
          <text class="yl-check__text">时间校验：{{ check.timeCheck }}</text>
          <text class="yl-check__st">{{ check.timeState }}</text>
        </view>
      </view>

      <view class="yl-btn-row">
        <view class="yl-btn" @click="refreshScan(false)">
          模拟正常扫码
        </view>
        <view class="yl-btn" @click="refreshScan(true)">
          模拟定位偏差
        </view>
      </view>
    </template>

    <!-- 异常签到 -->
    <template v-else-if="scanPhase === 'detour'">
      <YlNote type="danger" :text="`定位距门牌 ${check.distance} 米，超过 100 米阈值。签到记录将标记为「异常签到」并进入调度复核。`" />

      <view class="yl-sheet__dsec">
        异常原因
      </view>
      <view class="yl-chips">
        <view
          v-for="r in detourReasons" :key="r" class="yl-chip"
          :class="{ 'is-on': detourForm.reason === r }" @click="detourForm.reason = r"
        >
          {{ r }}
        </view>
      </view>

      <view class="yl-field yl-mt12">
        <view class="yl-field__label">
          说明 <text class="req">*</text>
        </view>
        <textarea v-model="detourForm.text" class="yl-input yl-input--area" placeholder="请补充说明，便于调度员核实…" />
        <view class="yl-field__hint">
          拍照可辅助证明
        </view>
      </view>
      <view class="yl-photos">
        <view class="yl-photo is-filled">
          <text class="yl-photo__ic">📷</text>门牌照片
        </view>
        <view class="yl-photo">
          <text class="yl-photo__ic">＋</text>补充照片
        </view>
        <view class="yl-photo">
          <text class="yl-photo__ic">＋</text>补充照片
        </view>
      </view>
    </template>

    <!-- 签到成功 -->
    <template v-else-if="scanPhase === 'ok'">
      <view class="py-3 text-center">
        <view class="yl-ok-mark">
          ✓
        </view>
        <view class="yl-item__t yl-mt12" style="justify-content: center; font-size: 16px">
          {{ scanOrder?.checkinAt ?? nowClock() }} 签到成功
        </view>
        <view class="yl-faint mt-1">
          距门牌 {{ check.distance }} 米 · 已推送到场提醒给老人及家属
        </view>
      </view>
      <YlNote type="info" text="服务完成后请核对服务内容并上传照片，签退时按真实签到时间自动计算时长。" />
    </template>

    <!-- 状态不允许签到 -->
    <template v-else>
      <view class="py-3 text-center">
        <view class="yl-item__t" style="justify-content: center; font-size: 16px">
          当前工单不可签到
        </view>
        <view class="yl-faint mt-1">
          {{ scanOrder ? `${scanOrder.id} · 当前状态「${scanOrder.status}」` : '未找到本人名下工单' }}
        </view>
      </view>
      <YlNote type="warn" text="仅「已接单 / 已超时」的工单允许扫码签到，其余状态请联系调度员处理。" />
    </template>

    <template #footer>
      <template v-if="scanPhase === 'scan'">
        <view class="yl-btn yl-btn--ghost" @click="scanVisible = false">
          取消
        </view>
        <view class="yl-btn yl-btn--primary" @click="finishScan">
          完成签到
        </view>
      </template>
      <template v-else-if="scanPhase === 'detour'">
        <view class="yl-btn yl-btn--ghost" @click="scanPhase = 'scan'">
          返回
        </view>
        <view class="yl-btn yl-btn--primary" @click="submitDetour">
          提交复核
        </view>
      </template>
      <template v-else-if="scanPhase === 'ok'">
        <view class="yl-btn yl-btn--primary yl-btn--block" @click="startServiceFromScan">
          开始服务
        </view>
      </template>
      <template v-else>
        <view class="yl-btn yl-btn--block" @click="scanVisible = false">
          关闭
        </view>
      </template>
    </template>
  </YlSheet>

  <!-- 服务留痕 -->
  <YlSheet v-model="serviceVisible" title="服务中" sub="服务内容留痕 · 照片仅绑定本工单">
    <template v-if="serviceOrder">
      <view class="yl-hero yl-hero--green">
        <view class="yl-hero__l1">
          <text class="yl-hero__live" />服务计时中
        </view>
        <view class="yl-hero__t">
          {{ itemOf(serviceOrder.itemId)?.cat }} · {{ elderName(serviceOrder.elderId) }}
        </view>
        <view class="yl-hero__s">
          {{ serviceOrder.checkinAt ?? '14:00' }} 签到 · 预计服务 {{ itemOf(serviceOrder.itemId)?.dur }} 分钟
        </view>
      </view>

      <YlNote v-if="serviceOrder.detour" type="warn" text="异常签到（已提交复核）· 调度员核实中，不影响本次服务。" />

      <view class="yl-sheet__dsec">
        服务内容核对
      </view>
      <view class="yl-checks">
        <view
          v-for="(t, i) in SERVICE_ITEMS" :key="i" class="yl-check"
          :class="doneItems.includes(i) ? 'is-ok' : ''" @click="toggleServiceItem(i)"
        >
          <text class="yl-check__mark">{{ doneItems.includes(i) ? '✓' : '○' }}</text>
          <text class="yl-check__text">{{ t }}</text>
          <text class="yl-check__st">{{ doneItems.includes(i) ? '已完成' : '待完成' }}</text>
        </view>
      </view>

      <view class="yl-sheet__dsec">
        服务照片（留证率 ≥95%）
      </view>
      <view class="yl-photos">
        <view class="yl-photo is-filled">
          <text class="yl-photo__ic">🖼</text>厨房_前
        </view>
        <view class="yl-photo is-filled">
          <text class="yl-photo__ic">🖼</text>厨房_后
        </view>
        <view class="yl-photo">
          <text class="yl-photo__ic">＋</text>拍照
        </view>
      </view>
      <YlNote type="neutral" text="照片仅与工单绑定，禁止用于其他用途；上传后老人与家属可查看。" />
    </template>

    <template #footer>
      <view class="yl-btn" @click="reportIssue">
        报备
      </view>
      <view class="yl-btn yl-btn--primary" @click="goCheckout">
        签退完成
      </view>
    </template>
  </YlSheet>

  <!-- 确认签退 -->
  <YlSheet
    v-model="checkoutVisible"
    :title="checkoutDone ? '签退成功' : '确认签退？'"
    :sub="checkoutDone ? '工单已推送老人评价，补贴与自费将在 T+1 日自动结算' : '签退后工单进入完成状态，账单将于次日 01:00 生成'"
  >
    <template v-if="checkoutDone">
      <view class="py-3 text-center">
        <view class="yl-ok-mark">
          ✓
        </view>
        <view class="yl-item__t yl-mt12" style="justify-content: center; font-size: 16px">
          本次服务已完成
        </view>
        <view class="yl-faint mt-1">
          工单已推送老人评价 · 补贴与自费将在 T+1 日自动结算
        </view>
      </view>
      <view class="yl-grid3 yl-mt12">
        <view class="yl-stat">
          <text class="yl-stat__v">38</text>
          <text class="yl-stat__l">本月完成</text>
        </view>
        <view class="yl-stat">
          <text class="yl-stat__v" style="color: var(--yl-green)">96.1%</text>
          <text class="yl-stat__l">准时率</text>
        </view>
        <view class="yl-stat">
          <text class="yl-stat__v" style="color: #d97706">4.9</text>
          <text class="yl-stat__l">平均评价</text>
        </view>
      </view>
    </template>

    <template v-else>
      <view class="yl-kv">
        <text class="yl-kv__k">签到时间</text>
        <text class="yl-kv__v">{{ checkoutOrder?.checkinAt ?? '—' }}</text>
      </view>
      <view class="yl-kv">
        <text class="yl-kv__k">{{ checkoutDone ? '签退时间' : '预计签退' }}</text>
        <text class="yl-kv__v">{{ checkoutDone ? (checkoutOrder?.checkoutAt ?? '—') : expectedCheckout }}</text>
      </view>
      <view class="yl-kv">
        <text class="yl-kv__k">服务时长</text>
        <text class="yl-kv__v">{{ liveMinutes }} 分钟{{ checkoutDone ? '' : '（按标准时长）' }}</text>
      </view>
      <view class="yl-kv">
        <text class="yl-kv__k">服务照片</text>
        <text class="yl-kv__v">2 张</text>
      </view>
      <YlNote
        v-if="!checkoutOrder?.checkinAt"
        type="neutral"
        text="未找到本次签到时间，时长按演示值 63 分钟计（真实签到后按分钟差计算）。"
      />
      <YlNote type="info" text="服务时长按签到—签退实际耗时计算；与订单约定偏差超过 15 分钟将触发回访核查。" />
    </template>

    <template #footer>
      <template v-if="checkoutDone">
        <view class="yl-btn yl-btn--primary yl-btn--block" @click="checkoutVisible = false">
          完成
        </view>
      </template>
      <template v-else>
        <view class="yl-btn yl-btn--ghost" @click="checkoutVisible = false">
          继续服务
        </view>
        <view class="yl-btn yl-btn--primary" @click="confirmCheckout">
          确认签退
        </view>
      </template>
    </template>
  </YlSheet>

  <!-- 服务凭证 -->
  <YlSheet v-model="receiptVisible" title="服务凭证" sub="签到签退、照片、评价构成完整证据链">
    <template v-if="receipt">
      <view class="yl-kv">
        <text class="yl-kv__k">工单号</text>
        <text class="yl-kv__v">{{ receipt.id }}</text>
      </view>
      <view class="yl-kv">
        <text class="yl-kv__k">服务对象</text>
        <text class="yl-kv__v">{{ receiptElder }}</text>
      </view>
      <view class="yl-kv">
        <text class="yl-kv__k">服务项目</text>
        <text class="yl-kv__v">{{ receiptItem?.name }}</text>
      </view>
      <view class="yl-kv">
        <text class="yl-kv__k">服务时长</text>
        <text class="yl-kv__v">{{ receiptMinutes }} 分钟</text>
      </view>
      <view class="yl-kv">
        <text class="yl-kv__k">签到定位</text>
        <text class="yl-kv__v">{{ receipt.detour ? `偏差 ${receipt.detour.distance}m` : '偏差 12m' }}</text>
      </view>
      <YlNote v-if="receipt.detour" type="warn" text="异常签到（已提交复核）· 调度员核实中。" />

      <view class="yl-sheet__dsec">
        服务照片
      </view>
      <view class="yl-photos">
        <view class="yl-photo is-filled">
          居室_前
        </view>
        <view class="yl-photo is-filled">
          居室_后
        </view>
        <view class="yl-photo is-filled">
          门牌
        </view>
      </view>

      <view class="yl-sheet__dsec">
        评价
      </view>
      <view class="yl-row">
        <wd-rate :model-value="receipt.rate ?? 0" readonly :num="5" size="20px" />
        <text class="yl-faint">
          {{ receipt.rate ? `${receipt.rate} 星` : '暂无评价' }}
        </text>
      </view>
      <view v-if="receipt.rateTags?.length" class="yl-chips yl-mt8">
        <view v-for="t in receipt.rateTags" :key="t" class="yl-chip is-on">
          {{ t }}
        </view>
      </view>
      <view v-if="receipt.rateText" class="yl-faint yl-mt8">
        “{{ receipt.rateText }}”
      </view>
    </template>

    <template #footer>
      <view class="yl-btn yl-btn--primary yl-btn--block" @click="receiptVisible = false">
        关闭
      </view>
    </template>
  </YlSheet>
</template>
