<script setup lang="ts">
/**
 * 提示条：与 Web 端 YlmsNote 同一视觉语义
 * type: info（说明） / ok（通过） / warn（注意） / danger（拦截）
 */
withDefaults(defineProps<{
  text?: string
  type?: 'info' | 'ok' | 'warn' | 'danger' | 'neutral'
}>(), {
  text: '',
  type: 'neutral',
})

const ICONS: Record<string, string> = {
  info: 'ⓘ',
  ok: '✓',
  warn: '⚠',
  danger: '!',
  neutral: 'ⓘ',
}
</script>

<template>
  <view class="yl-notice" :class="`yl-notice--${type}`">
    <text class="yl-notice__icon">{{ ICONS[type] }}</text>
    <view class="min-w-0 flex-1">
      <slot>{{ text }}</slot>
    </view>
  </view>
</template>
