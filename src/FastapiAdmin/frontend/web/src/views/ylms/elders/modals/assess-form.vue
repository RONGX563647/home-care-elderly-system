<!-- 能力评估（ADL / IADL） -->
<template>
  <FaDialog v-model="visible" title="能力评估" size="lg" form-mode="create" confirm-text="提交评估" @confirm="submit">
    <template v-if="elder">
      <div class="ylms-profile">
        <span class="ylms-profile__avatar">{{ elder.name.slice(0, 1) }}</span>
        <div class="ylms-profile__body">
          <div class="ylms-profile__title">{{ elder.name }} · {{ elder.age }} 岁 · {{ elder.living }}</div>
          <div class="ylms-profile__sub">{{ elder.addr }}</div>
        </div>
        <FaStatusTag :type="abilityType(elder.ability)" :label="abilityText(elder.ability)" size="small" />
      </div>

      <ElSteps :active="1" simple class="my-3">
        <ElStep title="身份核实" status="finish" />
        <ElStep title="ADL 六项" status="process" />
        <ElStep title="IADL 与家庭支持" />
        <ElStep title="生成等级" />
      </ElSteps>

      <h4 class="mb-2 text-sm font-semibold">ADL 六项（日常生活活动能力）</h4>
      <div class="flex flex-col gap-2">
        <div v-for="(name, index) in ADL_ITEMS" :key="name" class="flex items-center justify-between gap-3">
          <span class="w-16 text-sm text-g-700">{{ name }}</span>
          <ElRadioGroup v-model="adl[index]" size="small">
            <ElRadioButton v-for="level in ADL_LEVELS" :key="level" :value="level">{{ level }}</ElRadioButton>
          </ElRadioGroup>
        </div>
      </div>

      <h4 class="mt-3 mb-2 text-sm font-semibold">IADL 与家庭支持（条件触发三要素）</h4>
      <ElRow :gutter="12">
        <ElCol :span="12">
          <div class="mb-1 text-xs text-g-500">工具性活动能力</div>
          <ElSelect v-model="iadl" class="w-full">
            <ElOption label="可独立购物、就医" value="独立" />
            <ElOption label="需协助购物、就医" value="需协助" />
            <ElOption label="完全依赖他人" value="完全依赖" />
          </ElSelect>
        </ElCol>
        <ElCol :span="12">
          <div class="mb-1 text-xs text-g-500">家庭支持强度</div>
          <ElSelect v-model="support" class="w-full">
            <ElOption label="子女同住，支持充分" value="充分" />
            <ElOption label="子女异地，支持不足" value="不足" />
            <ElOption label="无亲属，依赖社会供养" value="无亲属" />
          </ElSelect>
        </ElCol>
      </ElRow>

      <ElRow :gutter="12" class="mt-2">
        <ElCol :span="12">
          <div class="mb-1 text-xs text-g-500">支付能力</div>
          <ElSelect v-model="payment" class="w-full">
            <ElOption label="有养老金，可承担自费部分" value="可承担" />
            <ElOption label="低保 / 特困" value="低保" />
            <ElOption label="无稳定收入" value="无收入" />
          </ElSelect>
        </ElCol>
        <ElCol :span="12">
          <div class="mb-1 text-xs text-g-500">评估日期</div>
          <ElInput :model-value="ylms.today" readonly />
        </ElCol>
      </ElRow>

      <h4 class="mt-3 mb-2 text-sm font-semibold">系统复算结果</h4>
      <div class="ylms-total">
        <div class="ylms-total__line"><span>ADL 原始分</span><span>{{ adlRaw }} / 18</span></div>
        <div class="ylms-total__line"><span>IADL 原始分</span><span>{{ iadlRaw }} / 12</span></div>
        <div class="ylms-total__line is-big">
          <span>复算能力等级</span>
          <span>{{ abilityText(recalcLevel) }}（{{ recalcLevel }} 级）</span>
        </div>
      </div>

      <ElRow :gutter="12" class="mt-2">
        <ElCol :span="12">
          <div class="mb-1 text-xs text-g-500">建议服务包</div>
          <ElSelect v-model="pack" class="w-full">
            <ElOption label="助洁 2 次/月 + 助浴 1 次/月 + 关怀探访 1 次/周" value="护理包" />
            <ElOption label="助餐 + 助洁 + 助医" value="基础包" />
          </ElSelect>
        </ElCol>
        <ElCol :span="12">
          <div class="mb-1 text-xs text-g-500">下次复评日期</div>
          <ElInput :model-value="nextAssess" readonly />
        </ElCol>
      </ElRow>

      <YlmsNote class="mt-3" tone="warn">
        评估结果公示 3 天接受邻里监督，防止「人情补贴」；5% 抽检复核（FR-03）。
      </YlmsNote>
    </template>
  </FaDialog>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import { abilityText, abilityType, persist, ylms } from "../../shared/store";

defineOptions({ name: "YlmsAssessForm" });

const props = defineProps<{ modelValue: boolean; elderId?: string }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const ADL_ITEMS = ["进食", "穿衣", "洗澡", "如厕", "转移", "控制二便"];
const ADL_LEVELS = ["独立", "部分协助", "依赖", "完全依赖"];
const ADL_SCORE: Record<string, number> = { 独立: 3, 部分协助: 2, 依赖: 1, "完全依赖": 0 };

const elder = computed(() => ylms.elders.find((e) => e.id === props.elderId));
const adl = reactive<string[]>(["部分协助", "部分协助", "依赖", "部分协助", "独立", "部分协助"]);
const iadl = ref("需协助");
const support = ref("不足");
const payment = ref("可承担");
const pack = ref("护理包");

watch(
  () => props.modelValue,
  (open) => {
    if (open) {
      adl.splice(
        0,
        adl.length,
        ...ADL_ITEMS.map((_, i) => ADL_LEVELS[Math.min(3, (i + 1) % 3)] ?? "独立")
      );
    }
  }
);

const adlRaw = computed(() => adl.reduce((sum, level) => sum + (ADL_SCORE[level] ?? 0), 0));
const iadlRaw = computed(() => (iadl.value === "独立" ? 10 : iadl.value === "需协助" ? 6 : 2));

/** 复算等级：≤5 自理，6-14 轻度，15-20 中度，21+ 重度（对应 Excel FR-03 评级口径） */
const recalcLevel = computed(() => {
  const score = adlRaw.value + Math.round(iadlRaw.value / 2);
  if (score >= 21) return 3;
  if (score >= 15) return 2;
  if (score >= 10) return 1;
  return 0;
});

const nextAssess = computed(() => {
  const year = Number(ylms.today.slice(0, 4)) + 1;
  return `${year}-06-14`;
});

function submit() {
  if (!elder.value) return;
  elder.value.ability = recalcLevel.value;
  elder.value.lastAssess = ylms.today;
  elder.value.nextAssess = nextAssess.value;
  elder.value.overdue = false;
  elder.value.status = "在服务";
  persist();
  visible.value = false;
  ElMessage.success("评估已提交，进入 3 天公示期");
}
</script>
