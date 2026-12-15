<!-- 改派工单 -->
<template>
  <FaDialog
    title="改派护理员"
    v-model="visible" size="md" form-mode="update" confirm-text="确认改派" @confirm="confirm">
    <div v-if="order" class="flex flex-col gap-3">
      <YlmsKv label="原护理员" :value="order.caregiver || '—'" />
      <YlmsKv label="原服务商" :value="order.provider ? providerName(order.provider) : '—'" />

      <div>
        <h4 class="mb-2 text-sm font-semibold">改派原因</h4>
        <ElRadioGroup v-model="reason">
          <ElRadioButton value="护理员超时未到">护理员超时未到</ElRadioButton>
          <ElRadioButton value="老人临时更换时间">老人临时更换时间</ElRadioButton>
          <ElRadioButton value="技能不匹配">技能不匹配</ElRadioButton>
          <ElRadioButton value="护理员请假">护理员请假</ElRadioButton>
        </ElRadioGroup>
      </div>

      <div>
        <h4 class="mb-2 text-sm font-semibold">新护理员</h4>
        <ElSelect v-model="caregiverId" class="w-full">
          <ElOption
            v-for="c in onDuty"
            :key="c.id"
            :label="`${c.name} · ${providerName(c.provider)} · ${c.dist}km`"
            :value="c.id"
          />
        </ElSelect>
      </div>

      <YlmsNote tone="info">改派后工单状态回到「已派单」，需新护理员重新接单；改派记录纳入服务商信用评价。</YlmsNote>
    </div>
  </FaDialog>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import { addOrderTrace, logAudit, persist, providerName, ylms } from "../../shared/store";

defineOptions({ name: "YlmsOrderReassign" });

const props = defineProps<{ modelValue: boolean; orderId?: string }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean]; done: [] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const order = computed(() => ylms.orders.find((o) => o.id === props.orderId));
const onDuty = computed(() => ylms.caregivers.filter((c) => c.status === "在岗"));
const reason = ref("护理员超时未到");
const caregiverId = ref("");

watch(
  () => props.modelValue,
  (open) => {
    if (open) caregiverId.value = onDuty.value[0]?.id ?? "";
  }
);

function confirm() {
  const target = ylms.orders.find((o) => o.id === props.orderId);
  const caregiver = onDuty.value.find((c) => c.id === caregiverId.value);
  if (!target || !caregiver) {
    ElMessage.warning("请选择新护理员");
    return;
  }
  const from = target.status;
  target.provider = caregiver.provider;
  target.caregiver = caregiver.name;
  target.status = "已派单";
  addOrderTrace(
    target,
    "已改派",
    `调度员改派至 ${caregiver.name}，原因：${reason.value}（原状态「${from}」，需重新接单）`,
    "张敏"
  );
  logAudit({
    actor: "调度员 张敏",
    action: "改派",
    target: target.id,
    detail: `改派至 ${caregiver.name}（${providerName(caregiver.provider)}）· ${reason.value}`,
  });
  persist();
  visible.value = false;
  ElMessage.success("改派成功，已通知新护理员");
  emit("done");
}
</script>
