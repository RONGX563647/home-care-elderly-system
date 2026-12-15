<!-- 模拟终端上报 -->
<template>
  <FaDialog
    title="模拟终端上报"
    v-model="visible" size="md" @confirm="submit">
    <div class="flex flex-col gap-3">
      <ElRow :gutter="12">
        <ElCol :span="12">
          <div class="mb-1 text-xs text-g-500">模拟老人</div>
          <ElSelect v-model="elderId" class="w-full">
            <ElOption v-for="e in ylms.elders" :key="e.id" :label="`${e.name} · ${e.street}`" :value="e.id" />
          </ElSelect>
        </ElCol>
        <ElCol :span="12">
          <div class="mb-1 text-xs text-g-500">告警类型</div>
          <ElSelect v-model="type" class="w-full">
            <ElOption v-for="t in types" :key="t" :label="t" :value="t" />
          </ElSelect>
        </ElCol>
      </ElRow>

      <div>
        <div class="mb-1 text-xs text-g-500">模拟设备</div>
        <ElSelect v-model="device" class="w-full">
          <ElOption label="SOS 按钮 DEV-0031" value="SOS 按钮" />
          <ElOption label="智能手环 DEV-0042" value="智能手环" />
          <ElOption label="门磁 DEV-0055" value="门磁" />
        </ElSelect>
      </div>

      <YlmsNote tone="info">
        模拟上报走同一条告警链路（MQTT 网关 → 告警服务 → 调度端独立通道），用于验证 3 秒必达；不写入生产台账。
      </YlmsNote>
    </div>
    <template #footer>
      <div class="flex justify-end gap-2">
        <ElButton @click="visible = false">取消</ElButton>
        <ElButton type="danger" @click="submit">上报</ElButton>
      </div>
    </template>
  </FaDialog>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import { persist, ylms } from "../../shared/store";

defineOptions({ name: "YlmsAlertSimulate" });

const props = defineProps<{ modelValue: boolean }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean]; done: [id: string] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const types = ["SOS 紧急呼叫", "跌倒检测", "体征异常", "设备离线"];
const elderId = ref(ylms.elders[0]?.id ?? "");
const type = ref("SOS 紧急呼叫");
const device = ref("SOS 按钮");

const LEVEL: Record<string, 1 | 2 | 3 | 4> = {
  "SOS 紧急呼叫": 1,
  跌倒检测: 2,
  体征异常: 3,
  设备离线: 4,
};

function submit() {
  const elder = ylms.elders.find((e) => e.id === elderId.value);
  const id = `AL${Date.now().toString().slice(-8)}`;
  ylms.alerts.unshift({
    id,
    elderId: elderId.value,
    device: device.value,
    type: type.value,
    level: LEVEL[type.value] ?? 1,
    time: ylms.now,
    elapsed: 0,
    status: "待响应",
    resp: "",
    result: "",
    addr: elder?.addr ?? "",
    trace: [
      [ylms.now, `模拟终端上报 ${type.value}（设备 ${device.value}）`],
      [ylms.now, "告警落库，推送调度端独立通道"],
    ],
  });
  persist();
  visible.value = false;
  ElMessage.success("告警已上报，调度端已弹窗");
  emit("done", id);
}
</script>
