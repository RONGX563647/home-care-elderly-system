<!-- 评估管理 -->
<template>
  <FaDialog
    title="评估任务管理"
    v-model="visible" size="lg" form-mode="detail" confirm-text="关闭">
    <div class="ylms-grid-3">
      <YlmsStat label="本月评估" :value="412" unit="人" detail="平均耗时" note="1.8 天" />
      <YlmsStat label="复评到期" :value="318" unit="人" detail="30 天内" />
      <YlmsStat label="已逾期" :value="2" unit="人" detail="需立即安排" tone="danger" />
    </div>

    <div class="ylms-check mt-3">
      <div
        v-for="e in ylms.elders"
        :key="e.id"
        class="ylms-check__row"
        :class="e.overdue ? 'is-no' : 'is-ok'"
      >
        <span class="ylms-check__mark">{{ e.overdue ? "!" : "✓" }}</span>
        <span class="ylms-check__text">
          {{ e.name }}
          <small>最近评估 {{ e.lastAssess }} · 复评 {{ e.nextAssess }}{{ e.overdue ? " · 已逾期" : "" }}</small>
        </span>
        <span class="ylms-check__state">{{ abilityText(e.ability) }}</span>
      </div>
    </div>

    <YlmsNote class="mt-3" tone="info">
      统一 ADL 六项判定，评估可复算；街道间标准不一的问题由此消除（抽查偏差 18% → ≤3%）。
    </YlmsNote>

    <template #footer>
      <div class="flex justify-end gap-2">
        <ElButton @click="sampling">5% 抽检</ElButton>
        <ElButton type="primary" @click="visible = false">关闭</ElButton>
      </div>
    </template>
  </FaDialog>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import { abilityText, ylms } from "../../shared/store";

defineOptions({ name: "YlmsAssessList" });

const props = defineProps<{ modelValue: boolean }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

function sampling() {
  ElMessage.success("已安排 5% 抽检复核 21 人");
}
</script>
