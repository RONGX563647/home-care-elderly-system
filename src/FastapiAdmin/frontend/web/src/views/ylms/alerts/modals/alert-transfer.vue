<!-- 转接 120 -->
<template>
  <FaDialog
    title="升级转派"
    v-model="visible" size="sm" form-mode="update" confirm-text="确认转接" @confirm="submit">
    <template v-if="elder">
      <YlmsNote tone="danger">
        将向 120 推送：地址、老人基本信息、病史摘要、紧急联系人。系统不替代急救。
      </YlmsNote>
      <div class="mt-3">
        <YlmsKv label="地址" :value="elder.addr" />
        <YlmsKv label="病史摘要" :value="elder.conditions || '暂无登记（请调度员电话核实）'" />
        <YlmsKv
          label="基础信息"
          :value="`${elder.name} · ${elder.gender === 'F' ? '女' : '男'} · ${elder.age} 岁 · ${abilityText(elder.ability)}`"
        />
        <YlmsKv label="紧急联系人" :value="`${elder.family} ${elder.familyPhone}`" />
      </div>
      <div class="mt-3">
        <div class="mb-1 text-xs text-g-500">转接备注</div>
        <ElInput v-model="remark" placeholder="如：老人意识清醒，无法站立" />
      </div>

      <h4 class="mt-3 mb-2 text-sm font-semibold">转派去向</h4>
      <ElRadioGroup v-model="target" size="small">
        <ElRadioButton value="120 急救">120 急救</ElRadioButton>
        <ElRadioButton value="街道值班">街道值班</ElRadioButton>
        <ElRadioButton value="社区卫生服务中心">社区卫生服务中心</ElRadioButton>
      </ElRadioGroup>
    </template>
    <template #footer>
      <div class="flex justify-end gap-2">
        <ElButton @click="visible = false">取消</ElButton>
        <ElButton type="danger" @click="submit">确认转接</ElButton>
      </div>
    </template>
  </FaDialog>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import {
  abilityText,
  appendAlertTrace,
  logAudit,
  nowClock,
  persist,
  ylms,
} from "../../shared/store";

defineOptions({ name: "YlmsAlertTransfer" });

const props = defineProps<{ modelValue: boolean; alertId?: string }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean]; done: [] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const alert = computed(() => ylms.alerts.find((a) => a.id === props.alertId));
const elder = computed(() => ylms.elders.find((e) => e.id === alert.value?.elderId));
const remark = ref("");
const target = ref("120 急救");

watch(
  () => props.modelValue,
  (open) => {
    if (!open) return;
    remark.value = "";
    target.value = "120 急救";
  }
);

function submit() {
  if (!alert.value) return;
  const t = nowClock();
  alert.value.status = "已转派";
  alert.value.resp = `${t.slice(0, 5)} 调度员张敏`;
  alert.value.result =
    `已转派 ${target.value}${remark.value ? `：${remark.value}` : ""}` +
    ` · 病史：${elder.value?.conditions || "未登记"}`;
  appendAlertTrace(alert.value, t, `转派 ${target.value}，推送地址与病史摘要`);
  appendAlertTrace(alert.value, t, `转派回执确认，状态置为「已转派」`);
  logAudit({
    actor: "调度员 张敏",
    action: "告警转派",
    target: alert.value.id,
    detail: `转派 ${target.value}${remark.value ? `：${remark.value}` : ""}`,
  });
  persist();
  visible.value = false;
  ElMessage.success(`已转接 ${target.value}，通话已录音`);
  emit("done");
}
</script>
