<!-- 工单详情 -->
<template>
  <FaDialog
    v-model="visible"
    title="工单详情"
    size="lg"
    form-mode="detail"
    confirm-text="关闭"
    @close="emit('update:modelValue', false)"
  >
    <template #default>
      <div v-if="order" class="ylms-grid-2" style="align-items: start">
        <div>
          <h4 class="mb-2 text-sm font-semibold">服务信息</h4>
          <YlmsKv label="服务对象" :value="`${elder?.name} · ${elder?.age} 岁 · ${abilityText(elder?.ability ?? 0)}`" />
          <YlmsKv label="服务地址" :value="elder?.addr" />
          <YlmsKv label="服务项目" :value="item?.name" />
          <YlmsKv label="计划时间" :value="order.plan" />
          <YlmsKv label="预约来源" :value="order.source" />
          <YlmsKv
            label="服务商 / 护理员"
            :value="`${order.provider ? providerName(order.provider) : '—'} / ${order.caregiver || '待分配'}`"
          />
          <YlmsKv label="当前状态">
            <FaStatusTag :type="statusType(order.status)" :label="order.status" size="small" />
          </YlmsKv>

          <h4 class="mt-4 mb-2 text-sm font-semibold">计费明细</h4>
          <div class="ylms-total">
            <div class="ylms-total__line"><span>项目价格</span><span>{{ money(order.amount) }}</span></div>
            <div class="ylms-total__line">
              <span>补贴抵扣</span>
              <span class="text-(--el-color-success)">-{{ money(order.subsidy) }}</span>
            </div>
            <div class="ylms-total__line"><span>自费</span><span>{{ money(order.self) }}</span></div>
            <div class="ylms-total__line is-big"><span>支付状态</span><span>{{ order.pay }}</span></div>
          </div>
          <YlmsNote class="mt-3" tone="info">
            计费规则版本 {{ ylms.ruleVersion }}；金额按分整数运算，账单生成后不可修改，差异只能冲正。
          </YlmsNote>
        </div>

        <div>
          <h4 class="mb-2 text-sm font-semibold">工单轨迹</h4>
          <div class="ylms-trace">
            <div
              v-for="(t, i) in order.trace"
              :key="i"
              class="ylms-trace__item"
              :class="{ 'is-now': i === order.trace.length - 1 }"
            >
              <span class="ylms-trace__dot" />
              <div class="ylms-trace__body">
                <div class="ylms-trace__name">{{ t.name }}</div>
                <div v-if="t.desc" class="ylms-trace__desc">{{ t.desc }}</div>
              </div>
              <span class="ylms-trace__time">{{ t.time }}</span>
            </div>
          </div>

          <YlmsNote v-if="order.status === '已超时'" class="mt-3" tone="danger">
            该工单已超出计划时间，系统已自动催单并升级至调度员。
          </YlmsNote>

          <h4 class="mt-4 mb-2 text-sm font-semibold">留痕证据</h4>
          <div class="ylms-check">
            <div class="ylms-check__row is-ok">
              <span class="ylms-check__mark">✓</span>
              <span class="ylms-check__text">签到定位<small>距门牌 12 米 · 时间戳已签名</small></span>
              <span class="ylms-check__state">已留痕</span>
            </div>
            <div class="ylms-check__row is-ok">
              <span class="ylms-check__mark">✓</span>
              <span class="ylms-check__text">服务照片 2 张<small>上传时间与定位绑定</small></span>
              <span class="ylms-check__state">已留痕</span>
            </div>
          </div>
        </div>
      </div>
    </template>
    <template #footer>
      <div class="flex flex-wrap justify-end gap-2">
        <ElButton v-if="order?.status === '待派单'" type="primary" @click="emit('dispatch', order.id)">
          派单
        </ElButton>
        <ElButton v-if="order?.status === '已派单'" type="primary" @click="advance('已接单')">
          模拟接单
        </ElButton>
        <ElButton v-if="order?.status === '已接单'" type="primary" @click="advance('服务中')">
          开始服务
        </ElButton>
        <ElButton v-if="order?.status === '服务中'" type="success" @click="advance('已完成')">
          完成服务
        </ElButton>
        <ElButton v-if="order?.status === '已完成'" type="success" @click="advance('已结算')">
          结算
        </ElButton>
        <ElButton
          v-if="order && ['已派单', '已接单', '服务中', '已超时'].includes(order.status)"
          @click="emit('reassign', order.id)"
        >
          改派
        </ElButton>
        <ElButton v-if="order" @click="emit('history', order.id)">状态流转记录</ElButton>
        <ElButton v-if="order && ['已完成', '已结算'].includes(order.status)" @click="emit('refund', order.id)">
          发起冲正
        </ElButton>
        <ElButton @click="emit('update:modelValue', false)">关闭</ElButton>
      </div>
    </template>
  </FaDialog>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import {
  abilityText,
  elderOf,
  itemOf,
  money,
  providerName,
  statusType,
  transitionOrder,
  ylms,
} from "../../shared/store";
import type { OrderStatus } from "../../data/seed";

defineOptions({ name: "YlmsOrderDetail" });

const props = defineProps<{ modelValue: boolean; orderId?: string }>();
const emit = defineEmits<{
  "update:modelValue": [v: boolean];
  dispatch: [id: string];
  reassign: [id: string];
  history: [id: string];
  refund: [id: string];
}>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const order = computed(() => ylms.orders.find((o) => o.id === props.orderId));
const elder = computed(() => (order.value ? elderOf(order.value.elderId) : undefined));
const item = computed(() => (order.value ? itemOf(order.value.itemId) : undefined));

const DESCRIBE: Record<string, string> = {
  已接单: "护理员接单确认",
  服务中: "扫码签到成功，服务开始",
  已完成: "签退完成，服务时长已记录",
  已结算: "账单生成并完成结算",
};

function advance(to: OrderStatus) {
  if (!order.value) return;
  const result = transitionOrder(order.value, to, { desc: DESCRIBE[to] });
  if (!result.ok) {
    ElMessage.warning(result.message);
    return;
  }
  ElMessage.success(`工单已流转为「${to}」`);
}
</script>
