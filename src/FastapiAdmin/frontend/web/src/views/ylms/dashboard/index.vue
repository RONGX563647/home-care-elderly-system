<!-- 居家养老管理端 · 总览工作台 -->
<template>
  <YlmsPage
    title="总览工作台"
    icon="ri:dashboard-2-line"
    desc="实时工单 · 告警处置 · 服务资源 · 今日待办，一屏掌握辖区为老服务运行状况"
    page-key="dashboard"
  >
    <template #actions>
      <ElButton size="small" plain :icon="Refresh" @click="refresh">刷新</ElButton>
      <ElButton size="small" type="primary" :icon="Plus" @click="handleCreate">新建工单</ElButton>
    </template>

    <!-- 就地处置的 SOS 告警 -->
    <div v-if="heroAlert" class="ylms-sos">
      <div class="min-w-0">
        <span class="ylms-sos__live">未闭环告警 {{ openAlerts.length }} 条 · 需立即处置</span>
        <h3 class="ylms-sos__title">{{ elderName(heroAlert.elderId) }} · {{ heroAlert.type }}</h3>
        <p class="ylms-sos__desc">
          {{ heroAlert.addr }} · {{ heroAlert.time }} 触发 · 已等待 {{ elapsedOf(heroAlert) }} 秒
        </p>
      </div>
      <div class="ylms-sos__timer">
        <span class="ylms-sos__num">{{ elapsedOf(heroAlert) }}s</span>
        <span class="ylms-sos__track">
          <i :style="{ width: `${Math.min(100, (elapsedOf(heroAlert) / 30) * 100)}%` }" />
        </span>
        <ElButton size="small" @click="router.push('/ylms/alerts')">立即处置</ElButton>
      </div>
    </div>

    <!-- 后端实时指标：仅在后端数据水合成功后展示，演示模式完全隐藏 -->
    <YlmsCard v-if="isRemote && backendOverview" title="后端实时指标" icon="ri:cloud-line">
      <template #extra>
        <span class="ylms-tiny">{{ backendOverview.today }} · 接口 /eldercare/stats/overview</span>
      </template>
      <div class="ylms-grid-4">
        <YlmsStat label="老人档案" :value="backendOverview.elder.total" unit="人" :detail="`在服务 ${backendOverview.elder.in_service} 人`" tone="primary" />
        <YlmsStat label="服务工单" :value="backendOverview.order.total" unit="单" :detail="`未结算 ${backendOverview.order.unpaid} 单`" />
        <YlmsStat label="告警记录" :value="backendOverview.alert.total" unit="条" :detail="`未闭环 ${backendOverview.alert.open} · 超时 ${backendOverview.alert.overtime}`" :tone="backendOverview.alert.open ? 'danger' : 'success'" />
        <YlmsStat label="护理员" :value="backendOverview.caregiver.total" unit="人" :detail="`在岗 ${backendOverview.caregiver.on_duty} 人`" />
      </div>
      <div class="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1">
        <span class="ylms-tiny">
          服务商 {{ backendOverview.provider.total }} 家（在营 {{ backendOverview.provider.active }} 家 ·
          {{ pct(backendOverview.provider.active, backendOverview.provider.total) }}） · 待结算
          {{ backendOverview.pending_settle }} 单
        </span>
        <span class="ylms-tiny">
          近 7 日工单：
          <b v-for="(n, i) in backendOverview.week.counts" :key="i" class="ml-1">
            {{ backendOverview.week.labels[i] ?? "—" }} {{ n }}
          </b>
          <span class="ml-1">合计 {{ backendWeekTotal }} 单</span>
        </span>
      </div>
    </YlmsCard>

    <div class="ylms-grid-3">
      <YlmsStat
        label="待派单"
        icon="ri:inbox-unarchive-line"
        :value="waitingOrders"
        unit="单"
        detail="其中超时"
        :note="`${lateOrders} 单`"
        tone="warning"
      />
      <YlmsStat
        label="服务中"
        icon="ri:service-line"
        :value="doingOrders"
        unit="单"
        detail="准时率"
        note="96.4%"
        tone="success"
      />
      <YlmsStat
        label="今日完成"
        icon="ri:checkbox-circle-line"
        :value="finishedOrders"
        unit="单"
        detail="平均"
        note="1.6 单 / 人"
        tone="primary"
      />
      <YlmsStat
        label="待结算"
        icon="ri:money-cny-circle-line"
        :value="pendingSettle.length"
        unit="单"
        detail="金额"
        :note="money(pendingSettleAmount)"
      />
      <YlmsStat
        label="未闭环告警"
        icon="ri:alarm-warning-line"
        :value="openAlerts.length"
        unit="条"
        detail="30 秒未响应自动升级"
        note="立即处置"
        tone="danger"
      />
      <YlmsStat
        label="在岗护理员"
        icon="ri:user-heart-line"
        :value="onDutyCaregivers"
        unit="人"
        detail="覆盖网格"
        :note="`${mapPins.length} 个`"
      />
    </div>

    <div class="ylms-grid-2">
      <div class="ylms-stack">
        <YlmsCard title="实时工单" icon="ri:file-list-3-line">
          <template #extra>
            <span class="ylms-tiny">
              全部 {{ ylms.orders.length }} · 待派单 {{ waitingOrders }} · 服务中 {{ doingOrders }} · 已超时
              {{ lateOrders }}
            </span>
            <ElButton link type="primary" size="small" @click="router.push('/ylms/orders')">
              全部工单 ›
            </ElButton>
          </template>
          <ElTable :data="ylms.orders.slice(0, 8)" size="small" row-key="id">
            <ElTableColumn label="工单号" width="128">
              <template #default="{ row }">
                <span class="ylms-tiny">{{ row.id }}</span>
              </template>
            </ElTableColumn>
            <ElTableColumn label="老人" width="86">
              <template #default="{ row }">
                <span class="ylms-name">{{ elderName(row.elderId) }}</span>
              </template>
            </ElTableColumn>
            <ElTableColumn label="服务项目" min-width="120">
              <template #default="{ row }">{{ itemName(row.itemId) }}</template>
            </ElTableColumn>
            <ElTableColumn prop="plan" label="服务时间" width="112">
              <template #default="{ row }"><span class="ylms-tiny">{{ row.plan }}</span></template>
            </ElTableColumn>
            <ElTableColumn label="服务商" width="92">
              <template #default="{ row }">
                <span class="ylms-tiny">{{ row.provider ? providerName(row.provider, 4) : "—" }}</span>
              </template>
            </ElTableColumn>
            <ElTableColumn label="状态" width="86">
              <template #default="{ row }">
                <FaStatusTag :type="statusType(row.status)" :label="row.status" size="small" />
              </template>
            </ElTableColumn>
            <ElTableColumn label="操作" width="112" fixed="right">
              <template #default="{ row }">
                <ElButton
                  v-if="row.status === '待派单' && canDispatch"
                  link
                  type="primary"
                  size="small"
                  @click="openDispatch(row.id)"
                >
                  派单
                </ElButton>
                <ElButton
                  v-else-if="row.status === '已超时' && canDispatch"
                  link
                  type="warning"
                  size="small"
                  @click="urgeOrder(row.id)"
                >
                  催单
                </ElButton>
                <ElButton link size="small" @click="openDetail(row.id)">查看</ElButton>
              </template>
            </ElTableColumn>
          </ElTable>
        </YlmsCard>

        <div class="ylms-grid-2">
          <YlmsCard title="本周工单量" icon="ri:bar-chart-2-line">
            <template #extra>
              <span class="ylms-tiny">共 {{ weekTotal }} 单</span>
            </template>
            <FaBarChart
              :data="ylms.charts.week"
              :x-axis-data="ylms.charts.weeks"
              height="176px"
              :show-legend="false"
            />
          </YlmsCard>

          <YlmsCard title="服务商信用分" icon="ri:shield-star-line">
            <template #extra>
              <ElButton link type="primary" size="small" @click="router.push('/ylms/resources')">
                资源 ›
              </ElButton>
            </template>
            <YlmsRank :rows="providerRanks" numbered />
            <YlmsNote class="mt-3" tone="info">
              信用分由准时率（40%）、评价（40%）、投诉率（20%）加权，季度公示。
            </YlmsNote>
          </YlmsCard>
        </div>
      </div>

      <div class="ylms-stack">
        <YlmsCard title="网格地图" icon="ri:map-pin-2-line">
          <template #extra><span class="ylms-tiny">{{ mapPins.length }} 网格 · {{ onDutyCaregivers }} 名在岗</span></template>
          <div class="ylms-map">
            <span
              v-for="(pin, index) in mapPins"
              :key="index"
              class="ylms-map__pin"
              :class="`is-${pin.color}`"
              :style="{ left: `${pin.x}%`, top: `${pin.y}%` }"
            />
            <span class="ylms-map__label" style="left: 8%; top: 8%">清河街道</span>
            <span class="ylms-map__label" style="left: 56%; top: 12%">锦华街道</span>
            <span class="ylms-map__label" style="left: 62%; top: 80%">南苑街道</span>
            <div class="ylms-map__legend">
              <span><i style="background: #2563eb" />在岗护理员</span>
              <span><i style="background: #e11d48" />未闭环告警</span>
              <span><i style="background: #f59e0b" />待派需求</span>
            </div>
          </div>
        </YlmsCard>

        <YlmsCard title="告警处置" icon="ri:alarm-warning-line">
          <template #extra>
            <ElButton link type="primary" size="small" @click="router.push('/ylms/alerts')">
              全部 ›
            </ElButton>
          </template>
          <div class="ylms-stack" style="gap: 8px">
            <div
              v-for="alert in ylms.alerts.slice(0, 3)"
              :key="alert.id"
              class="ylms-check__row"
              :class="alert.status === '待响应' ? 'is-no' : 'is-warn'"
            >
              <span class="ylms-check__mark">L{{ alert.level }}</span>
              <span class="ylms-check__text">
                {{ alert.type }} · {{ elderName(alert.elderId) }}
                <small>{{ alert.time }} · {{ alert.status }}{{ alert.result ? ` · ${alert.result}` : "" }}</small>
              </span>
              <span class="ylms-check__state">{{ elapsedOf(alert) }}s</span>
            </div>
          </div>
          <YlmsNote class="mt-3" tone="warn">
            30 秒未响应自动升级至街道值班手机，5 分钟升级至值班领导。
          </YlmsNote>
        </YlmsCard>

        <YlmsCard title="今日待办" icon="ri:todo-line">
          <div class="ylms-check">
            <div class="ylms-check__row is-warn">
              <span class="ylms-check__mark">1</span>
              <span class="ylms-check__text">待派单工单 {{ waitingOrders }} 单（其中超时 {{ lateOrders }} 单）</span>
              <span class="ylms-check__state">处理中</span>
            </div>
            <div class="ylms-check__row is-warn">
              <span class="ylms-check__mark">2</span>
              <span class="ylms-check__text">
                评估到期 3 人（王秀英 12-18）
                <small>复评 30 天内自动生成待办</small>
              </span>
              <span class="ylms-check__state">待安排</span>
            </div>
            <div class="ylms-check__row is-warn">
              <span class="ylms-check__mark">3</span>
              <span class="ylms-check__text">月度结算：待对账服务商 2 家</span>
              <span class="ylms-check__state">待对账</span>
            </div>
            <div class="ylms-check__row is-ok">
              <span class="ylms-check__mark">4</span>
              <span class="ylms-check__text">投诉回访 1 单</span>
              <span class="ylms-check__state">今日到期</span>
            </div>
          </div>
        </YlmsCard>
      </div>
    </div>

    <YlmsNote tone="info">
      Excel 需求口径：工单状态机 待派单 → 已派单 → 已接单 → 服务中 → 已完成 → 已结算（已取消为终止态）；告警
      3 秒入队、30 秒升级；金额按分整数运算。
    </YlmsNote>
  </YlmsPage>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import { Plus, Refresh } from "@element-plus/icons-vue";
import {
  addOrderTrace,
  alertElapsed,
  canDispatch,
  demoNowSeconds,
  elderName,
  isRemote,
  itemName,
  money,
  orderAmounts,
  persist,
  providerName,
  statusType,
  ylms,
} from "../shared/store";
import { loadOverview, pct } from "../shared/backend-stats";
import type { StatsOverview } from "@/api/module_eldercare/types";

defineOptions({ name: "YlmsDashboard" });

const router = useRouter();

const waitingOrders = computed(() => ylms.orders.filter((o) => o.status === "待派单").length);
const doingOrders = computed(() => ylms.orders.filter((o) => o.status === "服务中").length);
const finishedOrders = computed(() => ylms.orders.filter((o) => o.status === "已完成").length);
const lateOrders = computed(() => ylms.orders.filter((o) => o.status === "已超时").length);
const openAlerts = computed(() => ylms.alerts.filter((a) => a.status === "待响应"));
const heroAlert = computed(() => openAlerts.value[0]);
const onDutyCaregivers = computed(() => ylms.caregivers.filter((c) => c.status === "在岗").length);
const weekTotal = computed(() => ylms.charts.week.reduce((a, b) => a + b, 0));

/** 待结算：已完成但尚未结算的工单，金额与结算页同源（orderAmounts） */
const pendingSettle = computed(() => ylms.orders.filter((o) => o.status === "已完成"));
const pendingSettleAmount = computed(() =>
  pendingSettle.value.reduce((sum, o) => sum + orderAmounts(o).amount, 0)
);

/** 1s 心跳：告警等待时长按 alert.time 与演示时钟实时计算 */
const nowSec = ref(demoNowSeconds());
let elapsedTimer: ReturnType<typeof setInterval> | undefined;
onMounted(() => {
  elapsedTimer = setInterval(() => (nowSec.value = demoNowSeconds()), 1000);
});
onBeforeUnmount(() => clearInterval(elapsedTimer));

const elapsedOf = (alert: (typeof ylms.alerts)[number]) => alertElapsed(alert, nowSec.value);

const providerRanks = computed(() =>
  ylms.providers
    .slice()
    .sort((a, b) => b.credit - a.credit)
    .map((p) => ({
      name: p.name.slice(0, 8),
      value: p.credit,
      text: String(p.credit),
      tone: (p.credit < 80 ? "warning" : "") as "" | "warning",
    }))
);

// ──────── 后端实时指标（仅 remote 模式） ────────

const backendOverview = ref<StatsOverview | null>(null);

const backendWeekTotal = computed(() =>
  (backendOverview.value?.week.counts ?? []).reduce((a, b) => a + b, 0)
);

/**
 * 水合由页面外壳（`ylms-page.vue`）在 onMounted 发起，完成时间不确定，
 * 因此监听 `isRemote`：确认为后端数据源后再拉一次统计接口；失败保持 null、
 * 该区块不渲染，演示内容不受影响。
 */
watch(
  isRemote,
  async (remote) => {
    if (!remote) {
      backendOverview.value = null;
      return;
    }
    backendOverview.value = await loadOverview();
  },
  { immediate: true }
);

const mapPins = [
  { color: "blue", x: 26, y: 32 },
  { color: "blue", x: 44, y: 22 },
  { color: "blue", x: 58, y: 40 },
  { color: "amber", x: 72, y: 30 },
  { color: "red", x: 35, y: 62 },
  { color: "blue", x: 62, y: 68 },
  { color: "green", x: 78, y: 58 },
  { color: "blue", x: 20, y: 74 },
  { color: "amber", x: 50, y: 84 },
];

function refresh() {
  ElMessage.success("数据已刷新（示范数据按本地状态渲染）");
}

function handleCreate() {
  router.push({ path: "/ylms/orders", query: { action: "create" } });
}

function openDispatch(id: string) {
  router.push({ path: "/ylms/orders", query: { dispatch: id } });
}

function openDetail(id: string) {
  router.push({ path: "/ylms/orders", query: { order: id } });
}

function urgeOrder(id: string) {
  const order = ylms.orders.find((o) => o.id === id);
  if (!order) return;
  addOrderTrace(order, "已催单", "调度员发起催单，已电话通知护理员与服务商", "张敏");
  persist();
  ElMessage.success(`催单已送达：${money(order.amount)} · ${id.slice(-6)}`);
}
</script>
