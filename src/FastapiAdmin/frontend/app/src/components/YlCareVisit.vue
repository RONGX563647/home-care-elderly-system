<script setup lang="ts">
/**
 * 关怀探访（老人端首页快捷入口）
 *
 * 低成本、高频次的社会连接服务，可与助洁等照料型服务并行。
 */
import { openBooking, ui, useSheet } from '@/ylms'
import { WEEK_VISITS } from '@/ylms/demo'

const visible = useSheet('careVisit')

function bookVisit() {
  visible.value = false
  setTimeout(() => openBooking('IT-007', 'elder'), 120)
}
</script>

<template>
  <YlSheet v-model="visible" title="关怀探访" sub="低成本、高频次的社会连接服务">
    <YlNote type="info" text="闫志民等（2014）指出 1995—2011 年老年人孤独感上升近一个标准差；探访与陪伴是照料性服务无法替代的。" />

    <view class="yl-sheet__dsec">
      本周安排
    </view>
    <view class="yl-checks">
      <view v-for="v in WEEK_VISITS" :key="v.day" class="yl-check" :class="v.ok ? 'is-ok' : ''">
        <text class="yl-check__mark">{{ v.ok ? '✓' : '…' }}</text>
        <text class="yl-check__text">{{ v.day }}　{{ v.time }}　{{ v.who }}　{{ v.what }}</text>
        <text class="yl-check__st">{{ v.st }}</text>
      </view>
    </view>

    <template #footer>
      <view class="yl-btn yl-btn--primary" @click="bookVisit">
        预约一次探访
      </view>
      <view class="yl-btn yl-btn--ghost" @click="ui.careVisit = false">
        关闭
      </view>
    </template>
  </YlSheet>
</template>
