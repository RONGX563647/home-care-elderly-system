<!-- 护理员档案 -->
<template>
  <FaDialog v-model="visible" title="护理员档案" size="md" form-mode="detail" confirm-text="关闭">
    <template v-if="caregiver">
      <div class="ylms-profile">
        <span class="ylms-profile__avatar is-green">{{ caregiver.name.slice(0, 1) }}</span>
        <div class="ylms-profile__body">
          <div class="ylms-profile__title">
            {{ caregiver.name }}
            <FaStatusTag
              :type="caregiver.status === '在岗' ? 'success' : 'info'"
              :label="caregiver.status"
              size="small"
            />
          </div>
          <div class="ylms-profile__sub">{{ caregiver.cert }} · 电话 {{ caregiver.phone }}</div>
        </div>
      </div>

      <div class="mt-3">
        <YlmsKv label="所属服务商" :value="providerName(caregiver.provider)" />
        <YlmsKv label="服务技能" :value="caregiver.skills.join(' / ')" />
        <YlmsKv label="今日订单" :value="`${caregiver.today} 单`" />
        <YlmsKv label="评分" :value="`${caregiver.rating} ★`" />
        <YlmsKv label="距当前派单点" :value="`${caregiver.dist} km`" />
      </div>

      <h4 class="mt-3 mb-2 text-sm font-semibold">证书与排班</h4>
      <div class="ylms-check">
        <div class="ylms-check__row is-ok">
          <span class="ylms-check__mark">✓</span>
          <span class="ylms-check__text">{{ caregiver.cert }}</span>
          <span class="ylms-check__state">有效</span>
        </div>
        <div class="ylms-check__row is-ok">
          <span class="ylms-check__mark">✓</span>
          <span class="ylms-check__text">健康证</span>
          <span class="ylms-check__state">有效</span>
        </div>
        <div class="ylms-check__row is-warn">
          <span class="ylms-check__mark">…</span>
          <span class="ylms-check__text">本周排班 5 天</span>
          <span class="ylms-check__state">可调整</span>
        </div>
      </div>
    </template>
    <template #footer>
      <div class="flex justify-end gap-2">
        <ElButton @click="notifyTraining">培训提醒</ElButton>
        <ElButton type="primary" @click="visible = false">关闭</ElButton>
      </div>
    </template>
  </FaDialog>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import { providerName, ylms } from "../../shared/store";

defineOptions({ name: "YlmsCaregiverDetail" });

const props = defineProps<{ modelValue: boolean; caregiverId?: string }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const caregiver = computed(() => ylms.caregivers.find((c) => c.id === props.caregiverId));

function notifyTraining() {
  ElMessage.success("已向护理员发送培训提醒");
}
</script>
