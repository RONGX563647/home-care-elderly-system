<!-- 差异处理 -->
<template>
  <FaDialog
    title="对账差异处置"
    v-model="visible" size="lg" form-mode="update" confirm-text="处置完成" @confirm="submit">
    <template v-if="provider">
      <YlmsNote tone="danger">
        发现 {{ rows.length }} 笔金额差异，合计 {{ money(diffTotal) }}。服务商对账单与系统账单在「助餐」项目上单价不一致。
      </YlmsNote>

      <ElTable :data="rows" size="small" class="mt-3">
        <ElTableColumn prop="orderId" label="工单号" width="150">
          <template #default="{ row }"><span class="ylms-tiny">{{ row.orderId }}</span></template>
        </ElTableColumn>
        <ElTableColumn prop="item" label="项目" width="112">
          <template #default="{ row }"><span class="ylms-tiny">{{ row.item }}</span></template>
        </ElTableColumn>
        <ElTableColumn label="系统账单" width="92" align="right">
          <template #default="{ row }">{{ money(row.sys) }}</template>
        </ElTableColumn>
        <ElTableColumn label="服务商对账" width="104" align="right">
          <template #default="{ row }">{{ money(row.pv) }}</template>
        </ElTableColumn>
        <ElTableColumn label="差额" width="80" align="right">
          <template #default="{ row }">
            <span class="text-(--el-color-danger)">+{{ money(row.diff) }}</span>
          </template>
        </ElTableColumn>
        <ElTableColumn prop="reason" label="原因" min-width="112">
          <template #default="{ row }"><span class="ylms-tiny">{{ row.reason }}</span></template>
        </ElTableColumn>
        <template #empty>
          <FaEmptyState icon="ri:shield-check-line" title="该服务商本月无差异" size="md" />
        </template>
      </ElTable>

      <div v-if="rows.length" class="ylms-tiny mt-2 text-right">
        合计 {{ rows.length }} 笔 · 差额 {{ money(diffTotal) }}
      </div>

      <h4 class="mt-3 mb-2 text-sm font-semibold">处置方式</h4>
      <ElRadioGroup v-model="mode" class="flex flex-wrap gap-2">
        <ElRadioButton value="以系统账单为准，服务商调整对账单">以系统账单为准</ElRadioButton>
        <ElRadioButton value="发起冲正单">发起冲正单</ElRadioButton>
        <ElRadioButton value="提交民政裁定">提交民政裁定</ElRadioButton>
      </ElRadioGroup>

      <div class="mt-3">
        <div class="mb-1 text-xs text-g-500">处置说明</div>
        <ElInput v-model="note" type="textarea" :rows="3" />
      </div>
    </template>
    <template #footer>
      <div class="flex justify-end gap-2">
        <ElButton @click="visible = false">稍后</ElButton>
        <ElButton @click="notify">通知服务商</ElButton>
        <ElButton type="primary" @click="submit">处置完成</ElButton>
      </div>
    </template>
  </FaDialog>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import {
  formatMonth,
  logAudit,
  money,
  providerOf,
  setSettleStatus,
  settleDiffRows,
  settleDiffTotal,
} from "../../shared/store";

defineOptions({ name: "YlmsReconcileDiff" });

const props = defineProps<{ modelValue: boolean; providerId?: string; month: string }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean]; done: [] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const provider = computed(() => (props.providerId ? providerOf(props.providerId) : undefined));
const mode = ref("以系统账单为准，服务商调整对账单");
const note = ref("价格目录 R-2026Q4 于 10-01 生效，服务商仍按旧价 R-2026Q3 结算，差异以系统账单为准。");

const rows = computed(() =>
  props.providerId ? settleDiffRows(props.month, props.providerId) : []
);
const diffTotal = computed(() =>
  props.providerId ? settleDiffTotal(props.month, props.providerId) : 0
);

function notify() {
  ElMessage.success("已通知服务商重新上传对账单");
}

function submit() {
  if (!props.providerId) return;
  setSettleStatus(props.month, props.providerId, "已对账");
  logAudit({
    action: "差异确认",
    target: `${formatMonth(props.month)} · ${provider.value?.name ?? props.providerId}`,
    detail: `${rows.value.length} 笔差异 ${money(diffTotal.value)} · ${mode.value}`,
  });
  visible.value = false;
  ElMessage.success("差异已处置，结算单解除挂起");
  emit("done");
}
</script>
