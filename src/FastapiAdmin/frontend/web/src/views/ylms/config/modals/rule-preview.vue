<!-- 规则变更影响预览 -->
<template>
  <FaDialog v-model="visible" title="规则变更影响预览" size="md" form-mode="detail" confirm-text="关闭">
    <YlmsNote tone="info">
      模拟计算：如将等级 2 月额度由 ¥600 调整为 ¥700，全区分摊影响如下。
    </YlmsNote>

    <div class="ylms-total mt-3">
      <div class="ylms-total__line"><span>受影响老人</span><b>4,120 人</b></div>
      <div class="ylms-total__line"><span>月度补贴增量</span><b>+¥412,000</b></div>
      <div class="ylms-total__line"><span>年度财政增量</span><b>+¥4,944,000</b></div>
      <div class="ylms-total__line is-big"><span>预算占比</span><b>+6.8%</b></div>
    </div>

    <YlmsNote class="mt-3" tone="warn">
      规则变更须评估财政承受能力，并保留 2 周缓冲期用于系统与培训同步。
    </YlmsNote>
  </FaDialog>
</template>

<script setup lang="ts">
defineOptions({ name: "YlmsRulePreview" });

const props = defineProps<{ modelValue: boolean }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});
</script>
