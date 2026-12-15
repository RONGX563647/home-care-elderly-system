<script setup lang="ts">
/**
 * 老人端消息（首页右上角「消息」）
 */
import { ui, useSheet } from '@/ylms'
import { ELDER_MESSAGES } from '@/ylms/demo'

const visible = useSheet('messages')

function close() {
  visible.value = false
}
</script>

<template>
  <YlSheet v-model="visible" title="消息" sub="服务动态、补贴到账与社区通知">
    <view class="yl-list">
      <view v-for="(m, i) in ELDER_MESSAGES" :key="i" class="yl-item">
        <view class="yl-item__t">
          <text>{{ m.title }}</text>
          <text class="yl-faint">{{ m.time }}</text>
        </view>
        <view class="yl-item__s">
          {{ m.body }}
        </view>
      </view>
    </view>
    <template #footer>
      <view class="yl-btn yl-btn--primary yl-btn--block" @click="close">
        知道了
      </view>
    </template>
  </YlSheet>
</template>
