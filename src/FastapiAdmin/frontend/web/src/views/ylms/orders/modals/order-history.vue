<!-- 状态流转记录 -->
<template>
  <FaDialog
    title="状态流转记录"
    v-model="visible" size="md" form-mode="detail" confirm-text="关闭">
    <template v-if="order">
      <p class="mb-3 text-xs text-g-500">工单 {{ order.id }} · 不可跳变、不可篡改</p>
      <div class="ylms-check">
        <div v-for="(t, i) in order.trace" :key="i" class="ylms-check__row is-ok">
          <span class="ylms-check__mark">{{ i + 1 }}</span>
          <span class="ylms-check__text">
            {{ t.name }}
            <small>{{ t.time }}{{ t.desc ? ` · ${t.desc}` : "" }}{{ t.operator ? ` · ${t.operator}` : "" }}</small>
          </span>
          <span class="ylms-check__state">已记录</span>
        </div>
      </div>
      <YlmsNote class="mt-3" tone="info">
        轨迹表 t_order_log 以 (order_id, event_time) 复合索引，支撑单工单时间线快速回放。
      </YlmsNote>
      <h4 class="mt-4 mb-2 text-sm font-semibold">非法迁移拦截示例</h4>
      <div class="ylms-check">
        <div class="ylms-check__row is-no">
          <span class="ylms-check__mark">✕</span>
          <span class="ylms-check__text">待派单 → 服务中（跳过派单与接单）</span>
          <span class="ylms-check__state">已拦截</span>
        </div>
        <div class="ylms-check__row is-no">
          <span class="ylms-check__mark">✕</span>
          <span class="ylms-check__text">已结算 → 已完成（逆向迁移）</span>
          <span class="ylms-check__state">已拦截</span>
        </div>
      </div>
    </template>
  </FaDialog>
</template>

<script setup lang="ts">
import { ylms } from "../../shared/store";

defineOptions({ name: "YlmsOrderHistory" });

const props = defineProps<{ modelValue: boolean; orderId?: string }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const order = computed(() => ylms.orders.find((o) => o.id === props.orderId));
</script>
