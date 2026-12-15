<script setup lang="ts">
/**
 * 预约服务（老人端 / 家属代办共用）
 *
 * 对应 FR-02 / FR-08 / FR-11：
 * - 电话、小程序、一键呼叫三个入口进入同一工单池（本页为小程序入口）
 * - 提交前做资格与费用校验：补贴资格、余额、服务范围、未支付账单
 * - 成功后展示取单码与二维码，调度员 30 分钟内确认
 */
import type { Order } from '@/ylms/seed'
import {
  calcBill,
  currentElder,
  dateIso,
  dateLabel,
  familyElder,
  findDuplicatePlan,
  itemOf,
  makeOrderId,
  money,
  persist,
  TIME_SLOTS,
  ui,
  unpaidOrdersOfElder,
  unpaidSummary,
  useSheet,
  ylms,
} from '@/ylms'

const visible = useSheet('booking')
const toast = useToast()

const isFamily = computed(() => ui.bookingMode === 'family')
const elder = computed(() => (isFamily.value ? familyElder() : currentElder()))
const item = computed(() => itemOf(ui.bookingItemId))
const bill = computed(() => calcBill(ui.bookingItemId, elder.value.id))

/** 当前老人名下的未付账单（按老人判定，切换照护对象后自动跟随） */
const unpaidList = computed(() => unpaidOrdersOfElder(elder.value.id))
const unpaid = computed(() => unpaidList.value.length > 0)
const unpaidInfo = computed(() => unpaidSummary(elder.value.id))
const unpaidTip = computed(() => {
  const count = unpaidInfo.value.count
  return `您名下有 ${count} 张未支付账单（合计自费 ${money(unpaidInfo.value.self)}），需结清后方可生成新工单。`
})

const DATE_OFFSETS = [0, 1, 2]
const dateOptions = computed(() => DATE_OFFSETS.map(offset => ({ label: dateLabel(offset), iso: dateIso(offset) })))
const form = reactive({ date: '', time: TIME_SLOTS[0]!, remark: '' })
const successId = ref('')
/** 提交拦截原因（重复预约等） */
const blockText = ref('')

watch(visible, (open) => {
  if (!open)
    return
  form.date = dateOptions.value[0]!.label
  form.time = TIME_SLOTS[0]!
  form.remark = ''
  successId.value = ''
  blockText.value = ''
})

const created = computed<Order | undefined>(() => ylms.orders.find(o => o.id === successId.value))
const code = computed(() => successId.value.slice(-4))

const selectedIso = computed(() =>
  dateOptions.value.find(d => d.label === form.date)?.iso ?? dateOptions.value[0]!.iso,
)

/** 同老人 + 同项目 + 同日期 + 同时段仍有未完成工单时，视为重复预约 */
const duplicate = computed(() =>
  findDuplicatePlan(elder.value.id, ui.bookingItemId, selectedIso.value, form.time),
)

/** 未付账单或重复预约都会拦截提交 */
const blocked = computed(() => unpaid.value || Boolean(duplicate.value))

function submit() {
  if (unpaid.value) {
    ui.payTarget = 'bill'
    return
  }
  if (!item.value)
    return
  if (duplicate.value) {
    blockText.value = `您已有一笔同时段的「${item.value.name}」未完成工单（${duplicate.value.id}），请勿重复预约。`
    toast.warning('同一时段已有未完成工单')
    return
  }
  blockText.value = ''
  const id = makeOrderId()
  const order: Order = {
    id,
    elderId: elder.value.id,
    itemId: item.value.id,
    provider: '',
    caregiver: '',
    plan: form.time,
    planDate: selectedIso.value,
    status: '待派单',
    pay: '未付',
    amount: bill.value.total,
    subsidy: bill.value.subsidy,
    self: bill.value.self,
    created: '刚刚',
    source: isFamily.value ? '家属代办' : '小程序',
    addr: elder.value.addr,
    remark: form.remark.trim() || undefined,
    trace: [],
  }
  order.trace.push({
    name: '已下单',
    time: '刚刚',
    desc: `${isFamily.value ? '家属代为' : '老人通过小程序'}预约，系统完成资格校验`,
  })
  ylms.orders.unshift(order)
  persist()
  successId.value = id
  toast.success('预约已提交，等待调度确认')
}

function goOrder() {
  const id = successId.value
  visible.value = false
  if (id)
    ui.orderDetailId = id
}

function goHome() {
  visible.value = false
  uni.switchTab({ url: '/pages/index/index' })
}

function goPay() {
  visible.value = false
  ui.payTarget = 'bill'
}
</script>

<template>
  <YlSheet
    v-model="visible"
    :title="successId ? '预约成功' : `预约${item?.name ?? '服务'}`"
    :sub="successId ? '调度员将在 30 分钟内确认服务商与时间' : '电话、小程序、一键呼叫三个入口进入同一工单池'"
  >
    <!-- 预约成功：取单码 -->
    <template v-if="created">
      <view class="py-1 text-center">
        <view class="yl-qr mb-3" />
        <view class="text-4 font-bold" style="color: var(--wot-text-main)">
          取单码 {{ code }}
        </view>
        <view class="yl-faint mt-1">
          工单号 {{ created.id }}
        </view>
      </view>
      <view class="yl-fee mt-4">
        <view class="yl-fee__line">
          <text>服务项目</text><text>{{ item?.name }}</text>
        </view>
        <view class="yl-fee__line">
          <text>计划时间</text><text>{{ created.planDate ?? '' }} {{ created.plan }}</text>
        </view>
        <view v-if="created.remark" class="yl-fee__line">
          <text>备注</text><text>{{ created.remark }}</text>
        </view>
        <view class="yl-fee__line is-big">
          <text>预计自费</text><text>{{ money(created.self) }}</text>
        </view>
      </view>
      <YlNote type="info" text="服务开始前会收到提醒；护理员到场后需扫码签到，您可在工单中查看实时进度。" />
    </template>

    <!-- 预约表单 -->
    <template v-else>
      <YlNote v-if="unpaid" type="danger" :text="unpaidTip" />
      <YlNote v-if="duplicate" type="warn" :text="`同一时段已有未完成工单（${duplicate.id}），请调整时段后再提交。`" />

      <view class="yl-profile" :class="{ 'mt-3': unpaid || duplicate }">
        <view class="yl-avatar">
          {{ elder.name.slice(0, 1) }}
        </view>
        <view class="min-w-0 flex-1">
          <view class="yl-item__t mb-0">
            <text>{{ elder.name }} · {{ elder.age }} 岁</text>
            <YlPill :text="elder.subsidy" tone="primary" />
          </view>
          <view class="yl-faint mt-1">
            {{ elder.addr }}
          </view>
        </view>
      </view>

      <view class="mt-3">
        <view class="yl-grid2">
          <view class="yl-field">
            <view class="yl-field__label">
              期望日期 <text class="req">*</text>
            </view>
            <view class="yl-chips">
              <view
                v-for="d in dateOptions" :key="d.iso" class="yl-chip"
                :class="{ 'is-on': form.date === d.label }" @click="form.date = d.label"
              >
                {{ d.label }}
              </view>
            </view>
          </view>
        </view>
        <view class="yl-field">
          <view class="yl-field__label">
            期望时段 <text class="req">*</text>
          </view>
          <view class="yl-chips">
            <view
              v-for="t in TIME_SLOTS" :key="t" class="yl-chip"
              :class="{ 'is-on': form.time === t }" @click="form.time = t"
            >
              {{ t }}
            </view>
          </view>
        </view>
        <view class="yl-field">
          <view class="yl-field__label">
            服务地址
          </view>
          <input class="yl-input" :value="elder.addr" readonly>
          <view class="yl-field__hint">
            来自老人主档，变更需网格员核实
          </view>
        </view>
        <view class="yl-field">
          <view class="yl-field__label">
            备注（选填）
          </view>
          <textarea v-model="form.remark" class="yl-input yl-input--area" placeholder="如：行动不便，请协助开门；对海鲜过敏…" />
        </view>
      </view>

      <view class="yl-sheet__dsec">资格与费用校验</view>
      <view class="yl-checks">
        <view class="yl-check is-ok">
          <text class="yl-check__mark">✓</text>
          <text class="yl-check__text">服务资格：{{ elder.subsidy }}（有效期至 2027-06-30）</text>
          <text class="yl-check__st">通过</text>
        </view>
        <view class="yl-check is-ok">
          <text class="yl-check__mark">✓</text>
          <text class="yl-check__text">补贴余额：¥180.00 / 月封顶 ¥{{ elder.subsidyAmt }}</text>
          <text class="yl-check__st">通过</text>
        </view>
        <view class="yl-check is-ok">
          <text class="yl-check__mark">✓</text>
          <text class="yl-check__text">服务范围：{{ elder.community }}在 3 公里服务圈内</text>
          <text class="yl-check__st">通过</text>
        </view>
        <view class="yl-check" :class="unpaid ? 'is-no' : 'is-ok'">
          <text class="yl-check__mark">{{ unpaid ? '✕' : '✓' }}</text>
          <text class="yl-check__text">历史账单：{{ unpaid ? `${unpaidInfo.count} 张未支付（${money(unpaidInfo.self)}）` : '无未支付账单' }}</text>
          <text class="yl-check__st">{{ unpaid ? '不通过' : '通过' }}</text>
        </view>
        <view class="yl-check" :class="duplicate ? 'is-no' : 'is-ok'">
          <text class="yl-check__mark">{{ duplicate ? '✕' : '✓' }}</text>
          <text class="yl-check__text">重复预约：{{ duplicate ? `同时段已有工单 ${duplicate.id}` : '无重复工单' }}</text>
          <text class="yl-check__st">{{ duplicate ? '不通过' : '通过' }}</text>
        </view>
      </view>

      <YlNote v-if="blockText" type="danger" :text="blockText" />

      <view class="yl-fee">
        <view class="yl-fee__line">
          <text>项目价格</text><text>{{ money(bill.total) }}</text>
        </view>
        <view class="yl-fee__line">
          <text>补贴比例</text><text>{{ Math.round(bill.rate * 100) }}%</text>
        </view>
        <view class="yl-fee__line">
          <text>预计补贴</text><text class="is-green">-{{ money(bill.subsidy) }}</text>
        </view>
        <view class="yl-fee__line is-big">
          <text>预计自费</text><text>{{ money(bill.self) }}</text>
        </view>
      </view>
      <YlNote type="info" text="最终金额以服务完成后的账单为准，补贴受月度封顶线约束。" />
    </template>

    <template #footer>
      <template v-if="created">
        <view class="yl-btn" @click="goOrder">
          查看工单
        </view>
        <view class="yl-btn yl-btn--primary" @click="goHome">
          返回首页
        </view>
      </template>
      <template v-else>
        <view class="yl-btn yl-btn--ghost" @click="visible = false">
          取消
        </view>
        <view v-if="unpaid" class="yl-btn yl-btn--primary" @click="goPay">
          去支付 {{ unpaidInfo.count }} 张账单
        </view>
        <view v-else-if="duplicate" class="yl-btn yl-btn--primary" disabled>
          已有同时段工单
        </view>
        <view v-else class="yl-btn yl-btn--primary" @click="submit">
          提交预约
        </view>
      </template>
    </template>
  </YlSheet>
</template>
