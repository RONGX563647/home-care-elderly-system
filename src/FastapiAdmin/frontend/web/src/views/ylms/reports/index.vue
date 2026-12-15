<!-- 统计报表 -->
<template>
  <YlmsPage
    title="统计报表"
    icon="ri:bar-chart-box-line"
    desc="工单量 · 响应时长 · 补贴执行 · 服务商排名（FR-15 / UC-10）"
    page-key="reports"
  >
    <template #actions>
      <ElSelect v-model="range" size="small" style="width: 116px">
        <ElOption label="本月" value="month" />
        <ElOption label="本季" value="quarter" />
        <ElOption label="本年" value="year" />
      </ElSelect>
      <ElButton size="small" @click="exportVisible = true">导出</ElButton>
      <ElButton size="small" type="primary" :icon="Refresh" @click="refresh">刷新数据</ElButton>
    </template>

    <ElRow :gutter="12">
      <ElCol :xs="24" :sm="12" :md="6">
        <YlmsStat label="本月工单" :value="'12,846'" unit="单" note="环比 +8.2%" tone="primary" icon="ri:file-list-3-line" />
      </ElCol>
      <ElCol :xs="24" :sm="12" :md="6">
        <YlmsStat label="工单线上率" :value="100" unit="%" note="目标 100%" tone="success" icon="ri:cloud-line" />
      </ElCol>
      <ElCol :xs="24" :sm="12" :md="6">
        <YlmsStat label="平均派单时长" :value="18" unit="分钟" note="目标 ≤30 分钟" tone="success" icon="ri:timer-line" />
      </ElCol>
      <ElCol :xs="24" :sm="12" :md="6">
        <YlmsStat label="结算差错率" :value="0.14" unit="%" note="目标 ≤0.2%" tone="success" icon="ri:error-warning-line" />
      </ElCol>
    </ElRow>

    <ElRow class="mt-3" :gutter="12">
      <ElCol :xs="24" :md="14">
        <YlmsCard title="近 7 日工单量" icon="ri:bar-chart-2-line">
          <template #extra>
            <span class="ylms-tiny">合计 {{ weekTotal }} 单</span>
          </template>
          <FaBarChart :data="ylms.charts.week" :x-axis-data="ylms.charts.weeks" height="220px" />
        </YlmsCard>
      </ElCol>
      <ElCol :xs="24" :md="10">
        <YlmsCard title="服务类别结构" icon="ri:pie-chart-line">
          <template #extra>
            <ElButton link type="primary" size="small" @click="$router.push('/ylms/config')">
              项目目录 ›
            </ElButton>
          </template>
          <YlmsRank :rows="catRows" />
          <YlmsNote class="mt-3" tone="info">
            发展型服务（关怀探访 / 文娱）占比 8%，较去年提升 3 个百分点。
          </YlmsNote>
        </YlmsCard>
      </ElCol>
    </ElRow>

    <ElRow class="mt-3" :gutter="12">
      <ElCol :xs="24" :md="14">
        <YlmsCard title="目标达成看板" icon="ri:focus-3-line">
          <template #extra>
            <FaStatusTag type="success" label="全部达标" size="small" />
          </template>
          <ElTable :data="goals" size="small">
            <ElTableColumn prop="name" label="指标" min-width="120">
              <template #default="{ row }"><span class="ylms-name">{{ row.name }}</span></template>
            </ElTableColumn>
            <ElTableColumn prop="base" label="基线" width="110">
              <template #default="{ row }"><span class="ylms-tiny">{{ row.base }}</span></template>
            </ElTableColumn>
            <ElTableColumn prop="target" label="目标" width="80">
              <template #default="{ row }"><span class="ylms-tiny">{{ row.target }}</span></template>
            </ElTableColumn>
            <ElTableColumn prop="current" label="当前" width="80">
              <template #default="{ row }"><b>{{ row.current }}</b></template>
            </ElTableColumn>
            <ElTableColumn label="状态" width="76">
              <template #default="{ row }">
                <FaStatusTag type="success" :label="row.status" size="small" />
              </template>
            </ElTableColumn>
          </ElTable>
        </YlmsCard>
      </ElCol>
      <ElCol :xs="24" :md="10">
        <div class="ylms-stack">
          <YlmsCard title="服务商排名" icon="ri:medal-line">
            <template #extra><span class="ylms-tiny">综合信用分</span></template>
            <YlmsRank :rows="providerRows" />
          </YlmsCard>
          <YlmsCard title="响应时长趋势" icon="ri:line-chart-line">
            <FaBarChart
              :data="[32, 26, 21, 18, 14, 11, 8]"
              :x-axis-data="['7月', '8月', '9月', '10月', '11月', '12月', '本周']"
              height="160px"
            />
            <YlmsNote class="mt-2" tone="info">
              告警响应时长由 25 分钟压缩至 8 秒，主要来自独立告警通道与自动升级链。
            </YlmsNote>
          </YlmsCard>
        </div>
      </ElCol>
    </ElRow>

    <!-- 后端运营报表：仅在后端数据源下展示，原有演示看板保持不变 -->
    <YlmsCard v-if="isRemote && backendReport" class="mt-3" title="后端运营报表" icon="ri:cloud-line">
      <template #extra>
        <span class="ylms-tiny">
          {{ backendReport.start }} ~ {{ backendReport.end }} · 接口 /eldercare/stats/report
        </span>
      </template>
      <div class="ylms-grid-4">
        <YlmsStat label="工单总数" :value="backendReport.order.total" unit="单" :detail="`告警 ${backendReport.alert.total} 条`" tone="primary" />
        <YlmsStat label="工单金额" :value="money0(fenToYuan(backendReport.order.amount))" :detail="`补贴 ${money0(fenToYuan(backendReport.order.subsidy))}`" />
        <YlmsStat label="自费金额" :value="money0(fenToYuan(backendReport.order.self))" detail="个人承担" />
        <YlmsStat
          label="告警平均响应"
          :value="backendReport.alert.avg_response_minutes"
          unit="分钟"
          :detail="`超时 ${backendReport.alert.overtime} 条`"
          :tone="backendReport.alert.overtime ? 'warning' : 'success'"
        />
      </div>
      <ElTable :data="backendReport.months" size="small" row-key="month" class="mt-3">
        <ElTableColumn prop="month" label="月份" width="110">
          <template #default="{ row }"><span class="ylms-tiny">{{ row.month }}</span></template>
        </ElTableColumn>
        <ElTableColumn prop="orders" label="工单数" width="96" align="right" />
        <ElTableColumn label="金额" min-width="120" align="right">
          <template #default="{ row }">
            <span class="ylms-table-num">{{ money0(fenToYuan(row.amount)) }}</span>
          </template>
        </ElTableColumn>
        <template #empty>
          <FaEmptyState icon="ri:inbox-line" title="后端该区间暂无月度数据" size="sm" />
        </template>
      </ElTable>
    </YlmsCard>

    <ReportExport v-model="exportVisible" />
  </YlmsPage>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import { Refresh } from "@element-plus/icons-vue";
import { isRemote, money0, ylms } from "../shared/store";
import { fenToYuan, loadReport, periodRange, type ReportPeriod } from "../shared/backend-stats";
import type { StatsReport } from "@/api/module_eldercare/types";
import ReportExport from "./modals/report-export.vue";

defineOptions({ name: "YlmsReports" });

const range = ref("month");
const exportVisible = ref(false);

const weekTotal = computed(() => ylms.charts.week.reduce((a, b) => a + b, 0));

const catRows = [
  { name: "助餐", value: 38, text: "38%" },
  { name: "助洁", value: 24, text: "24%" },
  { name: "助医", value: 14, text: "14%" },
  { name: "助浴", value: 9, text: "9%" },
  { name: "关怀探访", value: 8, text: "8%" },
  { name: "其他", value: 7, text: "7%" },
];

const goals = [
  { name: "工单线上率", base: "电话 / 纸质", target: "100%", current: "100%", status: "达标" },
  { name: "丢单率", base: "3.1%", target: "≤0.5%", current: "0.0%", status: "达标" },
  { name: "结算差错率", base: "5.4%", target: "≤0.2%", current: "0.14%", status: "达标" },
  { name: "签到签退率", base: "自报", target: "100%", current: "99.8%", status: "达标" },
  { name: "关键服务留证率", base: "无", target: "≥95%", current: "97.2%", status: "达标" },
  { name: "告警响应时长", base: "25 分钟", target: "≤30 秒", current: "8 秒", status: "达标" },
  { name: "月度对账工时", base: "2 人 5 天", target: "≤1 天", current: "0.6 天", status: "达标" },
  { name: "建档覆盖率", base: "分散", target: "100%", current: "100%", status: "达标" },
];

const providerRows = computed(() =>
  [...ylms.providers]
    .sort((a, b) => b.credit - a.credit)
    .map((p) => ({
      name: p.name.slice(0, 8),
      value: p.credit,
      text: String(p.credit),
      tone: (p.credit >= 90 ? "success" : p.credit >= 85 ? "" : "warning") as
        | ""
        | "success"
        | "warning",
    }))
);

// ──────── 后端运营报表（仅 remote 模式） ────────

const backendReport = ref<StatsReport | null>(null);

/** 报表区间跟随页头的「本月 / 本季 / 本年」，以演示时钟为基准 */
const backendRange = computed(() =>
  periodRange(range.value as ReportPeriod, ylms.today)
);

watch(
  [isRemote, backendRange],
  async ([remote, [start, end]]) => {
    if (!remote) {
      backendReport.value = null;
      return;
    }
    backendReport.value = await loadReport(start, end);
  },
  { immediate: true }
);

function refresh() {
  ElMessage.success("报表数据已刷新");
}
</script>
