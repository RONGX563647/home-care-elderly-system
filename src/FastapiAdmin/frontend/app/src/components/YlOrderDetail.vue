<script setup lang="ts">
/**
 * 老人端 / 家属端 工单详情
 *
 * 对应 FR-07 / FR-08：状态、轨迹、费用、取消、催单、评价、账单。
 */
import type { Order } from '@/ylms/seed'
import {
  addTrace,
  itemOf,
  money,
  orderOf,
  persist,
  planText,
  providerOf,
  serviceMinutes,
  ui,
  useIdSheet,
} from '@/ylms'

const visible = useIdSheet('orderDetailId')

const order = computed<Order | undefined>(() => orderOf(ui.orderDetailId))
const item = computed(() => (order.value ? itemOf(order.value.itemId) : undefined))
const provider = computed(() => (order.value ? providerOf(order.value.provider) : undefined))

const toast = useToast()

const canCancel = computed(() => ['已超时', '已派单', '已接单', '待派单'].includes(order.value?.status ?? ''))
const canUrge = computed(() => order.value?.status === '已超时')
const canRate = computed(() => order.value?.status === '已完成' && !order.value?.rate)
const canBill = computed(() => ['已完成', '已结算'].includes(order.value?.status ?? ''))
const minutes = computed(() => (order.value ? serviceMinutes(order.value) : 0))

function close() {
  visible.value = false
}

function urge() {
  if (!order.value)
    return
  addTrace(order.value, '已催单', '老人点击催单，已推送调度员与护理员')
  toast.success('催单已送达调度员与护理员')
  close()
}

function cancelOrder() {
  if (!order.value)
    return
  order.value.status = '已取消'
  addTrace(order.value, '已取消', '老人主动取消预约（距离服务开始不足 2 小时）')
  persist()
  toast.success('预约已取消，退款将原路返回')
  close()
}

function goRate() {
  const id = order.value?.id ?? ''
  close()
  if (id)
    ui.rateId = id
}

function goBill() {
  const id = order.value?.id ?? ''
  close()
  if (id)
    ui.billId = id
}
</script>

<template>
  <YlSheet v-model="visible" title="工单详情" :sub="order ? `工单号 ${order.id}` : ''">
    <template v-if="order && item">
      <view class="yl-profile">
        <view class="yl-avatar yl-avatar--warm">
          {{ item.cat.slice(0, 1) }}
        </view>
        <view class="min-w-0 flex-1">
          <view class="yl-item__t mb-0">
            <text>{{ item.name }}</text>
            <YlPill :text="order.status" :tone="order.status === '已超时' ? 'danger' : 'primary'" />
          </view>
          <view class="yl-faint mt-1">
            {{ item.dur }} 分钟 · {{ planText(order) }}
          </view>
        </view>
      </view>

      <YlNote v-if="order.detour" type="warn" :text="`异常签到（已提交复核）· ${order.detour.reason} · 距门牌 ${order.detour.distance} 米`" />

      <view class="mt-3">
        <view v-if="order.planDate" class="yl-kv">
          <text class="yl-kv__k">计划日期</text>
          <text class="yl-kv__v">{{ order.planDate }} {{ order.plan }}</text>
        </view>
        <view class="yl-kv">
          <text class="yl-kv__k">服务商</text>
          <text class="yl-kv__v">{{ provider?.name ?? '待派单' }}</text>
        </view>
        <view class="yl-kv">
          <text class="yl-kv__k">护理员</text>
          <text class="yl-kv__v">{{ order.caregiver || '待分配' }}</text>
        </view>
        <view class="yl-kv">
          <text class="yl-kv__k">服务地址</text>
          <text class="yl-kv__v">{{ order.addr }}</text>
        </view>
        <view v-if="order.remark" class="yl-kv">
          <text class="yl-kv__k">备注</text>
          <text class="yl-kv__v">{{ order.remark }}</text>
        </view>
        <view v-if="order.checkinAt || order.checkoutAt" class="yl-kv">
          <text class="yl-kv__k">签到/签退</text>
          <text class="yl-kv__v">{{ order.checkinAt ?? '—' }} — {{ order.checkoutAt ?? '服务中' }}（{{ minutes }} 分钟）</text>
        </view>
        <view class="yl-kv">
          <text class="yl-kv__k">预约来源</text>
          <text class="yl-kv__v">{{ order.source }}</text>
        </view>
      </view>

      <view class="yl-sheet__dsec">服务进度</view>
      <view class="yl-timeline">
        <view
          v-for="(trace, index) in order.trace" :key="index" class="yl-tl"
          :class="index === order.trace.length - 1 ? 'is-now' : 'is-done'"
        >
          <text class="yl-tl__nd" />
          <view class="yl-tl__c">
            <text class="yl-tl__name">{{ trace.name }}</text>
            <text v-if="trace.desc" class="yl-tl__desc">{{ trace.desc }}</text>
          </view>
          <text class="yl-tl__tm">{{ trace.time }}</text>
        </view>
      </view>

      <view class="yl-sheet__dsec">费用明细</view>
      <view class="yl-fee">
        <view class="yl-fee__line">
          <text>项目价格</text><text>{{ money(order.amount) }}</text>
        </view>
        <view class="yl-fee__line">
          <text>补贴抵扣</text><text class="is-green">-{{ money(order.subsidy) }}</text>
        </view>
        <view class="yl-fee__line is-big">
          <text>自费应付</text><text>{{ money(order.self) }}</text>
        </view>
      </view>

      <template v-if="order.rate">
        <view class="yl-sheet__dsec">我的评价</view>
        <view class="yl-row">
          <wd-rate :model-value="order.rate" readonly :num="5" size="18px" />
          <text class="yl-faint">{{ order.rate }} 星</text>
        </view>
        <view v-if="order.rateTags?.length" class="yl-chips yl-mt8">
          <view v-for="t in order.rateTags" :key="t" class="yl-chip is-on">
            {{ t }}
          </view>
        </view>
        <view v-if="order.rateText" class="yl-faint yl-mt8">
          “{{ order.rateText }}”
        </view>
      </template>

      <YlNote
        v-if="order.status === '已超时'"
        type="warn"
        :text="`工单已超时 ${order.late ?? 12} 分钟，系统已自动催单并升级至调度员。您可继续等待或致电服务站 021-6xxx 8800。`"
      />
    </template>

    <template #footer>
      <button v-if="canCancel" class="yl-btn yl-btn--danger" @click="cancelOrder">
        取消预约
      </button>
      <button v-if="canUrge" class="yl-btn yl-btn--primary" @click="urge">
        催单
      </button>
      <button v-if="canRate" class="yl-btn yl-btn--primary" @click="goRate">
        评价服务
      </button>
      <button v-if="canBill" class="yl-btn" @click="goBill">
        查看账单
      </button>
      <button v-if="!canCancel && !canUrge && !canRate && !canBill" class="yl-btn yl-btn--ghost" @click="close">
        关闭
      </button>
    </template>
  </YlSheet>
</template>
