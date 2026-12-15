<!-- 安全域划分 -->
<template>
  <FaDialog
    v-model="visible"
    title="安全域划分与跨域流量管控"
    size="lg"
    form-mode="detail"
    confirm-text="关闭"
  >
    <p class="ylms-tiny mb-3">按等保二级要求划分四类安全域（Z1—Z4）。</p>

    <div class="ylms-grid-2">
      <div class="ylms-check">
        <div class="ylms-check__row is-ok">
          <span class="ylms-check__mark">Z1</span>
          <span class="ylms-check__text">
            终端与接入域
            <small>小程序、护理员 APP、SOS 终端；禁止直连 Z3</small>
          </span>
          <span class="ylms-check__state">接入层</span>
        </div>
        <div class="ylms-check__row is-ok">
          <span class="ylms-check__mark">Z2</span>
          <span class="ylms-check__text">
            业务应用域
            <small>四业务域服务、工单与计费引擎、告警服务</small>
          </span>
          <span class="ylms-check__state">应用层</span>
        </div>
        <div class="ylms-check__row is-ok">
          <span class="ylms-check__mark">Z3</span>
          <span class="ylms-check__text">
            数据存储域
            <small>MySQL、Redis、ES、对象存储、KMS</small>
          </span>
          <span class="ylms-check__state">存储层</span>
        </div>
        <div class="ylms-check__row is-ok">
          <span class="ylms-check__mark">Z4</span>
          <span class="ylms-check__text">
            运维与审计域
            <small>堡垒机、日志中心、导出审批</small>
          </span>
          <span class="ylms-check__state">管控层</span>
        </div>
      </div>

      <div class="ylms-check">
        <div class="ylms-check__row is-ok">
          <span class="ylms-check__mark">→</span>
          <span class="ylms-check__text">Z1→Z2 · 允许：令牌校验 + 限流</span>
          <span class="ylms-check__state">强制鉴权</span>
        </div>
        <div class="ylms-check__row is-ok">
          <span class="ylms-check__mark">→</span>
          <span class="ylms-check__text">Z2→Z3 · 允许：最小权限账号 + 密文参数</span>
          <span class="ylms-check__state">加密</span>
        </div>
        <div class="ylms-check__row is-warn">
          <span class="ylms-check__mark">→</span>
          <span class="ylms-check__text">Z4→Z1/2/3 · 受控：堡垒机会话录制</span>
          <span class="ylms-check__state">双因素</span>
        </div>
        <div class="ylms-check__row is-no">
          <span class="ylms-check__mark">✕</span>
          <span class="ylms-check__text">Z1→Z3 · 禁止</span>
          <span class="ylms-check__state">阻断</span>
        </div>
        <div class="ylms-check__row is-no">
          <span class="ylms-check__mark">✕</span>
          <span class="ylms-check__text">Z3→Z1 · 禁止（数据存储域不主动外呼）</span>
          <span class="ylms-check__state">阻断</span>
        </div>
      </div>
    </div>

    <YlmsNote class="mt-3" tone="info">
      任何跨域流量记录源、目的、操作者、报文摘要与时间戳；敏感操作日志留存 3 年。
    </YlmsNote>
  </FaDialog>
</template>

<script setup lang="ts">
defineOptions({ name: "YlmsSecurityZone" });

const props = defineProps<{ modelValue: boolean }>();
const emit = defineEmits<{ "update:modelValue": [v: boolean] }>();

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit("update:modelValue", v),
});
</script>
