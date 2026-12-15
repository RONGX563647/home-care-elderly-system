<script setup lang="ts">
/**
 * 状态胶囊：工单状态 / 能力等级 / 补贴资格等
 * tone 语义与 Web 端 FaStatusTag 对齐：success / warning / danger / primary / info
 */
withDefaults(defineProps<{
  text: string
  tone?: 'success' | 'warning' | 'danger' | 'primary' | 'info' | 'violet' | 'orange'
  plain?: boolean
}>(), {
  tone: 'info',
  plain: false,
})
</script>

<template>
  <text class="yl-pill" :class="[`yl-pill--${tone}`, { 'yl-pill--plain': plain }]">{{ text }}</text>
</template>
