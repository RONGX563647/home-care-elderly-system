<!-- 新建工单 / 电话代录 -->
<template>
  <FaDialog
    v-model="visible"
    title="新建工单 / 电话代录"
    size="lg"
    form-mode="create"
    confirm-text="生成工单"
    @confirm="submit"
  >
    <div class="flex flex-col gap-3">
      <ElSteps :active="2" simple class="mb-1">
        <ElStep title="选择对象" status="finish" />
        <ElStep title="选择服务" status="finish" />
        <ElStep title="资格校验" status="process" />
        <ElStep title="生成工单" />
      </ElSteps>

      <ElRow :gutter="12">
        <ElCol :span="12">
          <div class="mb-1 text-xs text-g-500">服务对象 *</div>
          <ElSelect v-model="form.elderId" class="w-full">
            <ElOption
              v-for="e in ylms.elders"
              :key="e.id"
              :label="`${e.name} · ${e.age}岁 · ${e.living} · ${abilityText(e.ability)}`"
              :value="e.id"
            />
          </ElSelect>
        </ElCol>
        <ElCol :span="12">
          <div class="mb-1 text-xs text-g-500">预约来源 *</div>
          <ElSelect v-model="form.source" class="w-full">
            <ElOption v-for="s in sources" :key="s" :label="s" :value="s" />
          </ElSelect>
        </ElCol>
      </ElRow>

      <div>
        <div class="mb-1 text-xs text-g-500">服务项目 *</div>
        <ElSelect v-model="form.itemId" class="w-full">
          <ElOption
            v-for="it in ylms.items"
            :key="it.id"
            :label="`${it.name} · ${money(it.price)} · 补贴 ${Math.round(it.subRate * 100)}%`"
            :value="it.id"
          />
        </ElSelect>
      </div>

      <ElRow :gutter="12">
        <ElCol :span="12">
          <div class="mb-1 text-xs text-g-500">计划日期 *</div>
          <ElSelect v-model="form.date" class="w-full">
            <ElOption label="今天 12-14" value="today" />
            <ElOption label="明天 12-15" value="tomorrow" />
          </ElSelect>
        </ElCol>
        <ElCol :span="12">
          <div class="mb-1 text-xs text-g-500">计划时段 *</div>
          <ElSelect v-model="form.time" class="w-full">
            <ElOption v-for="t in timeSlots" :key="t" :label="t" :value="t" />
          </ElSelect>
        </ElCol>
      </ElRow>

      <div>
        <h4 class="mb-2 text-sm font-semibold">资格与余额校验</h4>
        <div class="ylms-check">
          <div
            v-for="row in checks"
            :key="row.text"
            class="ylms-check__row"
            :class="row.ok ? 'is-ok' : 'is-no'"
          >
            <span class="ylms-check__mark">{{ row.ok ? "✓" : "✕" }}</span>
            <span class="ylms-check__text">{{ row.text }}</span>
            <span class="ylms-check__state">{{ row.ok ? "通过" : "不通过" }}</span>
          </div>
        </div>
      </div>

      <div v-if="bill" class="ylms-total">
        <div class="ylms-total__line"><span>项目价格</span><span>{{ money(bill.total) }}</span></div>
        <div class="ylms-total__line">
          <span>补贴抵扣（{{ Math.round(bill.rate * 100) }}%）</span>
          <span class="text-(--el-color-success)">-{{ money(bill.subsidy) }}</span>
        </div>
        <div class="ylms-total__line is-big"><span>预计自费</span><span>{{ money(bill.self) }}</span></div>
      </div>

      <YlmsNote tone="info">
        校验不通过则不得生成工单；校验结果以快照形式写入工单，便于事后核查。所有来源进入同一工单池。
      </YlmsNote>
    </div>
  </FaDialog>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import { abilityText, calcBill, elderOf, itemOf, makeOrderId, money, persist, ylms } from "../../shared/store";

defineOptions({ name: "YlmsOrderCreate" });

const props = withDefaults(defineProps<{ modelValue: boolean; source?: string }>(), {
  source: "电话（坐席代录）",
});

const emit = defineEmits<{ "update:modelValue": [v: boolean]; created: [id: string] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const sources = ["电话（坐席代录）", "网格员代录", "家属代办", "小程序", "一键呼叫"];
const timeSlots = ["15:00—16:00", "16:00—17:00", "17:00—18:00"];

const form = reactive({
  elderId: ylms.elders[0]?.id ?? "",
  itemId: ylms.items[0]?.id ?? "",
  source: props.source,
  date: "today",
  time: timeSlots[0] ?? "",
});

watch(
  () => props.modelValue,
  (open) => {
    if (!open) return;
    form.elderId = ylms.elders[0]?.id ?? "";
    form.itemId = ylms.items[0]?.id ?? "";
    form.source = props.source;
    form.date = "today";
    form.time = timeSlots[0] ?? "";
  }
);

const bill = computed(() => calcBill(form.itemId, form.elderId));
const currentElder = computed(() => elderOf(form.elderId));

const checks = computed(() => {
  const elder = currentElder.value;
  const item = itemOf(form.itemId);
  const elderOrders = ylms.orders.filter((o) => o.elderId === form.elderId);
  const sameSlot = elderOrders.filter(
    (o) => o.plan.includes(form.time) && !["已取消", "已结算", "已完成"].includes(o.status)
  );
  const unpaid = ylms.orders.some(
    (o) => o.elderId === form.elderId && o.pay === "未付" && ["已完成", "服务中"].includes(o.status)
  );
  return [
    { text: `建档状态：${elder?.status ?? "未建档"}`, ok: elder?.status === "在服务" || elder?.status === "待评估" },
    {
      text: `补贴资格：${elder?.subsidy ?? "无"}${elder?.subsidyAmt ? ` · ${money(elder.subsidyAmt)}/月` : ""}`,
      ok: !!elder?.subsidyAmt,
    },
    { text: `同时段重复预约：${sameSlot.length ? `${sameSlot.length} 条` : "无"}`, ok: sameSlot.length === 0 },
    { text: `历史欠费：${unpaid ? "存在未支付账单" : "无"}`, ok: !unpaid },
    { text: `服务项目可用：${item?.name ?? "—"}`, ok: !!item },
  ];
});

const canSubmit = computed(() => checks.value.every((c) => c.ok));

function submit() {
  if (!canSubmit.value) {
    ElMessage.warning("资格校验未通过，不能生成工单");
    return;
  }
  const elder = currentElder.value;
  const item = itemOf(form.itemId);
  const billValue = bill.value;
  const id = makeOrderId();
  ylms.orders.unshift({
    id,
    elderId: form.elderId,
    itemId: form.itemId,
    provider: "",
    caregiver: "",
    plan: form.time,
    status: "待派单",
    pay: "未付",
    amount: billValue.total,
    subsidy: billValue.subsidy,
    self: billValue.self,
    created: ylms.now,
    source: form.source,
    addr: elder?.addr ?? "",
    trace: [
      {
        name: "已下单",
        time: ylms.now,
        desc: `${form.source}受理，资格校验通过（${item?.name}）`,
        operator: "张敏",
      },
    ],
  });
  persist();
  visible.value = false;
  ElMessage.success(`工单 ${id} 已生成，进入待派单队列`);
  emit("created", id);
}
</script>
