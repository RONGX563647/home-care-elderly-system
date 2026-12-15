<!-- 工单管理 -->
<template>
  <YlmsPage
    title="工单管理"
    icon="ri:file-list-3-line"
    desc="唯一工单池 · 状态机不可越级 · 全状态留痕（FR-05 / FR-06 / FR-07）"
    page-key="orders"
  >
    <template #actions>
      <ElInput
        v-model="keyword"
        placeholder="搜索工单号 / 老人姓名"
        clearable
        size="small"
        style="width: 200px"
        :prefix-icon="Search"
      />
      <ElButton size="small" @click="phoneVisible = true">电话代录</ElButton>
      <ElButton size="small" type="primary" :icon="Plus" @click="createVisible = true">新建工单</ElButton>
    </template>

    <div class="ylms-card">
      <div class="ylms-card__body flex flex-wrap items-center gap-3">
        <ElRadioGroup v-model="filter" size="small">
          <ElRadioButton v-for="f in filters" :key="f.value" :value="f.value">
            {{ f.label }}{{ f.value === "all" ? ` ${ylms.orders.length}` : "" }}
          </ElRadioButton>
        </ElRadioGroup>
        <span class="ml-auto ylms-tiny">按超时优先排序 · 已加载 {{ list.length }} 条</span>
      </div>
    </div>

    <div class="ylms-card">
      <div class="ylms-card__body ylms-card__body--flush">
        <ElTable :data="list" row-key="id" size="small" style="width: 100%">
          <ElTableColumn label="工单号" width="164">
            <template #default="{ row }"><span class="ylms-tiny">{{ row.id }}</span></template>
          </ElTableColumn>
          <ElTableColumn label="老人 / 地址" min-width="176">
            <template #default="{ row }">
              <div class="ylms-name">{{ elderName(row.elderId) }}</div>
              <div class="ylms-faint">{{ row.addr }}</div>
            </template>
          </ElTableColumn>
          <ElTableColumn label="服务项目" min-width="128">
            <template #default="{ row }">{{ itemName(row.itemId) }}</template>
          </ElTableColumn>
          <ElTableColumn prop="plan" label="计划时间" width="118">
            <template #default="{ row }"><span class="ylms-tiny">{{ row.plan }}</span></template>
          </ElTableColumn>
          <ElTableColumn label="服务商 / 护理员" min-width="150">
            <template #default="{ row }">
              <div class="ylms-tiny">{{ row.provider ? providerName(row.provider, 8) : "—" }}</div>
              <div class="ylms-faint">{{ row.caregiver || "待分配" }}</div>
            </template>
          </ElTableColumn>
          <ElTableColumn label="金额（补贴/自费）" width="146" align="right">
            <template #default="{ row }">
              <span class="ylms-tiny ylms-table-num">{{ money(row.subsidy) }} / {{ money(row.self) }}</span>
            </template>
          </ElTableColumn>
          <ElTableColumn label="状态" width="90">
            <template #default="{ row }">
              <FaStatusTag :type="statusType(row.status)" :label="row.status" size="small" />
            </template>
          </ElTableColumn>
          <ElTableColumn label="操作" width="152" fixed="right">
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
                v-if="row.status === '已超时' && canDispatch"
                link
                type="warning"
                size="small"
                @click="urge(row.id)"
              >
                催单
              </ElButton>
              <ElButton
                v-if="row.status === '已超时' && canDispatch"
                link
                type="warning"
                size="small"
                @click="openReassign(row.id)"
              >
                改派
              </ElButton>
              <ElButton
                v-if="row.status === '服务中' && row.late"
                link
                type="warning"
                size="small"
                @click="urge(row.id)"
              >
                催单
              </ElButton>
              <ElButton
                v-if="nextAction(row.status)"
                link
                type="success"
                size="small"
                @click="advance(row.id, nextAction(row.status)!.to)"
              >
                {{ nextAction(row.status)!.label }}
              </ElButton>
              <ElButton link size="small" @click="openDetail(row.id)">
                {{ ["已完成", "已结算", "已取消"].includes(row.status) ? "详情" : "查看" }}
              </ElButton>
            </template>
          </ElTableColumn>
          <template #empty>
            <FaEmptyState icon="ri:inbox-line" title="没有符合条件的工单" size="md" />
          </template>
        </ElTable>
      </div>
    </div>

    <YlmsNote tone="info">
      工单状态机：待派单 → 已派单 → 已接单 → 服务中 → 已完成 → 已结算；「已取消」为终止态，任何跳变由
      OrderStateService 拦截。派单 30 分钟未接单自动升级主管。
    </YlmsNote>

    <OrderDetail
      v-model="detailVisible"
      :order-id="activeId"
      @dispatch="fromDetail('dispatch', $event)"
      @reassign="fromDetail('reassign', $event)"
      @history="fromDetail('history', $event)"
      @refund="fromDetail('refund', $event)"
    />
    <OrderDispatch v-model="dispatchVisible" :order-id="activeId" @done="afterAction" />
    <OrderReassign v-model="reassignVisible" :order-id="activeId" @done="afterAction" />
    <OrderHistory v-model="historyVisible" :order-id="activeId" />
    <OrderRefund v-model="refundVisible" :order-id="activeId" />
    <OrderCreate v-model="createVisible" @created="afterCreated" />
    <OrderCreate v-model="phoneVisible" source="电话（坐席代录）" @created="afterCreated" />
  </YlmsPage>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import { Plus, Search } from "@element-plus/icons-vue";
import {
  addOrderTrace,
  canDispatch,
  elderName,
  itemName,
  money,
  persist,
  providerName,
  statusType,
  transitionOrder,
  ylms,
} from "../shared/store";
import type { OrderStatus } from "../data/seed";
import OrderDetail from "./modals/order-detail.vue";
import OrderDispatch from "./modals/order-dispatch.vue";
import OrderReassign from "./modals/order-reassign.vue";
import OrderHistory from "./modals/order-history.vue";
import OrderRefund from "./modals/order-refund.vue";
import OrderCreate from "./modals/order-create.vue";

defineOptions({ name: "YlmsOrders" });

const route = useRoute();
const router = useRouter();

const filters = [
  { value: "all", label: "全部" },
  { value: "待派单", label: "待派单" },
  { value: "已派单", label: "已派单" },
  { value: "已接单", label: "已接单" },
  { value: "服务中", label: "服务中" },
  { value: "已超时", label: "已超时" },
  { value: "已完成", label: "已完成" },
  { value: "已结算", label: "已结算" },
];

const filter = ref("all");
const keyword = ref("");

const list = computed(() => {
  const k = keyword.value.trim();
  return ylms.orders.filter((o) => {
    const statusOk = filter.value === "all" || o.status === filter.value;
    const keyOk = !k || o.id.includes(k) || elderName(o.elderId).includes(k);
    return statusOk && keyOk;
  });
});

const activeId = ref<string>();
const detailVisible = ref(false);
const dispatchVisible = ref(false);
const reassignVisible = ref(false);
const historyVisible = ref(false);
const refundVisible = ref(false);
const createVisible = ref(false);
const phoneVisible = ref(false);

function openDetail(id: string) {
  activeId.value = id;
  detailVisible.value = true;
}

function openDispatch(id: string) {
  activeId.value = id;
  dispatchVisible.value = true;
}

function openReassign(id: string) {
  activeId.value = id;
  reassignVisible.value = true;
}

function fromDetail(kind: "dispatch" | "reassign" | "history" | "refund", id: string) {
  activeId.value = id;
  detailVisible.value = false;
  if (kind === "dispatch") dispatchVisible.value = true;
  if (kind === "reassign") reassignVisible.value = true;
  if (kind === "history") historyVisible.value = true;
  if (kind === "refund") refundVisible.value = true;
}

function urge(id: string) {
  const order = ylms.orders.find((o) => o.id === id);
  if (!order) return;
  addOrderTrace(order, "已催单", "调度员发起催单，已电话通知护理员与服务商", "张敏");
  ElMessage.success("催单已送达护理员与服务商");
}

/** 按状态给出唯一合法前进动作（非法动作不渲染） */
const NEXT_ACTION: Partial<Record<OrderStatus, { to: OrderStatus; label: string }>> = {
  已派单: { to: "已接单", label: "模拟接单" },
  已接单: { to: "服务中", label: "开始服务" },
  服务中: { to: "已完成", label: "完成服务" },
  已完成: { to: "已结算", label: "结算" },
};

function nextAction(status: OrderStatus) {
  return NEXT_ACTION[status];
}

const ADVANCE_DESC: Record<string, string> = {
  已接单: "护理员接单确认",
  服务中: "扫码签到成功，服务开始",
  已完成: "签退完成，服务时长已记录",
  已结算: "账单生成并完成结算",
};

function advance(id: string, to: OrderStatus) {
  const order = ylms.orders.find((o) => o.id === id);
  if (!order) return;
  const result = transitionOrder(order, to, { desc: ADVANCE_DESC[to] });
  if (!result.ok) {
    ElMessage.warning(result.message);
    return;
  }
  ElMessage.success(`工单 ${id} 已流转为「${to}」`);
}

function afterAction() {
  ElMessage.success("操作已完成，工单状态已更新");
}

function afterCreated(id: string) {
  activeId.value = id;
  ElMessage.success("工单已生成，可直接派单");
  dispatchVisible.value = true;
}

/** 支持从总览工作台带 query 直达某个弹窗 */
function handleQuery() {
  const { order, dispatch, action } = route.query as Record<string, string | undefined>;
  if (order) openDetail(order);
  if (dispatch) openDispatch(dispatch);
  if (action === "create") createVisible.value = true;
  if (order || dispatch || action) {
    router.replace({ path: route.path });
  }
}

onMounted(handleQuery);
watch(() => route.query, handleQuery);
</script>
