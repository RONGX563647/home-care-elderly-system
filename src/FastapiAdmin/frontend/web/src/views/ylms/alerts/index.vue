<!-- 告警中心 -->
<template>
  <YlmsPage
    title="告警中心"
    icon="ri:alarm-warning-line"
    desc="3 秒必达 · 30 秒升级 · 5 分钟升级至领导（FR-11 / FR-12）"
    page-key="alerts"
  >
    <template #actions>
      <ElButton size="small" @click="configVisible = true">告警规则</ElButton>
      <ElButton size="small" type="danger" @click="simulateVisible = true">模拟终端上报</ElButton>
    </template>

    <div v-if="hero" class="ylms-sos">
      <div class="min-w-0">
        <span class="ylms-sos__live">未闭环告警 {{ openAlerts.length }} 条 · 需立即处置</span>
        <h3 class="ylms-sos__title">{{ elderName(hero.elderId) }} · {{ hero.type }}</h3>
        <p class="ylms-sos__desc">
          {{ hero.addr }} · {{ hero.time }} 触发 · 已等待 {{ elapsedOf(hero) }} 秒
        </p>
      </div>
      <div class="ylms-sos__timer">
        <span class="ylms-sos__num">{{ elapsedOf(hero) }}s</span>
        <span class="ylms-sos__track">
          <i :style="{ width: `${Math.min(100, (elapsedOf(hero) / 30) * 100)}%` }" />
        </span>
        <ElButton size="small" @click="openHandle(hero.id)">立即处置</ElButton>
      </div>
    </div>

    <div class="ylms-grid-2">
      <YlmsCard title="告警列表" icon="ri:list-check">
        <template #extra>
          <ElRadioGroup v-model="tab" size="small">
            <ElRadioButton value="open">未闭环</ElRadioButton>
            <ElRadioButton value="all">全部</ElRadioButton>
          </ElRadioGroup>
        </template>
        <ElTable :data="list" size="small" row-key="id">
          <ElTableColumn label="级别" width="54">
            <template #default="{ row }">
              <FaStatusTag
                :type="row.level === 1 ? 'danger' : row.level === 2 ? 'warning' : 'info'"
                :label="`L${row.level}`"
                size="small"
              />
            </template>
          </ElTableColumn>
          <ElTableColumn label="类型" min-width="92">
            <template #default="{ row }"><span class="ylms-name">{{ row.type }}</span></template>
          </ElTableColumn>
          <ElTableColumn label="老人 / 地址" min-width="110">
            <template #default="{ row }">
              <div>{{ elderName(row.elderId) }}</div>
              <div class="ylms-faint">{{ row.addr }}</div>
            </template>
          </ElTableColumn>
          <ElTableColumn prop="device" label="设备" width="78">
            <template #default="{ row }"><span class="ylms-tiny">{{ row.device }}</span></template>
          </ElTableColumn>
          <ElTableColumn label="触发时间" width="82">
            <template #default="{ row }">
              <div class="ylms-tiny">{{ row.time }}</div>
              <div class="ylms-faint">已等待 {{ elapsedOf(row as AlertItem) }}s</div>
            </template>
          </ElTableColumn>
          <ElTableColumn label="状态" width="72">
            <template #default="{ row }">
              <FaStatusTag :type="statusType(row.status)" :label="row.status" size="small" />
            </template>
          </ElTableColumn>
          <ElTableColumn label="操作" width="96">
            <template #default="{ row }">
              <ElButton
                v-if="row.status === '待响应' || row.status === '处置中'"
                link
                type="danger"
                size="small"
                @click="openHandle(row.id)"
              >
                处置
              </ElButton>
              <ElButton
                v-if="row.status !== '已关闭'"
                link
                type="warning"
                size="small"
                @click="openTransfer(row.id)"
              >
                转派
              </ElButton>
              <ElButton v-if="row.status === '已关闭'" link type="primary" size="small" @click="openDetail(row.id)">
                详情
              </ElButton>
            </template>
          </ElTableColumn>
        </ElTable>
      </YlmsCard>

      <div class="ylms-stack">
        <YlmsCard title="告警分级与升级" icon="ri:route-line">
          <div class="ylms-check">
            <div class="ylms-check__row is-no">
              <span class="ylms-check__mark">L1</span>
              <span class="ylms-check__text">SOS 紧急呼叫 · 3 秒必达 · 30 秒升级街道值班</span>
              <span class="ylms-check__state">最高</span>
            </div>
            <div class="ylms-check__row is-warn">
              <span class="ylms-check__mark">L2</span>
              <span class="ylms-check__text">跌倒检测 · 30 秒响应</span>
              <span class="ylms-check__state">高</span>
            </div>
            <div class="ylms-check__row">
              <span class="ylms-check__mark">L3</span>
              <span class="ylms-check__text">体征异常 · 5 分钟响应</span>
              <span class="ylms-check__state">中</span>
            </div>
            <div class="ylms-check__row">
              <span class="ylms-check__mark">L4</span>
              <span class="ylms-check__text">设备离线 · 转网格员核实</span>
              <span class="ylms-check__state">低</span>
            </div>
          </div>
          <YlmsNote class="mt-3" tone="info">
            升级链：调度端（30s）→ 街道值班手机（5min）→ 值班领导；每次转派生成独立记录。
          </YlmsNote>
        </YlmsCard>

        <YlmsCard title="设备在线状态" icon="ri:device-line">
          <template #extra><span class="ylms-tiny">2 万台</span></template>
          <YlmsRank
            :rows="[
              { name: 'SOS 按钮', value: 97, text: '97%', tone: 'success' },
              { name: '智能手环', value: 92, text: '92%', tone: 'warning' },
              { name: '门磁', value: 88, text: '88%', tone: 'warning' },
            ]"
          />
          <YlmsNote class="mt-3" tone="warn">
            心跳超时 3 次判定离线（15 分钟），超过 12 小时生成 L4 告警并转派网格员；在线率目标 ≥98%。
          </YlmsNote>
        </YlmsCard>
      </div>
    </div>

    <AlertDetail v-model="detailVisible" :alert-id="activeId" @handle="detailVisible = false; openHandle($event)" />
    <AlertHandle
      v-model="handleVisible"
      :alert-id="activeId"
      @done="afterHandle"
      @transfer="handleVisible = false; openTransfer($event)"
    />
    <AlertTransfer v-model="transferVisible" :alert-id="activeId" @done="afterTransfer" />
    <AlertSimulate v-model="simulateVisible" @done="afterSimulate" />
    <AlertConfig v-model="configVisible" />
  </YlmsPage>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { ElMessage } from "element-plus";
import { alertElapsed, demoNowSeconds, statusType, elderName, ylms } from "../shared/store";
import type { AlertItem } from "../data/seed";
import AlertDetail from "./modals/alert-detail.vue";
import AlertHandle from "./modals/alert-handle.vue";
import AlertTransfer from "./modals/alert-transfer.vue";
import AlertSimulate from "./modals/alert-simulate.vue";
import AlertConfig from "./modals/alert-config.vue";

defineOptions({ name: "YlmsAlerts" });

const tab = ref("open");
const openAlerts = computed(() => ylms.alerts.filter((a) => a.status === "待响应"));
const hero = computed(() => openAlerts.value[0]);
const list = computed(() =>
  tab.value === "open" ? ylms.alerts.filter((a) => a.status !== "已关闭") : ylms.alerts
);

/** 1s 心跳：elapsed 由 alert.time 与演示时钟实时计算 */
const nowSec = ref(demoNowSeconds());
let timer: ReturnType<typeof setInterval> | undefined;
onMounted(() => {
  timer = setInterval(() => (nowSec.value = demoNowSeconds()), 1000);
});
onBeforeUnmount(() => clearInterval(timer));

const elapsedOf = (alert: AlertItem) => alertElapsed(alert, nowSec.value);

const activeId = ref<string>();
const detailVisible = ref(false);
const handleVisible = ref(false);
const transferVisible = ref(false);
const simulateVisible = ref(false);
const configVisible = ref(false);

function openDetail(id: string) {
  activeId.value = id;
  detailVisible.value = true;
}

function openHandle(id: string) {
  activeId.value = id;
  handleVisible.value = true;
}

function openTransfer(id: string) {
  activeId.value = id;
  transferVisible.value = true;
}

function afterHandle() {
  ElMessage.success("告警已处置，24 小时内将自动回访");
}

function afterTransfer() {
  ElMessage.success("告警已转派，处置轨迹已更新");
}

function afterSimulate(id: string) {
  activeId.value = id;
  tab.value = "open";
  handleVisible.value = true;
}
</script>
