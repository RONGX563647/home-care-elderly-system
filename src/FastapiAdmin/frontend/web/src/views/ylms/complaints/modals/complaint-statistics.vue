<!-- 投诉分析 -->
<template>
  <FaDialog v-model="visible" title="投诉分析" size="md" form-mode="detail" confirm-text="关闭">
    <ElRow :gutter="12">
      <ElCol :span="6">
        <YlmsStat label="本月投诉" :value="18" unit="件" note="环比 -2" tone="primary" />
      </ElCol>
      <ElCol :span="6">
        <YlmsStat label="投诉成立" :value="4" unit="件" note="成立率 22%" tone="warning" />
      </ElCol>
      <ElCol :span="6">
        <YlmsStat label="按期办结" :value="100" unit="%" note="24h 回访达标" tone="success" />
      </ElCol>
      <ElCol :span="6">
        <YlmsStat label="平均处置" :value="7.4" unit="小时" note="目标 ≤24h" tone="success" />
      </ElCol>
    </ElRow>

    <h4 class="mt-4 mb-2 text-sm font-semibold">投诉类型分布</h4>
    <FaBarChart
      :data="typeData"
      :x-axis-data="typeNames"
      :height="'200px'"
      :show-legend="false"
    />

    <h4 class="mt-4 mb-2 text-sm font-semibold">服务商投诉排名（近 90 天）</h4>
    <YlmsRank :rows="providerRows" />

    <h4 class="mt-4 mb-2 text-sm font-semibold">高频问题与整改</h4>
    <div class="ylms-check">
      <div class="ylms-check__row is-warn">
        <span class="ylms-check__mark">1</span>
        <span class="ylms-check__text">
          服务时长不足（6 件）
          <small>集中在压疮护理/助浴，已要求上传签退定位</small>
        </span>
        <span class="ylms-check__state">整改中</span>
      </div>
      <div class="ylms-check__row is-warn">
        <span class="ylms-check__mark">2</span>
        <span class="ylms-check__text">
          超时未到（4 件）
          <small>与调度半径过大有关，建议启用就近推荐</small>
        </span>
        <span class="ylms-check__state">整改中</span>
      </div>
      <div class="ylms-check__row">
        <span class="ylms-check__mark">3</span>
        <span class="ylms-check__text">费用争议（3 件）<small>已按 R-2026Q4 规则在账单页展示计费明细</small></span>
        <span class="ylms-check__state">已闭环</span>
      </div>
    </div>

    <template #footer>
      <div class="flex justify-end gap-2">
        <ElButton @click="exportReport">导出分析报告</ElButton>
        <ElButton type="primary" @click="visible = false">关闭</ElButton>
      </div>
    </template>
  </FaDialog>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import { providerName, ylms } from "../../shared/store";

defineOptions({ name: "YlmsComplaintStatistics" });

const props = defineProps<{ modelValue: boolean }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const typeNames = ["时长不足", "态度", "费用", "超时", "质量", "其他"];
const typeData = [6, 4, 3, 4, 1, 0];

const providerRows = computed(() =>
  [...ylms.providers]
    .sort((a, b) => b.complaints - a.complaints)
    .map((p) => ({
      name: providerName(p.id, 8),
      value: p.complaints,
      text: `${p.complaints} 件`,
      tone: (p.complaints >= 8 ? "danger" : p.complaints >= 5 ? "warning" : "success") as
        | "danger"
        | "warning"
        | "success",
    }))
);

function exportReport() {
  ElMessage.success("投诉分析报告已生成（PDF）");
}
</script>
