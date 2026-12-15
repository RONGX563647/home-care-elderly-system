<!-- 导出报表 -->
<template>
  <FaDialog
    v-model="visible"
    title="导出报表"
    size="sm"
    form-mode="create"
    confirm-text="提交申请"
    @confirm="submit"
  >
    <p class="ylms-tiny mb-3">导出须业务与数据双重审批，文件带水印与操作留痕。</p>

    <h4 class="mb-2 text-sm font-semibold">导出内容</h4>
    <div class="ylms-check">
      <label class="ylms-check__row is-no">
        <ElCheckbox v-model="withOrders" />
        <span class="ylms-check__text">工单明细（含老人姓名、地址）</span>
        <span class="ylms-check__state">敏感</span>
      </label>
      <label class="ylms-check__row is-no">
        <ElCheckbox v-model="withSubsidy" />
        <span class="ylms-check__text">补贴汇总</span>
        <span class="ylms-check__state">敏感</span>
      </label>
      <label class="ylms-check__row">
        <ElCheckbox v-model="withHealth" />
        <span class="ylms-check__text">健康档案字段</span>
        <span class="ylms-check__state">需单独授权</span>
      </label>
    </div>

    <h4 class="mt-3 mb-2 text-sm font-semibold">导出审批</h4>
    <ElRow :gutter="12">
      <ElCol :span="12">
        <div class="mb-1 text-xs text-g-500">业务审批人</div>
        <ElSelect v-model="bizApprover" class="w-full">
          <ElOption label="民政 张莉" value="民政 张莉" />
          <ElOption label="街道 王主任" value="街道 王主任" />
        </ElSelect>
      </ElCol>
      <ElCol :span="12">
        <div class="mb-1 text-xs text-g-500">数据审批人</div>
        <ElSelect v-model="dataApprover" class="w-full">
          <ElOption label="数据组 陈昊" value="数据组 陈昊" />
        </ElSelect>
      </ElCol>
    </ElRow>

    <YlmsNote class="mt-3" tone="warn">
      导出文件自动添加水印（账号 + 时间），异常导出将触发安全告警（Z4 审计域）。
    </YlmsNote>

    <template #footer>
      <div class="flex justify-end gap-2">
        <ElButton @click="visible = false">取消</ElButton>
        <ElButton type="primary" @click="submit">提交申请</ElButton>
      </div>
    </template>
  </FaDialog>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";

defineOptions({ name: "YlmsReportExport" });

const props = defineProps<{ modelValue: boolean }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const withOrders = ref(true);
const withSubsidy = ref(true);
const withHealth = ref(false);
const bizApprover = ref("民政 张莉");
const dataApprover = ref("数据组 陈昊");

function submit() {
  if (!withOrders.value && !withSubsidy.value && !withHealth.value)
    return ElMessage.warning("请至少选择一项导出内容");
  visible.value = false;
  ElMessage.success("导出申请已提交双审批");
}
</script>
