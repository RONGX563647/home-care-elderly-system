<script lang="ts" setup>
/**
 * 底部导航：按当前角色渲染（老人 4 项 / 家属 4 项 / 护理员 3 项）
 *
 * 固定四个 tab 页由 pages.json 定义，文案与图标随角色变化；
 * 护理员点「扫码」不跳页，直接打开扫码签到弹层（主路径 ≤3 步）。
 */
import type { MobileRole } from '@/ylms/store'
import { YLMS_TABS } from '@/ylms/nav'
import { mobile, workerActiveOrder } from '@/ylms/store'
import { useYlmsScan } from '@/ylms/useYlmsScan'

const router = useRouter()
const route = useRoute()

const { enabled: watermarkEnabled, content: watermarkContent, color: watermarkColor } = useWatermark()

const { openScan } = useYlmsScan()

const role = computed<MobileRole>(() => mobile.role)
const tabs = computed(() => YLMS_TABS[role.value])

/** 当前 tab 页对应的 tab 名：home / work / subsidy / mine */
const activeRouteName = computed(() => String(route.name ?? ''))

const activeTab = computed(() => {
  const name = activeRouteName.value
  const matched = tabs.value.find(t => t.routeName === name)
  return matched?.name ?? tabs.value[0]?.name ?? 'home'
})

function handleTabbarChange({ value }: { value: string }) {
  if (role.value === 'worker' && value === 'scan') {
    // 「扫码」入口没有指定工单时，绑定当前正在服务的工单
    openScan(workerActiveOrder()?.id)
    return
  }
  const tab = tabs.value.find(t => t.name === value)
  if (!tab || tab.routeName === activeRouteName.value)
    return
  router.pushTab({ name: tab.routeName })
}

onMounted(() => {
  // #ifdef APP
  uni.hideTabBar()
  // #endif
})
</script>

<script lang="ts">
export default {
  options: {
    addGlobalClass: true,
    virtualHost: true,
    styleIsolation: 'shared',
  },
}
</script>

<template>
  <slot />
  <PrivacyPopup />
  <YlmsSheets />
  <wd-gap
    safe-area-bottom
    height="calc(var(--wot-tabbar-height, 50px) + env(safe-area-inset-bottom))"
    custom-class="tabbar-gap"
  />
  <wd-tabbar
    :model-value="activeTab"
    bordered
    safe-area-inset-bottom
    fixed
    custom-style="background: var(--wot-tabbar-bg, #FFFFFF);"
    @change="handleTabbarChange"
  >
    <wd-tabbar-item
      v-for="(item, index) in tabs"
      :key="index"
      :name="item.name"
      :title="item.title"
      :icon="item.icon"
    />
  </wd-tabbar>
  <wd-watermark
    v-if="watermarkEnabled"
    :content="watermarkContent"
    :color="watermarkColor"
    :width="130"
    :height="140"
    :opacity="0.08"
    layout="grid"
  />
</template>
