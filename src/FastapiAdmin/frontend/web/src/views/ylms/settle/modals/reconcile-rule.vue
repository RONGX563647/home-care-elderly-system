<!-- 对账规则 -->
<template>
  <FaDialog
    title="对账规则"
    v-model="visible" size="md" form-mode="detail" confirm-text="关闭">
    <div class="ylms-check">
      <div class="ylms-check__row is-ok">
        <span class="ylms-check__mark">✓</span>
        <span class="ylms-check__text">账单差额容忍度：0 笔（严格一致）</span>
        <span class="ylms-check__state">启用</span>
      </div>
      <div class="ylms-check__row is-ok">
        <span class="ylms-check__mark">✓</span>
        <span class="ylms-check__text">日终对账时间：每日 01:00（T+1）</span>
        <span class="ylms-check__state">启用</span>
      </div>
      <div class="ylms-check__row is-ok">
        <span class="ylms-check__mark">✓</span>
        <span class="ylms-check__text">差异挂起上限：3 个工作日</span>
        <span class="ylms-check__state">启用</span>
      </div>
      <div class="ylms-check__row is-ok">
        <span class="ylms-check__mark">✓</span>
        <span class="ylms-check__text">账单锁定：生成后不可修改，仅冲正</span>
        <span class="ylms-check__state">启用</span>
      </div>
    </div>
    <YlmsNote class="mt-3" tone="info">
      补贴规则由民政制定、系统不得自行变更；金额全程整数运算，消除浮点误差。
    </YlmsNote>
  </FaDialog>
</template>

<script setup lang="ts">
defineOptions({ name: "YlmsReconcileRule" });

const props = defineProps<{ modelValue: boolean }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});
</script>
