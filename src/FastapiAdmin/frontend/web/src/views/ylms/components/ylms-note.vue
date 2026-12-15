<!-- 居家养老管理端 · 提示条（对应原型的 notice 组件） -->
<template>
  <div class="ylms-note" :class="`is-${tone}`">
    <FaSvgIcon class="ylms-note__icon" :icon="resolvedIcon" />
    <span><slot /></span>
  </div>
</template>

<script setup lang="ts">
defineOptions({ name: "YlmsNote" });

const props = withDefaults(
  defineProps<{ tone?: "info" | "warn" | "danger" | "success"; icon?: string }>(),
  { tone: "info", icon: "" }
);

const resolvedIcon = computed(() => {
  if (props.icon) return props.icon;
  return {
    info: "ri:information-line",
    warn: "ri:alert-line",
    danger: "ri:error-warning-line",
    success: "ri:checkbox-circle-line",
  }[props.tone];
});
</script>
