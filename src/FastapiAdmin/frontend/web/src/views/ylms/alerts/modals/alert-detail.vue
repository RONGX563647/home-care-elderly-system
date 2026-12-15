<!-- 告警详情 -->
<template>
  <FaDialog v-model="visible" title="告警详情" size="md" form-mode="detail" confirm-text="关闭">
    <template v-if="alert && elder">
      <div class="ylms-profile">
        <span class="ylms-profile__avatar is-amber">{{ elder.name.slice(0, 1) }}</span>
        <div class="ylms-profile__body">
          <div class="ylms-profile__title">
            {{ elder.name }} · {{ elder.age }} 岁 · {{ elder.living }}
            <FaStatusTag :type="statusType(alert.status)" :label="alert.status" size="small" />
          </div>
          <div class="ylms-profile__sub">{{ alert.addr }} · 设备 {{ alert.device }}</div>
        </div>
      </div>

      <div class="mt-3">
        <YlmsKv label="触发时间" :value="alert.time" />
        <YlmsKv label="响应时长" :value="`${elapsed} 秒`" />
        <YlmsKv label="处置人" :value="alert.resp || '—'" />
        <YlmsKv label="处置结果" :value="alert.result || '—'" />
      </div>

      <h4 class="mt-3 mb-2 text-sm font-semibold">处置轨迹</h4>
      <div class="ylms-trace">
        <div
          v-for="(t, i) in alert.trace"
          :key="i"
          class="ylms-trace__item"
          :class="{ 'is-now': i === alert.trace.length - 1 }"
        >
          <span class="ylms-trace__dot" />
          <div class="ylms-trace__body">
            <div class="ylms-trace__desc">{{ t[1] }}</div>
          </div>
          <span class="ylms-trace__time">{{ t[0] }}</span>
        </div>
      </div>

      <YlmsNote class="mt-3" tone="warn">
        告警不可由系统自动关闭；误报须记录原因并纳入服务商与街道考核。
      </YlmsNote>
    </template>
    <template #footer>
      <div class="flex justify-end gap-2">
        <ElButton @click="alert && emit('handle', alert.id)">继续处置</ElButton>
        <ElButton type="primary" @click="visible = false">关闭</ElButton>
      </div>
    </template>
  </FaDialog>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { alertElapsed, demoNowSeconds, statusType, ylms } from "../../shared/store";

defineOptions({ name: "YlmsAlertDetail" });

const props = defineProps<{ modelValue: boolean; alertId?: string }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean]; handle: [id: string] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const alert = computed(() => ylms.alerts.find((a) => a.id === props.alertId));
const elder = computed(() => ylms.elders.find((e) => e.id === alert.value?.elderId));

const nowSec = ref(demoNowSeconds());
let timer: ReturnType<typeof setInterval> | undefined;
onMounted(() => {
  timer = setInterval(() => (nowSec.value = demoNowSeconds()), 1000);
});
onBeforeUnmount(() => clearInterval(timer));

const elapsed = computed(() => (alert.value ? alertElapsed(alert.value, nowSec.value) : 0));
</script>
