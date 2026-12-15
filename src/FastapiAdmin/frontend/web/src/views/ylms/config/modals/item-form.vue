<!-- 服务项目表单 -->
<template>
  <FaDialog
    v-model="visible"
    :title="props.itemId ? '编辑服务项目' : '新增服务项目'"
    size="md"
    :form-mode="props.itemId ? 'update' : 'create'"
    confirm-text="保存"
    @confirm="submit"
  >
    <p class="ylms-tiny mb-3">配置化：服务项目可叠加、可版本化，无需改代码。</p>

    <ElRow :gutter="12">
      <ElCol :span="12">
        <div class="mb-1 text-xs text-g-500">项目名称 <span class="text-danger">*</span></div>
        <ElInput v-model="form.name" placeholder="如：助浴（居家上门）" />
      </ElCol>
      <ElCol :span="12">
        <div class="mb-1 text-xs text-g-500">服务类别</div>
        <ElSelect v-model="form.cat" class="w-full">
          <ElOption v-for="c in CATS" :key="c" :label="c" :value="c" />
        </ElSelect>
      </ElCol>
    </ElRow>

    <ElRow class="mt-3" :gutter="12">
      <ElCol :span="8">
        <div class="mb-1 text-xs text-g-500">价格（元） <span class="text-danger">*</span></div>
        <ElInputNumber v-model="form.price" :min="0" :step="1" class="w-full" controls-position="right" />
        <div class="ylms-tiny mt-1">入库按分存整型</div>
      </ElCol>
      <ElCol :span="8">
        <div class="mb-1 text-xs text-g-500">标准时长（分）</div>
        <ElInputNumber v-model="form.dur" :min="10" :step="5" class="w-full" controls-position="right" />
      </ElCol>
      <ElCol :span="8">
        <div class="mb-1 text-xs text-g-500">补贴比例（%）</div>
        <ElInputNumber v-model="ratePct" :min="0" :max="100" :step="5" class="w-full" controls-position="right" />
      </ElCol>
    </ElRow>

    <ElRow class="mt-3" :gutter="12">
      <ElCol :span="12">
        <div class="mb-1 text-xs text-g-500">月封顶（元）</div>
        <ElInputNumber v-model="form.cap" :min="0" :step="50" class="w-full" controls-position="right" />
        <div class="ylms-tiny mt-1">0 表示不封顶</div>
      </ElCol>
      <ElCol :span="12">
        <div class="mb-1 text-xs text-g-500">适用范围</div>
        <ElSelect v-model="scope" class="w-full">
          <ElOption label="全区" value="全区" />
          <ElOption label="指定街道" value="指定街道" />
          <ElOption label="指定补贴类型" value="指定补贴类型" />
        </ElSelect>
      </ElCol>
    </ElRow>

    <YlmsNote class="mt-3" tone="info">
      价格变更将生成新规则版本，已在途工单不受影响。
    </YlmsNote>

    <template #footer>
      <div class="flex justify-end gap-2">
        <ElButton @click="visible = false">取消</ElButton>
        <ElButton type="primary" @click="submit">保存</ElButton>
      </div>
    </template>
  </FaDialog>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import { logAudit, persist, ylms } from "../../shared/store";

defineOptions({ name: "YlmsItemForm" });

const props = defineProps<{ modelValue: boolean; itemId?: string }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean]; saved: [text: string] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const CATS = ["助餐", "助浴", "助洁", "助医", "助行", "助急", "护理", "关怀", "文娱"];

const form = reactive({ name: "", cat: "助餐", price: 0, dur: 60, subRate: 0.6, cap: 0 });
const ratePct = ref(60);
const scope = ref("全区");

watch(
  () => props.modelValue,
  (open) => {
    if (!open) return;
    const it = props.itemId ? ylms.items.find((i) => i.id === props.itemId) : undefined;
    form.name = it?.name ?? "";
    form.cat = it?.cat ?? "助餐";
    form.price = it?.price ?? 0;
    form.dur = it?.dur ?? 60;
    form.subRate = it?.subRate ?? 0.6;
    form.cap = it?.cap ?? 0;
    ratePct.value = Math.round(form.subRate * 100);
    scope.value = "全区";
  }
);

function submit() {
  if (!form.name.trim()) return ElMessage.warning("请填写项目名称");
  const payload = {
    name: form.name.trim(),
    cat: form.cat,
    price: form.price,
    dur: form.dur,
    subRate: ratePct.value / 100,
    cap: form.cap,
  };
  if (props.itemId) {
    const it = ylms.items.find((i) => i.id === props.itemId);
    if (it) Object.assign(it, payload);
  } else {
    ylms.items.push({ id: `IT-${String(ylms.items.length + 1).padStart(3, "0")}`, ...payload });
  }
  logAudit({
    actor: "系统管理员 陈昊",
    action: props.itemId ? "价格调整" : "项目新增",
    target: props.itemId ?? payload.name,
    detail: `${payload.name} · 价格 ¥${payload.price} · 补贴 ${Math.round(payload.subRate * 100)}% · 规则版本 ${ylms.ruleVersion}`,
  });
  persist();
  visible.value = false;
  emit("saved", props.itemId ? "服务项目已保存" : "服务项目已新增，规则版本 R-2026Q5");
}
</script>
