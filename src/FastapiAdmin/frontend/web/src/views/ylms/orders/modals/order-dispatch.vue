<!-- 派单调度：四维加权排序 -->
<template>
  <FaDialog
    title="派单调度"
    v-model="visible"
    size="lg"
    form-mode="update"
    confirm-text="确认派单"
    @confirm="confirm"
  >
    <div v-if="order && elder" class="flex flex-col gap-3">
      <div class="ylms-profile">
        <span class="ylms-profile__avatar">{{ elder.name.slice(0, 1) }}</span>
        <div class="ylms-profile__body">
          <div class="ylms-profile__title">
            {{ elder.name }} · {{ elder.age }} 岁 · {{ elder.living }}
            <FaStatusTag :type="abilityType(elder.ability)" :label="abilityText(elder.ability)" size="small" />
            <ElTag v-if="priorityHint" size="small" type="warning" effect="plain">{{ priorityHint }}</ElTag>
          </div>
          <div class="ylms-profile__sub">
            {{ elder.addr }} · {{ item?.name }} · {{ order.plan }}
          </div>
        </div>
      </div>

      <div>
        <h4 class="mb-2 text-sm font-semibold">候选护理员（按四维推荐分排序）</h4>
        <div class="ylms-stack" style="gap: 8px">
          <div
            v-for="c in candidates"
            :key="c.id"
            class="ylms-pick"
            :class="{ 'is-on': selectedId === c.id }"
            @click="selectedId = c.id"
          >
            <span class="ylms-pick__radio" />
            <div class="ylms-pick__body">
              <div class="ylms-pick__title">
                {{ c.name }}
                <FaStatusTag type="info" :label="providerName(c.provider, 4)" size="small" />
                <span class="ylms-faint">距 {{ c.dist }}km · 评分 {{ c.rating }} · 今日 {{ c.today }} 单</span>
              </div>
              <div class="ylms-pick__sub">{{ c.cert }} · 技能：{{ c.skills.join(" / ") }}</div>
              <div class="ylms-dimbar">
                <div class="ylms-dimbar__row">
                  <span>距离</span>
                  <span class="ylms-dimbar__track">
                    <i :style="{ width: `${Math.max(10, 100 - c.dist * 25)}%` }" />
                  </span>
                  <span>{{ c.dist }}km</span>
                </div>
                <div class="ylms-dimbar__row">
                  <span>资质</span>
                  <span class="ylms-dimbar__track">
                    <i :style="{ width: c.skillMatch ? '100%' : '55%' }" />
                  </span>
                  <span>{{ c.skillMatch ? "匹配" : "部分" }}</span>
                </div>
              </div>
            </div>
            <div class="ylms-pick__score">
              {{ c.score }}
              <small>综合分</small>
            </div>
          </div>
        </div>
      </div>

      <ElRow :gutter="12">
        <ElCol :span="12">
          <div class="mb-1 text-xs text-g-500">计划时间</div>
          <ElInput :model-value="order.plan" readonly />
        </ElCol>
        <ElCol :span="12">
          <div class="mb-1 text-xs text-g-500">优先级</div>
          <ElSelect v-model="priority" class="w-full">
            <ElOption label="普通" value="普通" />
            <ElOption label="高（独居 + 重度失能）" value="高" />
            <ElOption label="紧急" value="紧急" />
          </ElSelect>
        </ElCol>
      </ElRow>

      <div>
        <div class="mb-1 text-xs text-g-500">注意事项（推送给护理员）</div>
        <ElInput v-model="remark" type="textarea" :rows="2" />
      </div>

      <YlmsNote tone="warn">
        派单超 30 分钟未接单，系统自动升级至值班主管；跨街道派单会提示协调。
      </YlmsNote>
    </div>
  </FaDialog>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import {
  abilityText,
  abilityType,
  canTransition,
  elderOf,
  itemOf,
  logAudit,
  providerName,
  rankCaregivers,
  transitionOrder,
  ylms,
} from "../../shared/store";

defineOptions({ name: "YlmsOrderDispatch" });

const props = defineProps<{ modelValue: boolean; orderId?: string }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean]; done: [] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const order = computed(() => ylms.orders.find((o) => o.id === props.orderId));
const elder = computed(() => (order.value ? elderOf(order.value.elderId) : undefined));
const item = computed(() => (order.value ? itemOf(order.value.itemId) : undefined));

const candidates = computed(() => (item.value ? rankCaregivers(item.value.cat) : []));
const selectedId = ref("");
const priority = ref("普通");
const remark = ref("");

const priorityHint = computed(() =>
  elder.value && elder.value.living === "独居" && elder.value.ability >= 2 ? "优先权重 +20%" : ""
);

watch(
  () => props.modelValue,
  (open) => {
    if (!open) return;
    selectedId.value = candidates.value[0]?.id ?? "";
    priority.value = elder.value && elder.value.living === "独居" && elder.value.ability >= 3 ? "高" : "普通";
    remark.value = elder.value
      ? elder.value.living === "独居"
        ? "独居老人，请电话确认后再上门；行动不便，请协助开门。"
        : "请按约定时间上门。"
      : "";
  }
);

function confirm() {
  const target = ylms.orders.find((o) => o.id === props.orderId);
  const caregiver = candidates.value.find((c) => c.id === selectedId.value);
  if (!target || !caregiver) {
    ElMessage.warning("请选择护理员");
    return;
  }
  if (!canTransition(target.status, "已派单")) {
    ElMessage.warning(`当前状态「${target.status}」不可派单`);
    return;
  }
  target.provider = caregiver.provider;
  target.caregiver = caregiver.name;
  target.remark = remark.value;
  const result = transitionOrder(target, "已派单", {
    desc: `调度员派单给 ${caregiver.name}（${providerName(caregiver.provider)}）· 优先级 ${priority.value}；等待护理员接单`,
    operator: "张敏",
  });
  if (!result.ok) {
    ElMessage.warning(result.message);
    return;
  }
  logAudit({
    actor: "调度员 张敏",
    action: "派单",
    target: target.id,
    detail: `派单给 ${caregiver.name}（${providerName(caregiver.provider)}）· 优先级 ${priority.value}`,
  });
  visible.value = false;
  ElMessage.success("派单成功，已推送接单通知");
  emit("done");
}
</script>
