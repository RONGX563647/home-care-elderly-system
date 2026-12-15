<script setup lang="ts">
/**
 * 第三个 tab 页（按角色渲染）
 * - 老人端：补贴查询（余额、月封顶、台账、申请、申诉、账单支付）
 * - 家属端：消息中心（告警 / 服务 / 补贴分类）
 *
 * 对应 FR-09 / FR-14 / FR-17：补贴透明可查，账单与拨付单逐笔勾稽。
 */
import type { Msg } from '@/ylms/demo'
import {
  currentElder,
  money,
  mobile,
  persist,
  SUBSIDY_BALANCE,
  ui,
  unpaidSummary,
  ylms,
} from '@/ylms'
import { ELDER_MESSAGES, FAMILY_MESSAGES } from '@/ylms/demo'
import { useYlmsNavTitle } from '@/ylms/useYlmsNavTitle'

definePage({
  name: 'subsidy',
  layout: 'tabbar',
  style: { navigationBarTitleText: '补贴' },
})

const role = computed(() => mobile.role)
const isElder = computed(() => role.value === 'elder')
const isFamily = computed(() => role.value === 'family')

useYlmsNavTitle(() => (isElder.value ? '补贴查询' : '消息'))

const elder = computed(() => currentElder())

/** 本月补贴台账 */
const records = computed(() => ylms.subsidies.filter(s => s.elderId === elder.value.id))

const total = computed(() => SUBSIDY_BALANCE.total)
const used = computed(() => SUBSIDY_BALANCE.used)
const left = computed(() => Math.max(0, total.value - used.value))
const usedPct = computed(() => Math.min(100, Math.round((used.value / Math.max(1, total.value)) * 100)))

/** 当前老人未付账单（按老人判定，FR-05） */
const unpaid = computed(() => unpaidSummary(elder.value.id))
const unpaidCount = computed(() => unpaid.value.count)

function openBillPay() {
  // 无待付时也打开支付弹层，由弹层给出「暂无待付账单」空态
  ui.payTarget = 'bill'
}

/* ---------------- 消息 ---------------- */

const CATS = ['全部', '告警', '服务', '补贴'] as const
type Cat = typeof CATS[number]

const cat = ref<Cat>('全部')

const messages = computed<Msg[]>(() => (isElder.value ? ELDER_MESSAGES : FAMILY_MESSAGES))

const filteredMessages = computed(() => {
  if (cat.value === '全部')
    return messages.value
  if (cat.value === '告警')
    return messages.value.filter(m => m.cat === '告警')
  return messages.value.filter(m => m.cat === cat.value)
})

const readAll = ref(false)

const toast = useToast()

function markAllRead() {
  readAll.value = true
  persist()
  toast.success('已全部标为已读')
}

const MESSAGE_TONE: Record<string, string> = {
  danger: 'danger',
  primary: 'primary',
  warning: 'warning',
  success: 'success',
  violet: 'violet',
}
</script>

<template>
  <view class="page-wraper tabbar-wraper yl-screen" :class="{ 'yl-big': isElder && mobile.bigMode }">
    <!-- ================= 老人端：补贴查询 ================= -->
    <view v-if="isElder" class="yl-page yl-page--elder">
      <view class="yl-head">
        <view class="min-w-0 flex-1">
          <view class="yl-hi" style="font-size: 20px">
            补贴查询
          </view>
          <view class="yl-sub">
            {{ elder.subsidy }} · 有效期至 2027-06-30
          </view>
        </view>
      </view>

      <!-- 余额卡 -->
      <view class="yl-card" style="background: linear-gradient(150deg, #eaf7f0, #f5fbf8); border-color: #d5efe3;">
        <view class="yl-row yl-row--between">
          <text class="yl-faint" style="color: #0f766e; font-weight: 750">本月补贴余额</text>
          <YlPill text="2026 年 12 月" tone="success" />
        </view>
        <view class="yl-amount yl-amount--green yl-mt8">
          {{ money(left) }}
        </view>
        <view class="yl-faint mt-1">
          已使用 {{ money(used) }} · 月度封顶 {{ money(total) }}
        </view>
        <view class="yl-progress yl-progress--green">
          <text class="yl-progress__bar" :style="{ width: `${usedPct}%` }" />
        </view>
        <view class="yl-row yl-row--between">
          <text class="yl-faint">封顶线规则：累计达上限后转自费</text>
          <text class="yl-faint" style="color: var(--yl-green); font-weight: 750">{{ usedPct }}%</text>
        </view>
      </view>

      <!-- 快捷入口 -->
      <view class="yl-quick yl-mb14">
        <view class="yl-quick__item" @click="ui.subsidyApply = true">
          补贴资格申请
          <small>自动匹配可享类型</small>
        </view>
        <view class="yl-quick__item" @click="openBillPay">
          账单支付
          <small>{{ unpaidCount ? `${unpaidCount} 张待支付 · ${money(unpaid.self)}` : '暂无待付账单' }}</small>
        </view>
      </view>

      <!-- 台账 -->
      <view class="yl-sec">
        <text class="yl-sec__title">补贴台账</text>
        <text class="yl-sec__link" @click="ui.infoKey = 'subsidy-ledger'">
          说明
        </text>
      </view>
      <view v-if="records.length" class="yl-list">
        <view v-for="r in records" :key="r.id" class="yl-item">
          <view class="yl-item__t">
            <text>{{ r.type }}</text>
            <text style="color: var(--yl-green); font-weight: 800">+{{ money(r.amount) }}</text>
          </view>
          <view class="yl-item__s">
            {{ r.month }} · 发放 {{ money(r.amount) }} · 已用 {{ money(r.used) }} · {{ r.status }}
          </view>
        </view>
      </view>
      <view v-else class="yl-empty">
        本月暂无补贴记录
      </view>

      <YlNote type="info" text="补贴由民政按月拨付，账单与拨付单逐笔勾稽；如对金额有疑问，可一键发起申诉。" />
      <view class="yl-btn yl-btn--block yl-mt12" @click="ui.appeal = true">
        对补贴金额有疑问？发起申诉
      </view>
    </view>

    <!-- ================= 家属端：消息中心 ================= -->
    <view v-else-if="isFamily" class="yl-page yl-page--family">
      <view class="yl-head">
        <view class="min-w-0 flex-1">
          <view class="yl-hi" style="font-size: 20px">
            消息
          </view>
          <view class="yl-sub">
            告警、服务动态与补贴到账集中提醒
          </view>
        </view>
        <text class="yl-sec__link is-primary" @click="markAllRead">
          全部已读
        </text>
      </view>

      <view class="yl-chips yl-mb12">
        <view
          v-for="c in CATS" :key="c" class="yl-chip"
          :class="{ 'is-on': cat === c }" @click="cat = c"
        >
          {{ c }}
        </view>
      </view>

      <view v-if="filteredMessages.length" class="yl-list">
        <view v-for="(m, i) in filteredMessages" :key="i" class="yl-item">
          <view class="yl-item__t">
            <text>{{ m.title }}</text>
            <text class="yl-faint">{{ m.time }}</text>
          </view>
          <view class="yl-item__s" style="display: flex; gap: 8px; align-items: flex-start">
            <YlPill :text="m.cat" :tone="(MESSAGE_TONE[m.tone] as any)" plain />
            <text class="yl-grow">{{ m.body }}</text>
          </view>
          <view v-if="!readAll" class="yl-faint yl-mt8" style="color: var(--yl-blue); font-weight: 650">
            未读
          </view>
        </view>
      </view>
      <view v-else class="yl-empty">
        暂无{{ cat === '全部' ? '' : cat }}消息
      </view>
    </view>
  </view>
</template>
