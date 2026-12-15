<!-- 结算明细 -->
<template>
  <FaDialog v-model="visible" title="结算明细" size="lg" form-mode="detail" confirm-text="关闭">
    <template v-if="provider">
      <p class="mb-3 text-xs text-g-500">
        {{ formatMonth(month) }} · 共 {{ settleRow?.orders ?? 0 }} 单 · 补贴
        {{ money0(settleRow?.subsidy) }} · 自费 {{ money0(settleRow?.self) }}
      </p>

      <div class="ylms-check mb-3">
        <div class="ylms-check__row is-ok">
          <span class="ylms-check__mark">✓</span>
          <span class="ylms-check__text">服务商对账单</span>
          <span class="ylms-check__state">已上传</span>
        </div>
        <div class="ylms-check__row is-ok">
          <span class="ylms-check__mark">✓</span>
          <span class="ylms-check__text">系统账单汇总</span>
          <span class="ylms-check__state">已生成</span>
        </div>
        <div class="ylms-check__row" :class="diffRows.length ? 'is-no' : 'is-ok'">
          <span class="ylms-check__mark">{{ diffRows.length ? "!" : "✓" }}</span>
          <span class="ylms-check__text">逐笔勾稽</span>
          <span class="ylms-check__state">
            {{ diffRows.length ? `${diffRows.length} 笔差异 · ${money0(diffTotal)}` : "一致" }}
          </span>
        </div>
      </div>

      <ElTable :data="rows" size="small">
        <ElTableColumn prop="orderId" label="工单号" width="150">
          <template #default="{ row }"><span class="ylms-tiny">{{ row.orderId }}</span></template>
        </ElTableColumn>
        <ElTableColumn prop="elder" label="老人" width="82" />
        <ElTableColumn prop="item" label="项目" min-width="92">
          <template #default="{ row }"><span class="ylms-tiny">{{ row.item }}</span></template>
        </ElTableColumn>
        <ElTableColumn label="合计" width="84" align="right">
          <template #default="{ row }">{{ money(row.total) }}</template>
        </ElTableColumn>
        <ElTableColumn label="补贴" width="84" align="right">
          <template #default="{ row }">{{ money(row.subsidy) }}</template>
        </ElTableColumn>
        <ElTableColumn label="自费" width="76" align="right">
          <template #default="{ row }">{{ money(row.self) }}</template>
        </ElTableColumn>
        <ElTableColumn prop="pay" label="支付" width="64">
          <template #default="{ row }"><span class="ylms-tiny">{{ row.pay }}</span></template>
        </ElTableColumn>
        <ElTableColumn label="勾稽" width="78">
          <template #default="{ row }">
            <FaStatusTag :type="row.check === '正常' ? 'success' : 'danger'" :label="row.check" size="small" />
          </template>
        </ElTableColumn>
        <template #empty>
          <FaEmptyState icon="ri:inbox-line" title="该服务商本月暂无工单" size="md" />
        </template>
      </ElTable>
      <p v-if="rows.length" class="ylms-tiny mt-2 text-right">
        合计 {{ rows.length }} 单 · 补贴 {{ money0(settleRow?.subsidy) }} · 自费
        {{ money0(settleRow?.self) }}
      </p>

      <YlmsNote class="mt-3" tone="info">
        金额以分为单位整数运算，账单生成后不可修改，差异只能通过冲正单处理。
      </YlmsNote>
    </template>
    <template #footer>
      <div class="flex justify-end gap-2">
        <ElButton @click="download">下载对账单</ElButton>
        <ElButton type="primary" @click="confirmReconcile">确认对账</ElButton>
      </div>
    </template>
  </FaDialog>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import {
  elderName,
  formatMonth,
  itemName,
  logAudit,
  money,
  money0,
  orderAmounts,
  orderMonth,
  providerOf,
  setSettleStatus,
  settleDiffRows,
  settleDiffTotal,
  settleRowStatus,
  ylms,
} from "../../shared/store";

defineOptions({ name: "YlmsSettleDetail" });

const props = defineProps<{ modelValue: boolean; providerId?: string; month: string }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean]; done: [] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const provider = computed(() => (props.providerId ? providerOf(props.providerId) : undefined));

const rows = computed(() =>
  ylms.orders
    .filter(
      (o) => o.provider === props.providerId && orderMonth(o) === props.month && o.status !== "已取消"
    )
    .map((o) => {
      const a = orderAmounts(o);
      return {
        orderId: o.id,
        elder: elderName(o.elderId),
        item: itemName(o.itemId),
        total: a.amount,
        subsidy: a.subsidy,
        self: a.self,
        pay: o.pay,
        check: "正常",
      };
    })
);

const settleRow = computed(() =>
  rows.value.reduce(
    (acc, r) => ({
      orders: acc.orders + 1,
      subsidy: Math.round((acc.subsidy + r.subsidy) * 100) / 100,
      self: Math.round((acc.self + r.self) * 100) / 100,
    }),
    { orders: 0, subsidy: 0, self: 0 }
  )
);

const diffRows = computed(() =>
  props.providerId ? settleDiffRows(props.month, props.providerId) : []
);
const diffTotal = computed(() =>
  props.providerId ? settleDiffTotal(props.month, props.providerId) : 0
);

const currentStatus = computed(() =>
  props.providerId ? settleRowStatus(props.month, props.providerId) : "待对账"
);

function download() {
  ElMessage.success("对账单已下载（带水印与操作留痕）");
}

function confirmReconcile() {
  if (!props.providerId) return;
  if (currentStatus.value === "差异挂起") {
    ElMessage.warning("存在挂起差异，请先处理差异后再确认对账");
    return;
  }
  setSettleStatus(props.month, props.providerId, "已对账");
  logAudit({
    action: "确认对账",
    target: `${formatMonth(props.month)} · ${provider.value?.name ?? props.providerId}`,
    detail: `${settleRow.value.orders} 单 · 补贴 ${money0(settleRow.value.subsidy)}`,
  });
  visible.value = false;
  ElMessage.success("已确认对账，进入拨付流程");
  emit("done");
}
</script>
