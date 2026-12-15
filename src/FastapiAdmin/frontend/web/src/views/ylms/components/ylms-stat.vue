<!-- 居家养老管理端 · 指标卡 -->
<template>
  <div class="ylms-stat" :class="toneClass">
    <div class="ylms-stat__label">
      <FaSvgIcon v-if="icon" :icon="icon" class="text-sm" />
      {{ label }}
    </div>
    <div class="ylms-stat__value">
      {{ value }}<small v-if="unit">{{ unit }}</small>
    </div>
    <div class="ylms-stat__foot">
      <span>{{ detail }}</span>
      <b v-if="note" :class="noteClass">{{ note }}</b>
    </div>
  </div>
</template>

<script setup lang="ts">
defineOptions({ name: "YlmsStat" });

const props = withDefaults(
  defineProps<{
    label: string;
    value: string | number;
    unit?: string;
    detail?: string;
    note?: string;
    icon?: string;
    tone?: "" | "primary" | "success" | "warning" | "danger";
  }>(),
  { unit: "", detail: "", note: "", icon: "", tone: "" }
);

const toneClass = computed(() => (props.tone ? `is-${props.tone}` : ""));
const noteClass = computed(() =>
  props.tone === "danger" ? "is-danger" : props.tone === "warning" ? "is-warning" : ""
);
</script>
