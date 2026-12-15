<!-- 结算对账 -->
<template>
  <YlmsPage
    title="结算对账"
    icon="ri:money-cny-circle-line"
    desc="规则计算 + 四方勾稽（账单 × 支付流水 × 服务商对账单 × 民政拨付单）（FR-09 / FR-10）"
    page-key="settle"
  >
    <template #actions>
      <ElSelect v-model="month" size="small" style="width: 132px">
        <ElOption v-for="m in settleMonths" :key="m" :label="formatMonth(m)" :value="m" />
      </ElSelect>
      <ElButton size="small" @click="ruleVisible = true">对账规则</ElButton>
      <ElButton size="small" type="primary" @click="approveVisible = true">生成拨付单</ElButton>
    </template>

    <div class="ylms-grid-3">
      <YlmsStat label="本月工单" :value="totals.orders.toLocaleString()" unit="单" detail="已产生结算关系" note="100%" />
      <YlmsStat label="补贴金额" :value="money0(totals.subsidy)" detail="民政承担" />
      <YlmsStat label="自费金额" :value="money0(totals.self)" detail="账单合计" />
      <YlmsStat
        label="差异挂起"
        :value="diffCount"
        unit="家"
        :detail="diffCount ? `${diffCount} 家 · 差额 ${money0(diffTotal)}` : '无挂起差异'"
        :tone="diffCount ? 'danger' : 'success'"
      />
    </div>

    <div class="ylms-grid-2">
      <YlmsCard title="服务商结算单" icon="ri:file-chart-line">
        <template #extra>
          <span class="ylms-tiny">{{ formatMonth(month) }} · 按工单实时聚合</span>
        </template>
        <ElTable :data="rows" size="small" row-key="provider">
          <ElTableColumn label="服务商" min-width="122">
            <template #default="{ row }"><span class="ylms-name">{{ row.name }}</span></template>
          </ElTableColumn>
          <ElTableColumn prop="orders" label="工单数" width="76" align="right" />
          <ElTableColumn label="补贴额" width="98" align="right">
            <template #default="{ row }"><span class="ylms-table-num">{{ money0(row.subsidy) }}</span></template>
          </ElTableColumn>
          <ElTableColumn label="自费额" width="92" align="right">
            <template #default="{ row }"><span class="ylms-table-num">{{ money0(row.self) }}</span></template>
          </ElTableColumn>
          <ElTableColumn label="状态" width="84">
            <template #default="{ row }">
              <FaStatusTag :type="statusType(row.status)" :label="row.status" size="small" />
            </template>
          </ElTableColumn>
          <ElTableColumn label="操作" width="104" fixed="right">
            <template #default="{ row }">
              <ElButton
                v-if="row.status === '差异挂起'"
                link
                type="danger"
                size="small"
                @click="openDiff(row.provider)"
              >
                处理差异
              </ElButton>
              <ElButton link type="primary" size="small" @click="openDetail(row.provider)">明细</ElButton>
            </template>
          </ElTableColumn>
          <template #empty>
            <FaEmptyState icon="ri:inbox-line" title="该月份暂无结算工单" size="md" />
          </template>
        </ElTable>
      </YlmsCard>

      <div class="ylms-stack">
        <YlmsCard title="四方勾稽" icon="ri:links-line">
          <template #extra>
            <FaStatusTag
              :type="diffRows.length ? 'danger' : 'success'"
              :label="diffRows.length ? `差异 ${diffRows.length} 笔` : '全部一致'"
              size="small"
            />
          </template>
          <div class="ylms-check">
            <div class="ylms-check__row is-ok">
              <span class="ylms-check__mark">✓</span>
              <span class="ylms-check__text">系统账单汇总</span>
              <span class="ylms-check__state">{{ totals.orders.toLocaleString() }} 笔</span>
            </div>
            <div class="ylms-check__row" :class="payedAll ? 'is-ok' : 'is-no'">
              <span class="ylms-check__mark">{{ payedAll ? "✓" : "!" }}</span>
              <span class="ylms-check__text">支付流水</span>
              <span class="ylms-check__state">{{ paidOrders }} / {{ totals.orders }} 笔</span>
            </div>
            <div class="ylms-check__row" :class="diffCount ? 'is-no' : 'is-ok'">
              <span class="ylms-check__mark">{{ diffCount ? "!" : "✓" }}</span>
              <span class="ylms-check__text">
                服务商对账单{{ diffProviders.length ? `（${diffProviders.join("、")}）` : "" }}
              </span>
              <span class="ylms-check__state">
                {{ diffCount ? `差 ${diffRows.length} 笔 · ${money0(diffTotal)}` : "一致" }}
              </span>
            </div>
            <div class="ylms-check__row" :class="payable.length ? 'is-warn' : 'is-ok'">
              <span class="ylms-check__mark">{{ payable.length ? "…" : "✓" }}</span>
              <span class="ylms-check__text">民政拨付单</span>
              <span class="ylms-check__state">
                {{ payable.length ? `${payable.length} 家待拨付` : "本月已全部拨付" }}
              </span>
            </div>
          </div>
          <YlmsNote class="mt-3" tone="warn">
            差异自动挂起不超过 3 个工作日；差异明细须逐笔勾稽并留存处置结论。
          </YlmsNote>
          <div class="mt-3 flex gap-2">
            <ElButton size="small" type="primary" :disabled="!rows.length" @click="confirmReconcile">
              确认对账
            </ElButton>
            <ElButton
              v-if="diffRows.length"
              size="small"
              @click="openDiff(diffRows[0]!.provider)"
            >
              查看差异
            </ElButton>
          </div>
        </YlmsCard>

        <YlmsCard title="补贴执行进度" icon="ri:progress-2-line">
          <YlmsRank
            :rows="[
              { name: '高龄津贴', value: 96, text: '96%', tone: 'success' },
              { name: '失能护理', value: 88, text: '88%' },
              { name: '政府购买', value: 74, text: '74%', tone: 'warning' },
            ]"
          />
          <YlmsNote class="mt-3" tone="info">
            补贴规则由民政制定，系统只负责执行；规则变更走版本化配置，不改代码。
          </YlmsNote>
        </YlmsCard>

        <YlmsCard title="资金构成" icon="ri:pie-chart-line">
          <FaRingChart
            :data="fundData"
            height="170px"
            center-text="按分计算"
            show-legend
            legend-position="right"
          />
        </YlmsCard>
      </div>
    </div>

    <!-- 后端结算行：仅在后端数据源下展示，演示表格保持原样 -->
    <YlmsCard v-if="isRemote && backendSettle" title="后端结算行" icon="ri:cloud-line">
      <template #extra>
        <span class="ylms-tiny">
          {{ backendSettle.month }} · 工单 {{ backendSettle.totals.orders }} 单 · 合计
          {{ money0(fenToYuan(backendSettle.totals.amount)) }}
        </span>
      </template>
      <ElTable :data="backendSettle.rows" size="small" row-key="provider_id">
        <ElTableColumn label="服务商" min-width="122">
          <template #default="{ row }"><span class="ylms-name">{{ row.provider_name }}</span></template>
        </ElTableColumn>
        <ElTableColumn prop="orders" label="工单数" width="76" align="right" />
        <ElTableColumn label="结算金额" width="104" align="right">
          <template #default="{ row }"><span class="ylms-table-num">{{ money0(fenToYuan(row.amount)) }}</span></template>
        </ElTableColumn>
        <ElTableColumn label="补贴额" width="98" align="right">
          <template #default="{ row }"><span class="ylms-table-num">{{ money0(fenToYuan(row.subsidy)) }}</span></template>
        </ElTableColumn>
        <ElTableColumn label="自费额" width="92" align="right">
          <template #default="{ row }"><span class="ylms-table-num">{{ money0(fenToYuan(row.self)) }}</span></template>
        </ElTableColumn>
        <ElTableColumn label="状态" width="84">
          <template #default="{ row }">
            <FaStatusTag :type="statusType(row.status)" :label="row.status" size="small" />
          </template>
        </ElTableColumn>
        <template #empty>
          <FaEmptyState icon="ri:inbox-line" title="后端该月份暂无结算数据" size="sm" />
        </template>
      </ElTable>
    </YlmsCard>

    <YlmsNote tone="info">
      金额以分为单位整数运算；账单生成后不可修改，差异只能通过冲正单处理（FR-10 / NFR-09）。
    </YlmsNote>

    <SettleDetail v-model="detailVisible" :provider-id="activeProvider" :month="month" />
    <ReconcileDiff v-model="diffVisible" :provider-id="activeProvider" :month="month" />
    <ReconcileRule v-model="ruleVisible" />
    <ApproveSubsidy v-model="approveVisible" :month="month" @done="afterApprove" />
  </YlmsPage>
</template>

<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { ElMessage } from "element-plus";
import {
  formatMonth,
  isRemote,
  logAudit,
  money0,
  monthDiffTotal,
  monthTotals,
  orderMonth,
  payableProviders,
  providerSettleRows,
  setSettleStatus,
  settleDiffRows,
  settleMonths,
  statusType,
  ylms,
} from "../shared/store";
import { fenToYuan, loadSettle } from "../shared/backend-stats";
import type { StatsSettle } from "@/api/module_eldercare/types";
import SettleDetail from "./modals/settle-detail.vue";
import ReconcileDiff from "./modals/reconcile-diff.vue";
import ReconcileRule from "./modals/reconcile-rule.vue";
import ApproveSubsidy from "./modals/approve-subsidy.vue";

defineOptions({ name: "YlmsSettle" });

/** 默认选中最新有工单的月份 */
const month = ref(settleMonths.value[0] ?? ylms.today.slice(0, 7));

const rows = computed(() => providerSettleRows(month.value));
const totals = computed(() => monthTotals(month.value));
const payable = computed(() => payableProviders(month.value));

const paidOrders = computed(
  () =>
    ylms.orders.filter((o) => o.provider && o.pay === "已付" && orderMonth(o) === month.value)
      .length
);
const payedAll = computed(() => totals.value.orders > 0 && paidOrders.value >= totals.value.orders);

const diffRows = computed(() =>
  rows.value
    .filter((r) => r.status === "差异挂起")
    .flatMap((r) => settleDiffRows(month.value, r.provider).map((d) => ({ ...d, provider: r.provider })))
);
const diffCount = computed(() => rows.value.filter((p) => p.status === "差异挂起").length);
const diffProviders = computed(() =>
  rows.value.filter((p) => p.status === "差异挂起").map((p) => p.name.slice(0, 4))
);
const diffTotal = computed(() => monthDiffTotal(month.value));

// ──────── 后端结算行（仅 remote 模式） ────────

const backendSettle = ref<StatsSettle | null>(null);

/**
 * 月份切换与数据源切换都会触发重拉：演示表格的行为不变，后端区块独立加载，
 * 失败时清空（区块隐藏），不影响任何现有交互。
 */
watch(
  [isRemote, month],
  async ([remote, m]) => {
    if (!remote) {
      backendSettle.value = null;
      return;
    }
    backendSettle.value = await loadSettle(m);
  },
  { immediate: true }
);

const fundData = computed(() => [
  { name: "民政补贴", value: totals.value.subsidy },
  { name: "个人自费", value: totals.value.self },
]);

const activeProvider = ref("PV-03");
const detailVisible = ref(false);
const diffVisible = ref(false);
const ruleVisible = ref(false);
const approveVisible = ref(false);

function openDetail(id: string) {
  activeProvider.value = id;
  detailVisible.value = true;
}

function openDiff(id: string) {
  activeProvider.value = id;
  diffVisible.value = true;
}

/** 确认对账：写 settleStatus 并留审计 */
function confirmReconcile() {
  const pending = rows.value.filter((r) => r.status === "待对账");
  if (!pending.length) {
    ElMessage.info("当前月份所有服务商均已完成对账");
    return;
  }
  pending.forEach((r) => setSettleStatus(month.value, r.provider, "已对账"));
  logAudit({
    action: "确认对账",
    target: `${formatMonth(month.value)} 结算单`,
    detail: `确认 ${pending.length} 家服务商对账（${pending.map((p) => p.name.slice(0, 4)).join("、")}）`,
  });
  ElMessage.success(`已确认 ${pending.length} 家服务商对账，进入拨付流程`);
}

function afterApprove(count: number) {
  if (count > 0) ElMessage.success(`拨付单已生成，覆盖 ${count} 家服务商`);
}
</script>
