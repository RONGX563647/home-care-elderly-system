<!-- 发起冲正单 -->
<template>
  <FaDialog
    title="退款冲正"
    v-model="visible" size="sm" @confirm="submit">
    <template #default>
      <div v-if="order" class="flex flex-col gap-3">
        <YlmsKv label="原工单" :value="order.id" />
        <YlmsKv label="原账单金额" :value="money(order.amount)" />

        <div>
          <h4 class="mb-2 text-sm font-semibold">冲正原因</h4>
          <ElRadioGroup v-model="reason" class="flex flex-wrap gap-2">
            <ElRadioButton value="服务未完成">服务未完成</ElRadioButton>
            <ElRadioButton value="时长不符">时长不符</ElRadioButton>
            <ElRadioButton value="重复计费">重复计费</ElRadioButton>
            <ElRadioButton value="投诉协商退款">投诉协商退款</ElRadioButton>
          </ElRadioGroup>
        </div>

        <div>
          <div class="mb-1 text-xs text-g-500">冲正金额（不得超过原账单自费金额）</div>
          <ElInputNumber v-model="amount" :min="0" :max="order.self" :precision="2" class="w-full" />
        </div>

        <YlmsNote tone="warn">冲正单需财务与民政双方审核，审核通过后原路退款并同步补贴台账。</YlmsNote>
      </div>
    </template>
    <template #footer>
      <div class="flex justify-end gap-2">
        <ElButton @click="visible = false">取消</ElButton>
        <ElButton type="danger" @click="submit">提交冲正</ElButton>
      </div>
    </template>
  </FaDialog>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import { money, ylms } from "../../shared/store";

defineOptions({ name: "YlmsOrderRefund" });

const props = defineProps<{ modelValue: boolean; orderId?: string }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const order = computed(() => ylms.orders.find((o) => o.id === props.orderId));
const reason = ref("服务未完成");
const amount = ref(0);

watch(
  () => props.modelValue,
  (open) => {
    if (open) {
      reason.value = "服务未完成";
      amount.value = order.value?.self ?? 0;
    }
  }
);

function submit() {
  visible.value = false;
  ElMessage.success(`冲正单已提交（${reason.value} · ${money(amount.value)}），等待财务审核`);
}
</script>
