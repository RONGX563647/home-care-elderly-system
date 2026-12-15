<!-- 新增服务商 -->
<template>
  <FaDialog
    title="新增 / 编辑服务商"
    v-model="visible" size="md" form-mode="create" confirm-text="提交备案" @confirm="submit">
    <div class="flex flex-col gap-3">
      <ElRow :gutter="12">
        <ElCol :span="12">
          <div class="mb-1 text-xs text-g-500">服务商名称 *</div>
          <ElInput v-model="form.name" placeholder="如：康乐家政服务有限公司" />
        </ElCol>
        <ElCol :span="12">
          <div class="mb-1 text-xs text-g-500">统一社会信用代码 *</div>
          <ElInput v-model="form.creditCode" placeholder="91310000MA1FL..." />
        </ElCol>
      </ElRow>

      <ElRow :gutter="12">
        <ElCol :span="12">
          <div class="mb-1 text-xs text-g-500">资质编号</div>
          <ElInput v-model="form.license" placeholder="沪家政2026-0xxx" />
        </ElCol>
        <ElCol :span="12">
          <div class="mb-1 text-xs text-g-500">签约年度</div>
          <ElSelect v-model="form.year" class="w-full">
            <ElOption label="2026" value="2026" />
            <ElOption label="2027" value="2027" />
          </ElSelect>
        </ElCol>
      </ElRow>

      <div>
        <h4 class="mb-2 text-sm font-semibold">服务范围</h4>
        <ElCheckboxGroup v-model="form.scope" class="flex flex-wrap gap-2">
          <ElCheckbox v-for="c in categories" :key="c" :value="c" border size="small">{{ c }}</ElCheckbox>
        </ElCheckboxGroup>
      </div>

      <YlmsNote tone="info">服务范围决定派单候选集合；新增服务商须经民政备案后生效。</YlmsNote>
    </div>
  </FaDialog>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";

defineOptions({ name: "YlmsProviderForm" });

const props = defineProps<{ modelValue: boolean }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const categories = ["助餐", "助浴", "助洁", "助医", "助行", "助急", "护理", "关怀", "文娱"];

const form = reactive({ name: "", creditCode: "", license: "", year: "2026", scope: [] as string[] });

watch(
  () => props.modelValue,
  (open) => {
    if (!open) return;
    Object.assign(form, { name: "", creditCode: "", license: "", year: "2026", scope: [] });
  }
);

function submit() {
  if (!form.name || !form.creditCode) {
    ElMessage.warning("请填写服务商名称与统一社会信用代码");
    return;
  }
  visible.value = false;
  ElMessage.success("服务商已提交备案，待民政审核");
}
</script>
