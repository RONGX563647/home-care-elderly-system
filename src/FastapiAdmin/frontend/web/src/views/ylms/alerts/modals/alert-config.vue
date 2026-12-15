<!-- 告警规则配置 -->
<template>
  <FaDialog
    title="告警规则配置"
    v-model="visible" size="md" form-mode="update" confirm-text="保存并发布" @confirm="submit">
    <div class="flex flex-col gap-3">
      <ElRow :gutter="12">
        <ElCol :span="12">
          <div class="mb-1 text-xs text-g-500">L1 响应时限</div>
          <ElInput v-model="l1" />
        </ElCol>
        <ElCol :span="12">
          <div class="mb-1 text-xs text-g-500">升级目标</div>
          <ElSelect v-model="target" class="w-full">
            <ElOption label="街道值班手机" value="街道值班手机" />
            <ElOption label="值班领导" value="值班领导" />
          </ElSelect>
        </ElCol>
      </ElRow>
      <ElRow :gutter="12">
        <ElCol :span="12">
          <div class="mb-1 text-xs text-g-500">L2 响应时限</div>
          <ElInput v-model="l2" />
        </ElCol>
        <ElCol :span="12">
          <div class="mb-1 text-xs text-g-500">设备离线判定</div>
          <ElSelect v-model="offline" class="w-full">
            <ElOption label="心跳超时 3 次（15 分钟）" value="3" />
            <ElOption label="心跳超时 5 次（25 分钟）" value="5" />
          </ElSelect>
        </ElCol>
      </ElRow>

      <div>
        <h4 class="mb-2 text-sm font-semibold">风险放大因子</h4>
        <div class="ylms-check">
          <div class="ylms-check__row is-ok">
            <span class="ylms-check__mark">✓</span>
            <span class="ylms-check__text">独居老人（权重 +20%）</span>
            <span class="ylms-check__state">启用</span>
          </div>
          <div class="ylms-check__row is-ok">
            <span class="ylms-check__mark">✓</span>
            <span class="ylms-check__text">重度失能（权重 +20%）</span>
            <span class="ylms-check__state">启用</span>
          </div>
          <div class="ylms-check__row">
            <span class="ylms-check__mark">○</span>
            <span class="ylms-check__text">无紧急联系人（权重 +30%）</span>
            <span class="ylms-check__state">未启用</span>
          </div>
        </div>
      </div>

      <YlmsNote tone="info">规则版本 R-ALERT-2026Q4；历史告警按发生时点规则计算响应 SLA。</YlmsNote>
    </div>
  </FaDialog>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";

defineOptions({ name: "YlmsAlertConfig" });

const props = defineProps<{ modelValue: boolean }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const l1 = ref("30 秒");
const l2 = ref("5 分钟");
const target = ref("街道值班手机");
const offline = ref("3");

function submit() {
  visible.value = false;
  ElMessage.success("告警规则已发布，版本 R-ALERT-2026Q5");
}
</script>
