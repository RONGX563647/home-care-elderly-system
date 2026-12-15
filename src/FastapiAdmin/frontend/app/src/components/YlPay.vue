<script setup lang="ts">
/**
 * 支付（老人端 / 家属端共用）
 *
 * 三种支付方式：微信支付 / 子女代付 / 现金代收（对应 FR-09 与原型）。
 * ui.payTarget 为 'bill' 时按当前老人未付账单支付，为工单号时支付该工单。
 * 「账单支付」按 familyElder() 判定，家属切换照护对象后不会付到别人的账单。
 */
import type { Order } from '@/ylms/seed'
import {
  addTrace,
  familyElder,
  itemOf,
  markOrderPaid,
  money,
  nowClock,
  orderOf,
  persist,
  planText,
  ui,
  unpaidBillOrderOf,
  unpaidOrdersOfElder,
  useIdSheet,
  ylms,
} from '@/ylms'

const visible = useIdSheet('payTarget')
const toast = useToast()

const isBill = computed(() => ui.payTarget === 'bill')

/** 账单支付：当前照护对象名下的未付订单（优先已完成的待结账单） */
const billOrder = computed<Order | undefined>(() => unpaidBillOrderOf(familyElder().id))
const billElder = computed(() => familyElder())
const billUnpaidCount = computed(() => unpaidOrdersOfElder(familyElder().id).length)

const order = computed<Order | undefined>(() => {
  if (isBill.value)
    return billOrder.value
  return orderOf(ui.payTarget)
})

const itemName = computed(() => (order.value ? itemOf(order.value.itemId)?.name ?? '—' : '—'))
const total = computed(() => order.value?.amount ?? 0)
const subsidy = computed(() => order.value?.subsidy ?? 0)
const self = computed(() => order.value?.self ?? 0)

const METHODS = [
  { key: 'wechat', title: '微信支付', desc: '推荐，实时到账' },
  { key: 'family', title: '子女代付', desc: '推送账单至家属端，由家属完成支付' },
  { key: 'cash', title: '现金代收', desc: '由护理员上门代收并电子签收' },
] as const

const method = ref<'wechat' | 'family' | 'cash'>('wechat')

/** 支付完成后展示成功态 */
const done = ref(false)
const payNo = ref('')

watch(visible, (open) => {
  if (open) {
    done.value = false
    method.value = 'wechat'
  }
})

function pay() {
  if (!order.value)
    return

  if (method.value === 'family') {
    // 子女代付：推送账单至家属端，账单保持未支付
    toast.success('账单已推送至家属端（王小军）')
    visible.value = false
    return
  }

  if (method.value === 'cash') {
    addTrace(order.value, '现金代收', '护理员上门代收，等待电子签收', '王阿姨')
    persist()
    toast.success('已下单现金代收，护理员上门时完成签收')
    visible.value = false
    return
  }

  if (isBill.value && !billOrder.value)
    return
  markOrderPaid(order.value)
  payNo.value = `PAY${ylmsToday()}${String(Math.floor(Math.random() * 9000) + 1000)}`
  done.value = true
  toast.success('支付成功')
}

function ylmsToday() {
  const d = new Date()
  return `${d.getFullYear()}${String(d.getMonth() + 1).padStart(2, '0')}${String(d.getDate()).padStart(2, '0')}`
}

const alreadyPaid = computed(() => order.value?.pay === '已付')

function close() {
  visible.value = false
}
</script>

<template>
  <YlSheet
    v-model="visible"
    :title="done ? '支付成功' : isBill ? '账单支付' : '支付工单费用'"
    :sub="done ? (method === 'wechat' ? '微信支付 · 已开具电子凭证' : '支付完成') : isBill ? `${billElder.name} · 共 ${billUnpaidCount} 张未付账单` : `工单 ${ui.payTarget} · 账单生成后不可修改`"
  >
    <!-- 支付成功 -->
    <template v-if="done">
      <view class="py-3 text-center">
        <view class="yl-ok-mark">
          ✓
        </view>
        <view class="yl-amount yl-mt12">
          {{ money(self) }}
        </view>
        <view class="yl-faint mt-1">
          支付成功 · 补贴 {{ money(subsidy) }} 已由民政承担
        </view>
      </view>
      <view class="yl-kv yl-mt16">
        <text class="yl-kv__k">支付单号</text>
        <text class="yl-kv__v">{{ payNo }}</text>
      </view>
      <view class="yl-kv">
        <text class="yl-kv__k">支付时间</text>
        <text class="yl-kv__v">{{ ylms.today }} {{ nowClock() }}</text>
      </view>
      <view class="yl-kv">
        <text class="yl-kv__k">计费规则版本</text>
        <text class="yl-kv__v">R-2026Q4</text>
      </view>
    </template>

    <!-- 无待付账单 -->
    <template v-else-if="isBill && !order">
      <view class="yl-empty">
        暂无待付账单
      </view>
      <YlNote type="ok" :text="`${billElder.name} 名下账单已全部结清，无需支付。`" />
    </template>

    <!-- 支付表单 -->
    <template v-else-if="order">
      <view class="yl-profile yl-mb12">
        <view class="yl-avatar yl-avatar--green">
          {{ itemName.slice(0, 1) }}
        </view>
        <view class="min-w-0 flex-1">
          <view class="yl-item__t mb-0">
            <text>{{ itemName }}</text>
            <YlPill :text="alreadyPaid ? '已支付' : '未支付'" :tone="alreadyPaid ? 'success' : 'warning'" />
          </view>
          <view class="yl-faint mt-1">
            工单 {{ order.id }} · {{ planText(order) }}
          </view>
        </view>
      </view>

      <view v-if="isBill" class="yl-kv">
        <text class="yl-kv__k">服务对象</text>
        <text class="yl-kv__v">{{ billElder.name }} · {{ order.addr }}</text>
      </view>

      <view class="yl-fee">
        <view class="yl-fee__line">
          <text>项目合计</text><text>{{ money(total) }}</text>
        </view>
        <view class="yl-fee__line">
          <text>补贴抵扣</text><text class="is-green">-{{ money(subsidy) }}</text>
        </view>
        <view class="yl-fee__line is-big">
          <text>应支付</text><text>{{ money(self) }}</text>
        </view>
      </view>

      <view class="yl-sheet__dsec">
        支付方式
      </view>
      <view
        v-for="m in METHODS" :key="m.key" class="yl-pick"
        :class="{ 'is-on': method === m.key }" @click="method = m.key"
      >
        <text class="yl-pick__radio" />
        <view class="yl-pick__c">
          <text class="yl-pick__t">{{ m.title }}</text>
          <text class="yl-pick__s">{{ m.desc }}</text>
        </view>
      </view>

      <YlNote type="neutral" text="金额以分为单位整数运算，账单与支付流水日终对账。" />
    </template>

    <template #footer>
      <template v-if="done">
        <view class="yl-btn yl-btn--primary yl-btn--block" @click="close">
          完成
        </view>
      </template>
      <template v-else-if="!order">
        <view class="yl-btn yl-btn--block" @click="close">
          关闭
        </view>
      </template>
      <template v-else>
        <view class="yl-btn yl-btn--ghost" @click="close">
          稍后支付
        </view>
        <view class="yl-btn yl-btn--primary" @click="pay">
          {{ alreadyPaid ? '已支付，关闭' : `确认支付 ${money(self)}` }}
        </view>
      </template>
    </template>
  </YlSheet>
</template>
