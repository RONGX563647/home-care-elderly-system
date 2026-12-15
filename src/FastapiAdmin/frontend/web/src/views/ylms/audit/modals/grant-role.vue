<!-- 授权管理 -->
<template>
  <FaDialog
    v-model="visible"
    title="授权管理"
    size="md"
    form-mode="create"
    confirm-text="提交"
    @confirm="submit"
  >
    <p class="ylms-tiny mb-3">权限变更由系统管理员发起并经双人复核。</p>

    <ElRow :gutter="12">
      <ElCol :span="12">
        <div class="mb-1 text-xs text-g-500">操作类型</div>
        <ElSelect v-model="op" class="w-full">
          <ElOption label="授予角色" value="授予角色" />
          <ElOption label="调整数据范围" value="调整数据范围" />
          <ElOption label="临时授权" value="临时授权" />
          <ElOption label="回收权限" value="回收权限" />
        </ElSelect>
      </ElCol>
      <ElCol :span="12">
        <div class="mb-1 text-xs text-g-500">用户</div>
        <ElSelect v-model="user" class="w-full">
          <ElOption label="周敏（网格员 · 清河街道）" value="周敏" />
          <ElOption label="刘洋（服务商联系人）" value="刘洋" />
          <ElOption label="王静（评估员）" value="王静" />
        </ElSelect>
      </ElCol>
    </ElRow>

    <h4 class="mt-3 mb-2 text-sm font-semibold">授权内容</h4>
    <div class="ylms-check">
      <label v-for="m in MODULES" :key="m" class="ylms-check__row">
        <ElCheckbox v-model="checked[m]" />
        <span class="ylms-check__text">{{ m }}</span>
        <span class="ylms-check__state">{{ checked[m] ? "编辑" : "—" }}</span>
      </label>
    </div>

    <h4 class="mt-3 mb-2 text-sm font-semibold">临时授权（如需）</h4>
    <ElRow :gutter="12">
      <ElCol :span="12">
        <div class="mb-1 text-xs text-g-500">生效时间</div>
        <ElDatePicker
          v-model="startAt"
          type="datetime"
          class="w-full"
          value-format="YYYY-MM-DD HH:mm"
          placeholder="2026-12-14 14:00"
        />
      </ElCol>
      <ElCol :span="12">
        <div class="mb-1 text-xs text-g-500">失效时间</div>
        <ElDatePicker
          v-model="endAt"
          type="datetime"
          class="w-full"
          value-format="YYYY-MM-DD HH:mm"
          placeholder="2026-12-15 18:00"
        />
      </ElCol>
    </ElRow>

    <YlmsNote class="mt-3" tone="warn">
      临时授权全程录制会话，到期自动回收；所有变更留存操作日志。
    </YlmsNote>

    <template #footer>
      <div class="flex justify-end gap-2">
        <ElButton @click="visible = false">取消</ElButton>
        <ElButton type="primary" @click="submit">提交</ElButton>
      </div>
    </template>
  </FaDialog>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";

defineOptions({ name: "YlmsGrantRole" });

const props = defineProps<{ modelValue: boolean }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const MODULES = ["建档", "评估", "受理", "派单", "签到", "账单", "结算", "告警", "报表"];

const op = ref("授予角色");
const user = ref("周敏");
const checked = reactive<Record<string, boolean>>({
  建档: true,
  评估: true,
  受理: true,
});
const startAt = ref("2026-12-14 14:00");
const endAt = ref("2026-12-15 18:00");

function submit() {
  if (!Object.values(checked).some(Boolean)) return ElMessage.warning("请至少勾选一项权限");
  visible.value = false;
  ElMessage.success("授权已提交，等待双人复核");
}
</script>
