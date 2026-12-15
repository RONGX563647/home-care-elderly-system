<script setup lang="ts">
/**
 * 移动端底部弹层（Sheet）
 *
 * 统一三端所有二级流程（预约、支付、签到、明细等）的容器：
 * - 标题 + 说明 + 关闭按钮
 * - 内容区自适应滚动，最大高度 88vh
 * - 底部操作区吸底，自动避让安全区
 */
withDefaults(defineProps<{
  modelValue: boolean
  title?: string
  sub?: string
  /** 点遮罩是否可关闭 */
  closable?: boolean
}>(), {
  title: '',
  sub: '',
  closable: true,
})

const emit = defineEmits<{
  'update:modelValue': [value: boolean]
  'close': []
}>()

const slots = defineSlots<{
  default?: () => unknown
  footer?: () => unknown
}>()

function handleModelValue(value: boolean) {
  emit('update:modelValue', value)
}

function close() {
  emit('update:modelValue', false)
  emit('close')
}
</script>

<template>
  <wd-popup
    :model-value="modelValue"
    position="bottom"
    round
    :z-index="1100"
    :close-on-click-modal="closable"
    @update:model-value="handleModelValue"
  >
    <view class="yl-sheet">
      <view v-if="title" class="yl-sheet__head">
        <view class="min-w-0 flex-1">
          <view class="yl-sheet__title">
            {{ title }}
          </view>
          <view v-if="sub" class="yl-sheet__sub">
            {{ sub }}
          </view>
        </view>
        <view class="yl-sheet__close" aria-role="button" aria-label="关闭" @click="close">
          <wd-icon name="close" size="14px" />
        </view>
      </view>
      <scroll-view scroll-y class="yl-sheet__scroll">
        <view class="yl-sheet__body">
          <slot />
        </view>
      </scroll-view>
      <view v-if="slots.footer" class="yl-sheet__foot">
        <slot name="footer" />
      </view>
    </view>
  </wd-popup>
</template>
