<!-- 补贴资格申请与审核 -->
<template>
  <FaDialog v-model="visible" title="补贴资格申请与审核" size="md" form-mode="update" confirm-text="审批通过" @confirm="approve">
    <template v-if="elder">
      <div class="ylms-profile">
        <span class="ylms-profile__avatar">{{ elder.name.slice(0, 1) }}</span>
        <div class="ylms-profile__body">
          <div class="ylms-profile__title">
            {{ elder.name }} · {{ elder.age }} 岁 · {{ abilityText(elder.ability) }}
            <ElTag size="small" type="primary" effect="plain">{{ elder.subsidy }}</ElTag>
          </div>
          <div class="ylms-profile__sub">{{ elder.street }} {{ elder.community }}</div>
        </div>
      </div>

      <h4 class="mt-3 mb-2 text-sm font-semibold">自动匹配补贴类型（FR-04）</h4>
      <div class="ylms-check">
        <div class="ylms-check__row" :class="elder.age >= 80 ? 'is-ok' : 'is-no'">
          <span class="ylms-check__mark">{{ elder.age >= 80 ? "✓" : "✕" }}</span>
          <span class="ylms-check__text">高龄津贴（≥80 岁）　¥300/月</span>
          <span class="ylms-check__state">{{ elder.age >= 80 ? "符合" : "不符合" }}</span>
        </div>
        <div class="ylms-check__row" :class="elder.ability >= 2 ? 'is-ok' : 'is-no'">
          <span class="ylms-check__mark">{{ elder.ability >= 2 ? "✓" : "✕" }}</span>
          <span class="ylms-check__text">失能护理补贴（能力等级 ≥2）　¥600-900/月</span>
          <span class="ylms-check__state">{{ elder.ability >= 2 ? "符合" : "不符合" }}</span>
        </div>
        <div class="ylms-check__row" :class="elder.subsidy === '政府购买服务' ? 'is-ok' : 'is-warn'">
          <span class="ylms-check__mark">{{ elder.subsidy === "政府购买服务" ? "✓" : "…" }}</span>
          <span class="ylms-check__text">政府购买服务（低保 / 特困 / 优抚）　¥480/月</span>
          <span class="ylms-check__state">{{ elder.subsidy === "政府购买服务" ? "符合" : "待核" }}</span>
        </div>
      </div>

      <h4 class="mt-3 mb-2 text-sm font-semibold">与民政补贴库比对</h4>
      <YlmsNote tone="success">比对通过：未发现重复享受。若命中重复享受，申请自动挂起并转人工复核。</YlmsNote>

      <h4 class="mt-3 mb-2 text-sm font-semibold">审批流程</h4>
      <ElSteps :active="2" simple>
        <ElStep title="申请" status="finish" />
        <ElStep title="比对" status="finish" />
        <ElStep title="公示 3 天" status="process" />
        <ElStep title="民政审批" />
      </ElSteps>

      <div class="mt-3">
        <div class="mb-1 text-xs text-g-500">审批意见</div>
        <ElInput v-model="opinion" type="textarea" :rows="2" placeholder="如：材料齐全，同意发放…" />
      </div>
    </template>
    <template #footer>
      <div class="flex justify-end gap-2">
        <ElButton @click="reject">驳回</ElButton>
        <ElButton type="primary" @click="approve">审批通过</ElButton>
      </div>
    </template>
  </FaDialog>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import { abilityText, ylms } from "../../shared/store";

defineOptions({ name: "YlmsSubsidyApply" });

const props = defineProps<{ modelValue: boolean; elderId?: string }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const elder = computed(() => ylms.elders.find((e) => e.id === props.elderId));
const opinion = ref("材料齐全，同意发放，次月起执行。");

function approve() {
  visible.value = false;
  ElMessage.success("审批通过，次月起发放");
}

function reject() {
  visible.value = false;
  ElMessage.warning("已驳回并通知申请人");
}
</script>
