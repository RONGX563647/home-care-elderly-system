<!-- 告警处置 -->
<template>
  <FaDialog v-model="visible" title="告警处置" size="md" form-mode="update" confirm-text="处置完成" @confirm="submit">
    <template v-if="alert && elder">
      <div class="ylms-sos mb-3">
        <div class="min-w-0">
          <span class="ylms-sos__live">L{{ alert.level }} · {{ alert.type }} · {{ alert.status }}</span>
          <h3 class="ylms-sos__title">{{ elder.name }} · {{ alert.addr.split(" ").pop() }}</h3>
          <p class="ylms-sos__desc">
            {{ elder.living }} · {{ abilityText(elder.ability) }} · {{ elder.device }} 触发 · {{ alert.time }} 上报
            · 已等待 {{ waited }} 秒
          </p>
        </div>
      </div>

      <h4 class="mb-2 text-sm font-semibold">处置动作（按顺序执行）</h4>
      <div class="ylms-check">
        <div class="ylms-check__row is-ok">
          <span class="ylms-check__mark">1</span>
          <span class="ylms-check__text">呼叫老人终端 / 电话回拨</span>
          <ElButton link type="primary" size="small" @click="call('正在呼叫老人…')">执行</ElButton>
        </div>
        <div class="ylms-check__row">
          <span class="ylms-check__mark">2</span>
          <span class="ylms-check__text">通知主监护人 {{ elder.family }}</span>
          <ElButton link type="primary" size="small" @click="call('已推送短信与电话外呼')">执行</ElButton>
        </div>
        <div class="ylms-check__row">
          <span class="ylms-check__mark">3</span>
          <span class="ylms-check__text">通知网格员上门核实</span>
          <ElButton link type="primary" size="small" @click="call('已派单给网格员周敏')">执行</ElButton>
        </div>
        <div class="ylms-check__row">
          <span class="ylms-check__mark">4</span>
          <span class="ylms-check__text">需要急救：转接 120 并推送地址与病史摘要</span>
          <ElButton link type="danger" size="small" @click="openTransfer">转接</ElButton>
        </div>
      </div>

      <h4 class="mt-3 mb-2 text-sm font-semibold">处置结论</h4>
      <ElRow :gutter="12">
        <ElCol :span="12">
          <div class="mb-1 text-xs text-g-500">老人状态</div>
          <ElSelect v-model="elderState" class="w-full">
            <ElOption label="已确认安全" value="已确认安全" />
            <ElOption label="需上门查看" value="需上门查看" />
            <ElOption label="已送医" value="已送医" />
            <ElOption label="无法联系" value="无法联系" />
          </ElSelect>
        </ElCol>
        <ElCol :span="12">
          <div class="mb-1 text-xs text-g-500">是否误报</div>
          <ElSelect v-model="falseAlarm" class="w-full">
            <ElOption label="否" value="否" />
            <ElOption label="是（按键测试）" value="是（按键测试）" />
            <ElOption label="是（设备故障）" value="是（设备故障）" />
          </ElSelect>
        </ElCol>
      </ElRow>

      <div class="mt-3">
        <div class="mb-1 text-xs text-g-500">处置记录 *</div>
        <ElInput v-model="record" type="textarea" :rows="3" />
      </div>

      <YlmsNote class="mt-3" tone="warn">
        所有告警纳入服务商与街道考核；误报须记录原因，否则不予闭环。
      </YlmsNote>
    </template>
    <template #footer>
      <div class="flex justify-end gap-2">
        <ElButton @click="visible = false">稍后处理</ElButton>
        <ElButton @click="escalate">升级转派</ElButton>
        <ElButton type="primary" @click="submit">处置完成</ElButton>
      </div>
    </template>
  </FaDialog>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import {
  abilityText,
  alertElapsed,
  appendAlertTrace,
  demoNowSeconds,
  logAudit,
  nowClock,
  persist,
  ylms,
} from "../../shared/store";

defineOptions({ name: "YlmsAlertHandle" });

const props = defineProps<{ modelValue: boolean; alertId?: string }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean]; done: []; transfer: [id: string] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const alert = computed(() => ylms.alerts.find((a) => a.id === props.alertId));
const elder = computed(() => ylms.elders.find((e) => e.id === alert.value?.elderId));

const elderState = ref("已确认安全");
const falseAlarm = ref("否");
const record = ref("");

const waited = computed(() => (alert.value ? alertElapsed(alert.value, demoNowSeconds()) : 0));

watch(
  () => props.modelValue,
  (open) => {
    if (!open) return;
    elderState.value = "已确认安全";
    falseAlarm.value = "否";
    const a = alert.value;
    record.value = a
      ? `${a.time} 调度员电话联系老人，老人称头晕；已通知${elder.value?.family ?? "家属"}与网格员周敏；${
          nowClock().slice(0, 5)
        } 网格员到达现场。`
      : "";
    // 打开处置页即进入「处置中」（待响应 → 处置中），完成处置再关闭
    if (a && a.status === "待响应") {
      a.status = "处置中";
      appendAlertTrace(a, nowClock(), "调度员开始处置，状态置为「处置中」");
      persist();
    }
  }
);

function call(msg: string) {
  ElMessage.success(msg);
}

/** 转接 120：关闭本弹窗，由父级打开 alert-transfer */
function openTransfer() {
  if (!alert.value) return;
  visible.value = false;
  emit("transfer", alert.value.id);
}

function escalate() {
  if (!alert.value) return;
  appendAlertTrace(
    alert.value,
    nowClock(),
    `升级转派至街道值班手机，已等待 ${waited.value} 秒`
  );
  alert.value.status = "已转派";
  alert.value.resp = `${nowClock().slice(0, 5)} 调度员张敏`;
  alert.value.result = "已升级转派街道值班，等待上门核实";
  logAudit({
    actor: "调度员 张敏",
    action: "告警升级",
    target: alert.value.id,
    detail: "升级至街道值班手机",
  });
  persist();
  visible.value = false;
  ElMessage.success("已升级至街道值班");
  emit("done");
}

function submit() {
  if (!alert.value) return;
  if (!record.value.trim()) {
    ElMessage.warning("请填写处置记录");
    return;
  }
  alert.value.status = "已关闭";
  alert.value.resp = `${nowClock().slice(0, 5)} 调度员张敏`;
  alert.value.result = `${elderState.value}${falseAlarm.value !== "否" ? ` · 误报：${falseAlarm.value}` : ""}`;
  appendAlertTrace(
    alert.value,
    nowClock(),
    `处置完成：${elderState.value}，触发 24h 回访${falseAlarm.value !== "否" ? `（误报：${falseAlarm.value}）` : ""}`
  );
  logAudit({
    actor: "调度员 张敏",
    action: "告警处置",
    target: alert.value.id,
    detail: `${elderState.value}${falseAlarm.value !== "否" ? ` · 误报：${falseAlarm.value}` : ""}`,
  });
  persist();
  visible.value = false;
  emit("done");
}
</script>
