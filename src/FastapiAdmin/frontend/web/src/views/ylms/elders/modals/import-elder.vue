<!-- 批量导入档案 -->
<template>
  <FaDialog
    title="批量导入档案"
    v-model="visible" size="md" form-mode="create" confirm-text="开始导入" @confirm="submit">
    <YlmsNote tone="warn">
      跨部门数据只读共享，须签订授权协议；导入前自动比对重复与冲突（FR-19）。
    </YlmsNote>

    <h4 class="mt-3 mb-2 text-sm font-semibold">导入来源</h4>
    <ElRadioGroup v-model="source">
      <ElRadioButton value="区人口库同步">区人口库同步</ElRadioButton>
      <ElRadioButton value="民政补贴库同步">民政补贴库同步</ElRadioButton>
      <ElRadioButton value="Excel 模板导入">Excel 模板导入</ElRadioButton>
    </ElRadioGroup>

    <h4 class="mt-3 mb-2 text-sm font-semibold">字段映射与冲突</h4>
    <div class="ylms-check">
      <div class="ylms-check__row is-ok">
        <span class="ylms-check__mark">✓</span>
        <span class="ylms-check__text">姓名 / 身份证 / 出生日期</span>
        <span class="ylms-check__state">自动匹配</span>
      </div>
      <div class="ylms-check__row is-ok">
        <span class="ylms-check__mark">✓</span>
        <span class="ylms-check__text">住址 · 已街道标准化</span>
        <span class="ylms-check__state">自动匹配</span>
      </div>
      <div class="ylms-check__row is-warn">
        <span class="ylms-check__mark">…</span>
        <span class="ylms-check__text">电话 / 家属信息 · 12.4% 缺失</span>
        <span class="ylms-check__state">需补录</span>
      </div>
      <div class="ylms-check__row is-no">
        <span class="ylms-check__mark">!</span>
        <span class="ylms-check__text">3 条身份证号重复</span>
        <span class="ylms-check__state">待人工处理</span>
      </div>
    </div>
  </FaDialog>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";

defineOptions({ name: "YlmsImportElder" });

const props = defineProps<{ modelValue: boolean }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const source = ref("区人口库同步");

function submit() {
  visible.value = false;
  ElMessage.success("已导入 128 条，3 条冲突已挂起");
}
</script>
