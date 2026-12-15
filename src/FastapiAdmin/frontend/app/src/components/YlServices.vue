<script setup lang="ts">
/**
 * 全部服务项目（老人端 / 家属端）
 *
 * 六助基础 + 发展型服务，价格与补贴比例公示，点击直接进入预约。
 */
import { itemsOfCats, money, openBooking, SERVICE_CATS, ui, useSheet } from '@/ylms'

const visible = useSheet('services')

const groups = computed(() =>
  SERVICE_CATS.map(g => ({ title: g.title, items: itemsOfCats(g.cats) })),
)

function book(itemId: string) {
  const mode = ui.bookingMode
  visible.value = false
  setTimeout(() => openBooking(itemId, mode), 120)
}

function priceText(price: number) {
  return price > 0 ? `¥${price}` : '免费'
}
</script>

<template>
  <YlSheet v-model="visible" title="全部服务项目" sub="价格与补贴比例已在社区公示，可配置可叠加">
    <view v-for="g in groups" :key="g.title">
      <view class="yl-sheet__dsec">
        {{ g.title }}
      </view>
      <view class="yl-list">
        <view
          v-for="it in g.items" :key="it.id" class="yl-item yl-row yl-row--between"
          @click="book(it.id)"
        >
          <view class="yl-grow">
            <view class="yl-item__t mb-0">
              <text>{{ it.name }}</text>
              <text style="color: var(--yl-orange); font-weight: 800">{{ priceText(it.price) }}</text>
            </view>
            <view class="yl-faint mt-1">
              时长约 {{ it.dur }} 分钟 · 补贴比例 {{ Math.round(it.subRate * 100) }}%
              <template v-if="it.cap"> · 单项封顶 {{ money(it.cap) }}</template>
            </view>
          </view>
          <text class="yl-faint">›</text>
        </view>
      </view>
    </view>
    <YlNote type="info" text="补贴金额受老人月度额度与单项封顶双重约束，最终以账单为准。" />
  </YlSheet>
</template>
