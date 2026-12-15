<!-- 信用申诉处理 -->
<template>
  <FaDialog
    title="信用申诉处理"
    v-model="visible" size="md" form-mode="update" confirm-text="办结" @confirm="submit">
    <template v-if="provider">
      <p class="mb-3 text-xs text-g-500">
        {{ provider.name }} · 申诉编号 AP-CR-2026-0031
      </p>
      <YlmsNote tone="warn">
        服务商对 2 单「超时」判定提出申诉，主张因道路施工绕行。
      </YlmsNote>
      <div class="mt-3">
        <YlmsKv label="申诉时间" value="2026-12-11 10:20" />
        <YlmsKv label="申诉人" :value="`${provider.name} 运营主管 刘洋`" />
      </div>

      <h4 class="mt-3 mb-2 text-sm font-semibold">证据核查</h4>
      <div class="ylms-check">
        <div class="ylms-check__row is-ok">
          <span class="ylms-check__mark">✓</span>
          <span class="ylms-check__text">签到定位：距门牌 14 米，时间 14:12（约定 14:00）</span>
          <span class="ylms-check__state">成立</span>
        </div>
        <div class="ylms-check__row is-ok">
          <span class="ylms-check__mark">✓</span>
          <span class="ylms-check__text">护理员行车轨迹显示绕行，但未提前报备</span>
          <span class="ylms-check__state">部分采纳</span>
        </div>
        <div class="ylms-check__row is-no">
          <span class="ylms-check__mark">✕</span>
          <span class="ylms-check__text">未在超时前 15 分钟报备</span>
          <span class="ylms-check__state">扣分维持</span>
        </div>
      </div>

      <div class="mt-3">
        <div class="mb-1 text-xs text-g-500">处理意见</div>
        <ElInput v-model="opinion" type="textarea" :rows="3" />
      </div>
    </template>
  </FaDialog>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import { providerOf } from "../../shared/store";

defineOptions({ name: "YlmsCreditAppeal" });

const props = defineProps<{ modelValue: boolean; providerId?: string }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});

const provider = computed(() => (props.providerId ? providerOf(props.providerId) : undefined));
const opinion = ref(
  "超时事实成立，扣分维持；但鉴于道路施工属客观因素，本次不计入「连续超时」升级。"
);

function submit() {
  visible.value = false;
  ElMessage.success("申诉已办结，结果已通知服务商");
}
</script>
