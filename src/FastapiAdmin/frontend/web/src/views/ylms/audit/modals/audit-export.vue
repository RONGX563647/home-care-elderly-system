<!-- 导出审计日志 -->
<template>
  <FaDialog
    v-model="visible"
    title="导出审计日志"
    size="sm"
    form-mode="create"
    confirm-text="提交"
    @confirm="submit"
  >
    <p class="ylms-tiny mb-3">审计日志不可修改，导出留痕。</p>

    <div class="mb-3">
      <div class="mb-1 text-xs text-g-500">时间范围</div>
      <ElSelect v-model="range" class="w-full">
        <ElOption label="近 7 天" value="近 7 天" />
        <ElOption label="近 30 天" value="近 30 天" />
        <ElOption label="自定义" value="自定义" />
      </ElSelect>
    </div>
    <div>
      <div class="mb-1 text-xs text-g-500">操作类型</div>
      <ElSelect v-model="action" class="w-full">
        <ElOption label="全部" value="全部" />
        <ElOption label="登录" value="登录" />
        <ElOption label="查询" value="查询" />
        <ElOption label="导出" value="导出" />
        <ElOption label="修改" value="修改" />
      </ElSelect>
    </div>

    <YlmsNote class="mt-3" tone="warn">
      日志保存 ≥3 年；导出文件带水印与双审批记录。
    </YlmsNote>

    <template #footer>
      <div class="flex justify-end gap-2">
        <ElButton @click="visible = false">取消</ElButton>
        <ElButton type="primary" @click="submit">提交</ElButton>
      </div>
    </template>
  </FaDialog>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";

defineOptions({ name: "YlmsAuditExport" });

const props = defineProps<{ modelValue: boolean }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const range = ref("近 7 天");
const action = ref("全部");

function submit() {
  visible.value = false;
  ElMessage.success("审计日志导出申请已提交");
}
</script>
