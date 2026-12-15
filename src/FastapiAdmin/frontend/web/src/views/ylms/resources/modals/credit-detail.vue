<!-- 信用评分明细 -->
<template>
  <FaDialog
    title="评分明细"
    v-model="visible" size="md" form-mode="detail" confirm-text="关闭">
    <template v-if="provider">
      <p class="mb-3 text-xs text-g-500">
        {{ provider.name }} · {{ provider.quarter }} · 规则版本 CR-2026
      </p>
      <div class="ylms-total">
        <div class="ylms-total__line">
          <span>准时率（权重 40%）</span>
          <span>{{ (provider.ontime * 100).toFixed(1) }}% → {{ provider.score.ontime }} 分</span>
        </div>
        <div class="ylms-total__line">
          <span>服务评价（权重 40%）</span>
          <span>{{ provider.rating }} ★ → {{ provider.score.quality }} 分</span>
        </div>
        <div class="ylms-total__line">
          <span>投诉率（权重 20%）</span>
          <span>{{ provider.complaints }} 件 → {{ provider.score.complaint }} 分</span>
        </div>
        <div class="ylms-total__line is-big"><span>综合信用分</span><span>{{ provider.credit }}</span></div>
      </div>

      <h4 class="mt-4 mb-2 text-sm font-semibold">评分依据事件</h4>
      <div class="ylms-check">
        <div class="ylms-check__row is-ok">
          <span class="ylms-check__mark">+</span>
          <span class="ylms-check__text">准时到达 1,186 单（{{ (provider.ontime * 100).toFixed(1) }}%）</span>
          <span class="ylms-check__state">正向</span>
        </div>
        <div class="ylms-check__row is-ok">
          <span class="ylms-check__mark">+</span>
          <span class="ylms-check__text">5 星评价 642 条</span>
          <span class="ylms-check__state">正向</span>
        </div>
        <div class="ylms-check__row is-no">
          <span class="ylms-check__mark">−</span>
          <span class="ylms-check__text">超时 49 单（含 3 单超 30 分钟）</span>
          <span class="ylms-check__state">扣 8 分</span>
        </div>
        <div class="ylms-check__row is-no">
          <span class="ylms-check__mark">−</span>
          <span class="ylms-check__text">投诉 {{ provider.complaints }} 件，其中成立 1 件</span>
          <span class="ylms-check__state">扣 4 分</span>
        </div>
      </div>
      <YlmsNote class="mt-3" tone="info">
        评价规则已在社区公示 30 日，服务商可在结果公示后 7 日内申诉。
      </YlmsNote>
    </template>
    <template #footer>
      <div class="flex justify-end gap-2">
        <ElButton @click="emit('appeal')">查看申诉</ElButton>
        <ElButton type="primary" @click="visible = false">关闭</ElButton>
      </div>
    </template>
  </FaDialog>
</template>

<script setup lang="ts">
import { providerOf } from "../../shared/store";

defineOptions({ name: "YlmsCreditDetail" });

const props = defineProps<{ modelValue: boolean; providerId?: string }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean]; appeal: [] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const provider = computed(() => (props.providerId ? providerOf(props.providerId) : undefined));
</script>
