<script setup lang="ts">
/**
 * 服务账单（老人端 / 家属端共用）
 *
 * FR-09：账单生成后不可修改，差异通过冲正单处理；计费规则版本留痕。
 */
import {
  itemOf,
  money,
  orderOf,
  planText,
  ui,
  useIdSheet,
} from '@/ylms'

const visible = useIdSheet('billId')
const toast = useToast()

const order = computed(() => orderOf(ui.billId))

const itemName = computed(() => (order.value ? itemOf(order.value.itemId)?.name : undefined))
const billNo = computed(() => (order.value ? `BL${order.value.id.slice(2)}` : ''))

const paid = computed(() => order.value?.pay === '已付')
const self = computed(() => order.value?.self ?? 0)
const subsidy = computed(() => order.value?.subsidy ?? 0)
const total = computed(() => order.value?.amount ?? 0)

function goPay() {
  visible.value = false
  setTimeout(() => {
    ui.payTarget = order.value?.id ?? ''
  }, 120)
}

function download() {
  toast.success('电子凭证已发送至微信')
}
</script>

<template>
  <YlSheet v-model="visible" title="服务账单" :sub="`账单号 ${billNo}`">
    <template v-if="order">
      <view class="yl-kv">
        <text class="yl-kv__k">工单号</text>
        <text class="yl-kv__v">{{ order.id }}</text>
      </view>
      <view class="yl-kv">
        <text class="yl-kv__k">服务项目</text>
        <text class="yl-kv__v">{{ itemName }}</text>
      </view>
      <view class="yl-kv">
        <text class="yl-kv__k">服务时间</text>
        <text class="yl-kv__v">{{ planText(order) }}</text>
      </view>
      <view class="yl-kv">
        <text class="yl-kv__k">计费规则版本</text>
        <text class="yl-kv__v">R-2026Q4</text>
      </view>

      <view class="yl-fee">
        <view class="yl-fee__line">
          <text>项目合计</text><text>{{ money(total) }}</text>
        </view>
        <view class="yl-fee__line">
          <text>补贴抵扣</text><text class="is-green">-{{ money(subsidy) }}</text>
        </view>
        <view class="yl-fee__line is-big">
          <text>自费应付</text><text>{{ money(self) }}</text>
        </view>
      </view>

      <YlNote v-if="paid" type="ok" text="该账单已支付，可下载电子凭证。" />
      <YlNote v-else type="warn" :text="`该账单尚未支付，应付 ${money(self)}。`" />
    </template>

    <template #footer>
      <template v-if="paid">
        <view class="yl-btn yl-btn--primary" @click="download">
          下载凭证
        </view>
        <view class="yl-btn yl-btn--ghost" @click="visible = false">
          关闭
        </view>
      </template>
      <template v-else>
        <view class="yl-btn yl-btn--ghost" @click="visible = false">
          稍后支付
        </view>
        <view class="yl-btn yl-btn--primary" @click="goPay">
          去支付 {{ money(self) }}
        </view>
      </template>
    </template>
  </YlSheet>
</template>
