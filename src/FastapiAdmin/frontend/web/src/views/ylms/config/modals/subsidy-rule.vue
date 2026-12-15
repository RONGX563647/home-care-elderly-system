<!-- 编辑补贴规则 -->
<template>
  <FaDialog
    v-model="visible"
    title="编辑补贴规则"
    size="md"
    form-mode="update"
    confirm-text="提交评审"
    @confirm="submit"
  >
    <p class="ylms-tiny mb-3">规则变更需民政评审，发布后生成新版本号。</p>

    <div class="ylms-check">
      <div class="ylms-check__row is-ok">
        <span class="ylms-check__mark">2</span>
        <span class="ylms-check__text">
          等级 2 · 失能护理补贴 {{ money0(level2) }}/月
          <small>助浴 80% · 助洁 60%</small>
        </span>
        <span class="ylms-check__state">启用</span>
      </div>
      <div class="ylms-check__row is-ok">
        <span class="ylms-check__mark">3</span>
        <span class="ylms-check__text">
          等级 3 · 失能护理补贴 {{ money0(level3) }}/月
          <small>助浴 90% · 护理 90%</small>
        </span>
        <span class="ylms-check__state">启用</span>
      </div>
    </div>

    <h4 class="mt-3 mb-2 text-sm font-semibold">调整项</h4>
    <ElRow :gutter="12">
      <ElCol :span="12">
        <div class="mb-1 text-xs text-g-500">等级 2 月额度（元）</div>
        <ElInputNumber v-model="level2" :min="0" :step="50" class="w-full" controls-position="right" />
      </ElCol>
      <ElCol :span="12">
        <div class="mb-1 text-xs text-g-500">等级 3 月额度（元）</div>
        <ElInputNumber v-model="level3" :min="0" :step="50" class="w-full" controls-position="right" />
      </ElCol>
    </ElRow>

    <div class="mt-3">
      <div class="mb-1 text-xs text-g-500">变更说明</div>
      <ElInput
        v-model="remark"
        type="textarea"
        :rows="2"
        placeholder="如：根据 2027 年民政预算调整…"
      />
    </div>

    <YlmsNote class="mt-3" tone="warn">
      规则版本化 + 灰度发布：新规则先对 1 个街道生效，观察 2 周后全量。
    </YlmsNote>

    <template #footer>
      <div class="flex justify-end gap-2">
        <ElButton @click="visible = false">取消</ElButton>
        <ElButton @click="saveDraft">存草稿</ElButton>
        <ElButton type="primary" @click="submit">提交评审</ElButton>
      </div>
    </template>
  </FaDialog>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import { money0 } from "../../shared/store";

defineOptions({ name: "YlmsSubsidyRule" });

const props = defineProps<{ modelValue: boolean }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean]; saved: [text: string] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const level2 = ref(600);
const level3 = ref(900);
const remark = ref("");

function saveDraft() {
  visible.value = false;
  emit("saved", "已保存草稿，待评审");
}

function submit() {
  if (!remark.value.trim()) return ElMessage.warning("请填写变更说明");
  visible.value = false;
  emit("saved", "规则已提交民政评审");
}
</script>
