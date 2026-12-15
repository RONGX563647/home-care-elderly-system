<!-- 投诉回访 -->
<template>
  <YlmsPage
    title="投诉回访"
    icon="ri:chat-3-line"
    desc="受理—定级—处置—回访—归档五段留痕，24 小时内首次回访（FR-13）"
    page-key="complaints"
  >
    <template #actions>
      <ElButton size="small" @click="statisticsVisible = true">投诉分析</ElButton>
      <ElButton size="small" type="primary" :icon="Plus" @click="createVisible = true">受理投诉</ElButton>
    </template>

    <YlmsCard title="投诉工单" icon="ri:file-warning-line">
      <template #extra>
        <span class="ylms-tiny">本月 18 件 · 成立 4 件 · 按期办结率 100%</span>
      </template>
      <ElTable :data="ylms.complaints" size="small" row-key="id">
        <ElTableColumn prop="id" label="投诉编号" width="126">
          <template #default="{ row }"><span class="ylms-tiny">{{ row.id }}</span></template>
        </ElTableColumn>
        <ElTableColumn label="类型 / 内容" min-width="220">
          <template #default="{ row }">
            <div class="ylms-name">{{ row.type }}</div>
            <div class="ylms-faint">{{ row.content }}</div>
          </template>
        </ElTableColumn>
        <ElTableColumn label="老人" width="82">
          <template #default="{ row }">{{ elderName(row.elderId) }}</template>
        </ElTableColumn>
        <ElTableColumn label="相关工单" width="100">
          <template #default="{ row }">
            <span class="ylms-tiny">…{{ row.orderId.slice(-4) }}</span>
          </template>
        </ElTableColumn>
        <ElTableColumn label="服务商" width="112">
          <template #default="{ row }">
            <span class="ylms-tiny">{{ providerName(row.provider, 6) }}</span>
          </template>
        </ElTableColumn>
        <ElTableColumn label="级别" width="70">
          <template #default="{ row }">
            <FaStatusTag
              :type="row.level === '较重' ? 'warning' : 'info'"
              :label="row.level"
              size="small"
            />
          </template>
        </ElTableColumn>
        <ElTableColumn label="处理人" width="110">
          <template #default="{ row }"><span class="ylms-tiny">{{ row.owner }}</span></template>
        </ElTableColumn>
        <ElTableColumn label="状态" width="80">
          <template #default="{ row }">
            <FaStatusTag :type="statusType(row.status)" :label="row.status" size="small" />
          </template>
        </ElTableColumn>
        <ElTableColumn label="操作" width="68" fixed="right">
          <template #default="{ row }">
            <ElButton link type="primary" size="small" @click="openDetail(row.id)">
              {{ row.status === "处理中" ? "处理" : "详情" }}
            </ElButton>
          </template>
        </ElTableColumn>
      </ElTable>
    </YlmsCard>

    <div class="ylms-grid-2 mt-3">
      <YlmsCard title="低分工单自动触发回访" icon="ri:star-half-line">
        <div class="ylms-check">
          <div class="ylms-check__row is-no">
            <span class="ylms-check__mark">!</span>
            <span class="ylms-check__text">
              SO...0019 张淑芬 · 评价 2 星（时长不足）
              <small>≤3 星自动生成回访任务</small>
            </span>
            <span class="ylms-check__state">待回访</span>
          </div>
          <div class="ylms-check__row">
            <span class="ylms-check__mark">…</span>
            <span class="ylms-check__text">SO...0031 李国栋 · 评价 4 星</span>
            <span class="ylms-check__state">无需回访</span>
          </div>
          <div class="ylms-check__row is-warn">
            <span class="ylms-check__mark">…</span>
            <span class="ylms-check__text">SO...0035 刘万山 · 评价 3 星</span>
            <span class="ylms-check__state">观察</span>
          </div>
        </div>
        <YlmsNote class="mt-3" tone="warn">
          低分工单（≤3 星）自动生成回访任务，24 小时内由监管员完成（FR-08）。
        </YlmsNote>
      </YlmsCard>

      <YlmsCard title="满意度分布" icon="ri:emotion-happy-line">
        <YlmsRank
          :rows="[
            { name: '5 星', value: 72, text: '72%', tone: 'success' },
            { name: '4 星', value: 20, text: '20%' },
            { name: '3 星', value: 6, text: '6%', tone: 'warning' },
            { name: '≤2 星', value: 2, text: '2%', tone: 'danger' },
          ]"
        />
        <YlmsNote class="mt-3" tone="info">目标：≥4 星占比 92%；当前 92%。</YlmsNote>
      </YlmsCard>
    </div>

    <ComplaintDetail v-model="detailVisible" :complaint-id="activeId" @done="afterDone" />
    <ComplaintCreate v-model="createVisible" @created="afterCreated" />
    <ComplaintStatistics v-model="statisticsVisible" />
  </YlmsPage>
</template>

<script setup lang="ts">
import { ref } from "vue";
import { ElMessage } from "element-plus";
import { Plus } from "@element-plus/icons-vue";
import { elderName, providerName, statusType, ylms } from "../shared/store";
import ComplaintDetail from "./modals/complaint-detail.vue";
import ComplaintCreate from "./modals/complaint-create.vue";
import ComplaintStatistics from "./modals/complaint-statistics.vue";

defineOptions({ name: "YlmsComplaints" });

const activeId = ref<string>();
const detailVisible = ref(false);
const createVisible = ref(false);
const statisticsVisible = ref(false);

function openDetail(id: string) {
  activeId.value = id;
  detailVisible.value = true;
}

function afterDone() {
  ElMessage.success("投诉已处置，24 小时内回访");
}

function afterCreated(id: string) {
  activeId.value = id;
  detailVisible.value = true;
}
</script>
