<!-- 规则版本历史 -->
<template>
  <FaDialog
    v-model="visible"
    title="规则版本历史"
    size="md"
    form-mode="detail"
    confirm-text="关闭"
  >
    <p class="ylms-tiny mb-3">历史工单按其发生时的规则版本结算。</p>

    <div class="ylms-check">
      <div class="ylms-check__row is-ok">
        <span class="ylms-check__mark">4</span>
        <span class="ylms-check__text">
          R-2026Q4
          <small>2026-10-01 生效 · 助餐价格 16→18 元</small>
        </span>
        <span class="ylms-check__state">当前</span>
      </div>
      <div class="ylms-check__row">
        <span class="ylms-check__mark">3</span>
        <span class="ylms-check__text">
          R-2026Q3
          <small>2026-07-01 生效 · 助浴补贴 75%→80%</small>
        </span>
        <span class="ylms-check__state">历史</span>
      </div>
      <div class="ylms-check__row">
        <span class="ylms-check__mark">2</span>
        <span class="ylms-check__text">
          R-2026Q2
          <small>2026-04-01 生效 · 初始版本</small>
        </span>
        <span class="ylms-check__state">历史</span>
      </div>
    </div>

    <YlmsNote class="mt-3" tone="info">
      规则版本号写入工单与账单（rule_version），保证「账单可复算」。
    </YlmsNote>
  </FaDialog>
</template>

<script setup lang="ts">
defineOptions({ name: "YlmsRuleHistory" });

const props = defineProps<{ modelValue: boolean }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});
</script>
