<script setup lang="ts">
/**
 * 角色切换弹层
 *
 * 演示环境用：同一台设备可在老人 / 家属 / 护理员三端之间切换，
 * 用于完整体验「三端协同」的业务闭环。
 */
import type { MobileRole } from '@/ylms'
import { ROLE_OPTIONS, mobile, setRole, useSheet } from '@/ylms'

const visible = useSheet('roleSwitch')
const router = useRouter()
const toast = useToast()

// 每个角色落到各自的第一页
const HOME: Record<MobileRole, string> = {
  elder: 'home',
  family: 'home',
  worker: 'home',
}

function pick(role: MobileRole) {
  if (mobile.role === role) {
    visible.value = false
    return
  }
  setRole(role)
  visible.value = false
  toast.success(`已切换为${ROLE_OPTIONS.find(r => r.value === role)?.label}`)
  router.pushTab({ name: HOME[role] })
}
</script>

<template>
  <YlSheet v-model="visible" title="切换角色" sub="演示环境可在三端之间自由切换，数据共享同一套">
    <view class="yl-picks">
      <view
        v-for="r in ROLE_OPTIONS" :key="r.value" class="yl-pick"
        :class="{ 'is-on': mobile.role === r.value }" @click="pick(r.value)"
      >
        <view class="yl-pick__radio">
          <view class="yl-pick__c">
            <wd-icon v-if="mobile.role === r.value" name="check" size="11px" />
          </view>
        </view>
        <view class="min-w-0 flex-1">
          <view class="yl-pick__t">
            {{ r.label }}
            <text class="yl-faint" style="font-weight: 500; margin-left: 6px">{{ r.who }}</text>
          </view>
          <view class="yl-pick__s">
            {{ r.desc }}
          </view>
        </view>
      </view>
    </view>
    <YlNote type="neutral" text="切换仅影响当前设备的界面角色，不改变已产生的工单、账单与补贴数据。" />
  </YlSheet>
</template>
