<script setup lang="ts">
/**
 * 移动端弹层总装
 *
 * 四个 tab 页共用同一套二级流程（预约 / 支付 / 扫码 / 评价 / 档案明细 …），
 * 统一挂载在 tabbar 布局里，页面只改 `ui` 状态即可打开对应弹层。
 */
</script>

<template>
  <!-- 老人端 -->
  <YlBooking />
  <YlServices />
  <YlMessages />
  <YlCareVisit />
  <YlSos />
  <YlBill />
  <YlPay />
  <YlRate />
  <YlSubsidySheets />
  <!-- 家属端 -->
  <YlFamilySheets />
  <!-- 护理员端 -->
  <YlWorkerSheets />
  <!-- 通用 -->
  <YlOrderDetail />
  <YlInfo />
  <YlRoleSwitch />
</template>
