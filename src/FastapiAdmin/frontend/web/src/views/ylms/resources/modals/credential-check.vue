<!-- 资质到期核查 -->
<template>
  <FaDialog
    title="资质到期核查"
    v-model="visible" size="md" form-mode="detail" confirm-text="关闭">
    <YlmsNote tone="info">证书到期前 60 天提醒，过期暂停接单（FR-18）。</YlmsNote>
    <div class="ylms-check mt-3">
      <div class="ylms-check__row is-ok">
        <span class="ylms-check__mark">8</span>
        <span class="ylms-check__text">服务商资质有效</span>
        <span class="ylms-check__state">正常</span>
      </div>
      <div class="ylms-check__row is-warn">
        <span class="ylms-check__mark">3</span>
        <span class="ylms-check__text">30 天内到期</span>
        <span class="ylms-check__state">需续期</span>
      </div>
      <div class="ylms-check__row is-no">
        <span class="ylms-check__mark">2</span>
        <span class="ylms-check__text">已过期（护理员健康证）</span>
        <span class="ylms-check__state">已暂停接单</span>
      </div>
    </div>
    <YlmsNote class="mt-3" tone="warn">
      2 名护理员已暂停接单，其名下 4 单工单已自动退回调度池重新派单。
    </YlmsNote>
    <template #footer>
      <div class="flex justify-end gap-2">
        <ElButton @click="visible = false">关闭</ElButton>
        <ElButton type="primary" @click="sendNotice">发送续期通知</ElButton>
      </div>
    </template>
  </FaDialog>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";

defineOptions({ name: "YlmsCredentialCheck" });

const props = defineProps<{ modelValue: boolean }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

function sendNotice() {
  ElMessage.success("续期通知已发送至服务商联系人");
  visible.value = false;
}
</script>
