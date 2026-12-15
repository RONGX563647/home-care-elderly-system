<!-- 家属与住址管理 -->
<template>
  <FaDialog
    title="家属与住址"
    v-model="visible" size="md" form-mode="detail" confirm-text="关闭">
    <template v-if="elder">
      <p class="mb-3 text-xs text-g-500">
        {{ elder.name }} · 一位老人可有多个家属，但只有一个主监护人
      </p>

      <h4 class="mb-2 text-sm font-semibold">家属与监护人</h4>
      <div class="ylms-check">
        <div class="ylms-check__row is-ok">
          <span class="ylms-check__mark">主</span>
          <span class="ylms-check__text">
            {{ elder.family }}　{{ elder.familyPhone }}
            <small>监护优先级 1 · 代办授权：下单 / 支付 / 查进度</small>
          </span>
          <span class="ylms-check__state">已实名</span>
        </div>
        <div class="ylms-check__row is-ok">
          <span class="ylms-check__mark">2</span>
          <span class="ylms-check__text">
            王小雨（次女）　138****6620
            <small>监护优先级 2 · 仅知情查询</small>
          </span>
          <span class="ylms-check__state">已实名</span>
        </div>
        <div class="ylms-check__row is-warn">
          <span class="ylms-check__mark">3</span>
          <span class="ylms-check__text">
            刘阿姨（邻居）　138****9032
            <small>紧急联系人 · 无代办权限</small>
          </span>
          <span class="ylms-check__state">待确认</span>
        </div>
      </div>

      <h4 class="mt-3 mb-2 text-sm font-semibold">住址与坐标</h4>
      <YlmsKv label="社区网格" :value="`${elder.street} ${elder.community} · G-03-012`" />
      <YlmsKv label="门牌" :value="elder.addr" />
      <YlmsKv label="经纬度" value="121.4737, 31.2304" />

      <YlmsNote class="mt-2" tone="info">
        住址坐标用于「按距离匹配」派单与告警到场导航，仅服务期间可见。
      </YlmsNote>

      <h4 class="mt-3 mb-2 text-sm font-semibold">授权记录</h4>
      <div class="ylms-check">
        <div class="ylms-check__row is-ok">
          <span class="ylms-check__mark">✓</span>
          <span class="ylms-check__text">2026-10-08 家属代办授权（1 年）</span>
          <span class="ylms-check__state">有效</span>
        </div>
        <div class="ylms-check__row is-ok">
          <span class="ylms-check__mark">✓</span>
          <span class="ylms-check__text">2026-06-18 能力评估信息共享授权</span>
          <span class="ylms-check__state">有效</span>
        </div>
      </div>
    </template>
    <template #footer>
      <div class="flex justify-end gap-2">
        <ElButton @click="sendAuth">发起新授权</ElButton>
        <ElButton type="primary" @click="visible = false">关闭</ElButton>
      </div>
    </template>
  </FaDialog>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import { ylms } from "../../shared/store";

defineOptions({ name: "YlmsFamilyManage" });

const props = defineProps<{ modelValue: boolean; elderId?: string }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const elder = computed(() => ylms.elders.find((e) => e.id === props.elderId));

function sendAuth() {
  ElMessage.success("已发送授权确认短信");
}
</script>
