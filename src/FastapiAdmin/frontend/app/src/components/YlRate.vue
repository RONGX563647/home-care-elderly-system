<script setup lang="ts">
/**
 * 评价服务（老人端 / 家属端）
 *
 * FR-16：低分工单自动触发监管员回访，评价计入服务商季度信用评分。
 */
import { itemOf, money, orderOf, persist, ui, useIdSheet } from '@/ylms'

const visible = useIdSheet('rateId')
const toast = useToast()

const order = computed(() => orderOf(ui.rateId))
const item = computed(() => (order.value ? itemOf(order.value.itemId) : undefined))

const stars = ref(5)
const TAGS = ['准时到达', '服务专业', '态度亲切', '沟通顺畅', '有陪伴感']
const picked = ref<string[]>(['准时到达', '服务专业', '态度亲切'])
const text = ref('')

const starText = computed(() => ['', '很不满意', '不满意', '一般', '满意', '非常满意'][stars.value] ?? '')

watch(visible, (open) => {
  if (open) {
    stars.value = 5
    picked.value = ['准时到达', '服务专业', '态度亲切']
    text.value = ''
  }
})

function toggleTag(tag: string) {
  const i = picked.value.indexOf(tag)
  if (i >= 0)
    picked.value.splice(i, 1)
  else
    picked.value.push(tag)
}

function submit() {
  if (!order.value)
    return
  if (order.value.rate) {
    toast.warning('该工单已评价，不可重复提交')
    visible.value = false
    return
  }
  order.value.rate = stars.value
  order.value.rateTags = [...picked.value]
  order.value.rateText = text.value.trim()
  persist()
  visible.value = false
  toast.success(stars.value <= 3 ? '评价已提交，监管员将在 24 小时内回访' : '感谢您的评价！')
}
</script>

<template>
  <YlSheet v-model="visible" title="评价本次服务" sub="低分工单将自动触发监管员回访">
    <template v-if="order && item">
      <view class="yl-profile yl-mb12">
        <view class="yl-avatar yl-avatar--green">
          {{ item.cat.slice(0, 1) }}
        </view>
        <view class="min-w-0 flex-1">
          <view class="yl-item__t mb-0">
            <text>{{ item.name }}</text>
            <text class="yl-faint">{{ money(order.self) }}</text>
          </view>
          <view class="yl-faint mt-1">
            护理员 {{ order.caregiver || '—' }} · {{ order.plan }}
          </view>
        </view>
      </view>

      <view class="yl-field">
        <view class="yl-field__label">
          整体满意度
        </view>
        <view class="yl-row">
          <wd-rate v-model="stars" :num="5" size="26px" />
          <text class="yl-faint">{{ starText }}</text>
        </view>
      </view>

      <view class="yl-chips yl-mb12">
        <view
          v-for="tag in TAGS" :key="tag" class="yl-chip"
          :class="{ 'is-on': picked.includes(tag) }" @click="toggleTag(tag)"
        >
          {{ tag }}
        </view>
      </view>

      <view class="yl-field">
        <view class="yl-field__label">
          服务评价（选填）
        </view>
        <textarea v-model="text" class="yl-input yl-input--area" placeholder="说说这次服务的感受，帮助我们把服务做得更好…" />
      </view>

      <YlNote type="neutral" text="评价将计入服务商季度信用评分，评价规则已在社区公示。" />
    </template>

    <template #footer>
      <view class="yl-btn yl-btn--ghost" @click="visible = false">
        稍后
      </view>
      <view class="yl-btn yl-btn--primary" @click="submit">
        提交评价
      </view>
    </template>
  </YlSheet>
</template>
