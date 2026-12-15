<!-- 生成月度拨付单 -->
<template>
  <FaDialog
    title="生成拨付单"
    v-model="visible" size="md" form-mode="update" confirm-text="审核通过并生成" @confirm="submit">
    <div class="ylms-total">
      <div class="ylms-total__line"><span>结算月份</span><span>{{ formatMonth(month) }}</span></div>
      <div class="ylms-total__line"><span>可拨付服务商</span><span>{{ totals.providers }} 家</span></div>
      <div class="ylms-total__line"><span>工单</span><span>{{ totals.orders.toLocaleString() }} 单</span></div>
      <div class="ylms-total__line"><span>自费合计</span><span>{{ money(totals.self) }}</span></div>
      <div class="ylms-total__line is-big"><span>拨付金额</span><span>{{ money(totals.subsidy) }}</span></div>
    </div>

    <YlmsNote class="mt-3" tone="warn">
      <template v-if="excluded.length">
        存在 {{ excluded.length }} 家未就绪服务商（{{ excludedText }}），其拨付单将单独生成，不阻塞其他服务商拨付。
      </template>
      <template v-else>本月服务商均已确认对账且无挂起差异，可一次性生成拨付单。</template>
    </YlmsNote>

    <h4 class="mt-3 mb-2 text-sm font-semibold">审核流程</h4>
    <ElSteps :active="2" simple>
      <ElStep title="系统汇总" status="finish" />
      <ElStep title="财务复核" status="finish" />
      <ElStep title="民政审核" status="process" />
      <ElStep title="拨付" />
    </ElSteps>

    <div class="mt-3">
      <div class="mb-1 text-xs text-g-500">审核意见</div>
      <ElInput v-model="opinion" type="textarea" :rows="2" />
    </div>
  </FaDialog>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import {
  formatMonth,
  logAudit,
  money,
  payableProviders,
  providerSettleRows,
  setSettleStatus,
} from "../../shared/store";

defineOptions({ name: "YlmsApproveSubsidy" });

const props = defineProps<{ modelValue: boolean; month: string }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean]; done: [count: number] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const allRows = computed(() => providerSettleRows(props.month));
const payable = computed(() => payableProviders(props.month));

const totals = computed(() =>
  payable.value.reduce(
    (acc, p) => ({
      orders: acc.orders + p.orders,
      subsidy: Math.round((acc.subsidy + p.subsidy) * 100) / 100,
      self: Math.round((acc.self + p.self) * 100) / 100,
      providers: acc.providers + 1,
    }),
    { orders: 0, subsidy: 0, self: 0, providers: 0 }
  )
);

const excluded = computed(() =>
  allRows.value.filter((r) => !payable.value.some((p) => p.provider === r.provider))
);
const excludedText = computed(() =>
  excluded.value.map((r) => `${r.name.slice(0, 4)}（${r.status}）`).join("、")
);

const opinion = ref("本月补贴金额与工单量匹配，同意拨付；差异挂起部分待处置后补拨。");

function submit() {
  if (!payable.value.length) {
    ElMessage.warning("当前没有满足拨付条件的服务商（需已确认对账且无挂起差异）");
    return;
  }
  // 先快照，避免置「已拨付」后 payable 变为空导致统计/审计写成 0
  const list = [...payable.value];
  const count = list.length;
  const subsidy = totals.value.subsidy;
  list.forEach((p) => setSettleStatus(props.month, p.provider, "已拨付"));
  logAudit({
    action: "生成拨付单",
    target: `${formatMonth(props.month)} 民政拨付单`,
    detail: `${count} 家 · 补贴 ${money(subsidy)}`,
  });
  visible.value = false;
  ElMessage.success(`拨付单已生成并提交财务：${count} 家 · ${money(subsidy)}`);
  emit("done", count);
}
</script>
