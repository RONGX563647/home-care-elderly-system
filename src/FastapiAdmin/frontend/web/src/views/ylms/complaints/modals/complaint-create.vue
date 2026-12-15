<!-- 受理投诉 -->
<template>
  <FaDialog
    v-model="visible"
    title="受理投诉"
    size="md"
    form-mode="create"
    confirm-text="提交受理"
    @confirm="submit"
  >
    <div class="mb-3">
      <div class="mb-1 text-xs text-g-500">关联工单</div>
      <ElSelect v-model="orderId" class="w-full" filterable placeholder="选择工单（可空）" @change="onOrder">
        <ElOption
          v-for="o in ylms.orders"
          :key="o.id"
          :label="`${o.id} · ${elderName(o.elderId)} · ${itemName(o.itemId)}`"
          :value="o.id"
        />
      </ElSelect>
    </div>

    <ElRow :gutter="12">
      <ElCol :span="12">
        <div class="mb-1 text-xs text-g-500">投诉人</div>
        <ElSelect v-model="elderId" class="w-full" filterable placeholder="选择老人/家属">
          <ElOption v-for="e in ylms.elders" :key="e.id" :label="`${e.name} · ${e.id}`" :value="e.id" />
        </ElSelect>
      </ElCol>
      <ElCol :span="12">
        <div class="mb-1 text-xs text-g-500">投诉类型</div>
        <ElSelect v-model="type" class="w-full">
          <ElOption v-for="t in TYPES" :key="t" :label="t" :value="t" />
        </ElSelect>
      </ElCol>
    </ElRow>

    <div class="mt-3">
      <div class="mb-1 text-xs text-g-500">投诉内容</div>
      <ElInput
        v-model="content"
        type="textarea"
        :rows="3"
        maxlength="200"
        show-word-limit
        placeholder="记录投诉人原话，注明时间、服务人员、争议点"
      />
    </div>

    <ElRow class="mt-3" :gutter="12">
      <ElCol :span="12">
        <div class="mb-1 text-xs text-g-500">定级</div>
        <ElSelect v-model="level" class="w-full">
          <ElOption label="一般" value="一般" />
          <ElOption label="较重" value="较重" />
          <ElOption label="重大" value="重大" />
        </ElSelect>
      </ElCol>
      <ElCol :span="12">
        <div class="mb-1 text-xs text-g-500">处理人</div>
        <ElSelect v-model="owner" class="w-full">
          <ElOption label="监管员 陈静" value="监管员 陈静" />
          <ElOption label="民政 张莉" value="民政 张莉" />
          <ElOption label="网格员 周敏" value="网格员 周敏" />
        </ElSelect>
      </ElCol>
    </ElRow>

    <YlmsNote class="mt-3" tone="info">
      受理后自动生成五段留痕（受理/定级/处置/回访/归档），24 小时内完成首次回访（FR-13）。
    </YlmsNote>

    <template #footer>
      <div class="flex justify-end gap-2">
        <ElButton @click="visible = false">取消</ElButton>
        <ElButton type="primary" :loading="loading" @click="submit">提交受理</ElButton>
      </div>
    </template>
  </FaDialog>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import {
  elderName,
  itemName,
  makeOrderId,
  persist,
  providerOf,
  ylms,
} from "../../shared/store";

defineOptions({ name: "YlmsComplaintCreate" });

const props = defineProps<{ modelValue: boolean }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean]; created: [id: string] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const TYPES = ["服务时长不足", "服务态度", "费用争议", "超时未到", "服务质量", "其他"];

const orderId = ref("");
const elderId = ref("");
const type = ref("服务时长不足");
const content = ref("");
const level = ref("一般");
const owner = ref("监管员 陈静");
const loading = ref(false);

watch(
  () => props.modelValue,
  (open) => {
    if (!open) return;
    orderId.value = "";
    elderId.value = "";
    type.value = "服务时长不足";
    content.value = "";
    level.value = "一般";
    owner.value = "监管员 陈静";
  }
);

function onOrder(id: string) {
  const o = ylms.orders.find((x) => x.id === id);
  if (o) elderId.value = o.elderId;
}

function submit() {
  if (!elderId.value) return ElMessage.warning("请选择投诉人");
  if (content.value.trim().length < 6) return ElMessage.warning("请填写投诉内容（至少 6 个字）");
  loading.value = true;
  const o = ylms.orders.find((x) => x.id === orderId.value);
  const seq = String(ylms.complaints.length + 419).padStart(4, "0");
  const id = `CP-2026-${seq}`;
  ylms.complaints.unshift({
    id,
    orderId: orderId.value || makeOrderId(),
    elderId: elderId.value,
    provider: o?.provider ?? providerOf("PV-01")?.id ?? "PV-01",
    type: type.value,
    content: content.value.trim(),
    time: `${ylms.today.slice(5)} ${ylms.now}`,
    level: level.value,
    status: "处理中",
    owner: owner.value,
    visit: "",
    reply: "",
  });
  persist();
  loading.value = false;
  visible.value = false;
  ElMessage.success("投诉已受理，已分配处置人");
  emit("created", id);
}
</script>
