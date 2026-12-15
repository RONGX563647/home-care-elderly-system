<script setup lang="ts">
/**
 * 第四个 tab 页（按角色渲染）
 * - 老人端：我的（档案、大字版 / 语音 / 家属代办、设备、联系人、隐私、评估、帮助、电话下单）
 * - 家属端：我的（授权管理、代办记录、通知设置、帮助中心）
 * - 护理员端：我的（证书、结算、排班、服务规范、培训）
 *
 * 对应 NFR-04 适老化、FR-15 授权与额度、FR-18 服务过程留痕。
 */
import {
  abilityText,
  currentElder,
  mobile,
  persist,
  resetDemoData,
  ui,
} from '@/ylms'
import { EQUIPMENTS, ROLE_TITLE } from '@/ylms/demo'
import { useYlmsNavTitle } from '@/ylms/useYlmsNavTitle'

definePage({
  name: 'mine',
  layout: 'tabbar',
  style: { navigationBarTitleText: '我的' },
})

const role = computed(() => mobile.role)
const isElder = computed(() => role.value === 'elder')
const isFamily = computed(() => role.value === 'family')
const isWorker = computed(() => role.value === 'worker')

useYlmsNavTitle(() => (isElder.value ? '我的' : isFamily.value ? '家属端 · 我的' : '护理员端 · 我的'))

const toast = useToast()
const elder = computed(() => currentElder())

function toggleBig() {
  mobile.bigMode = !mobile.bigMode
  persist()
  toast.success(mobile.bigMode ? '已切换到大字版' : '已切换标准字号')
}

function toggleVoice() {
  mobile.voice = !mobile.voice
  persist()
  toast.success(mobile.voice ? '语音提示已开启' : '语音提示已关闭')
}

const elderOthers = [
  { key: 'contacts', title: '紧急联系人', sub: '3 位 · 可独立于监护人设置' },
  { key: 'privacy', title: '隐私与授权', sub: '健康信息、位置信息授权状态' },
  { key: 'assess', title: '评估记录', sub: '最近一次 2026-06-18 · 下次复评 12-18' },
  { key: 'help', title: '帮助与教学', sub: '电话下单 / 子女代办 图文指引' },
]

function openInfo(key: string) {
  ui.infoKey = key
}

const familyOthers = [
  { key: 'auth', title: '授权管理', sub: `4 项代办授权 · 有效期至 2027-12-14` },
  { key: 'record', title: '代办记录', sub: '本月代下单 2 次 · 代付 1 笔' },
  { key: 'notify', title: '通知设置', sub: '告警电话 + 微信推送' },
  { key: 'help', title: '帮助中心', sub: '如何协助老人使用服务' },
]

const workerOthers = [
  { key: 'cert', title: '我的证书', sub: '养老护理员四级 · 健康证有效' },
  { key: 'settle', title: '结算记录', sub: '本月已结算 ¥4,280.00' },
  { key: 'schedule', title: '排班与请假', sub: '本周 5 天 · 周三休息' },
  { key: 'rule', title: '服务规范', sub: '签到签退、照片留痕、隐私要求' },
  { key: 'train', title: '培训中心', sub: '适老化沟通 · 压疮护理' },
]

const WORKER_STATS = [
  { label: '本月完成', value: '38', tone: 'main' },
  { label: '准时率', value: '96.1%', tone: 'green' },
  { label: '平均评分', value: '4.9', tone: 'amber' },
]

const onlineDevices = computed(() => EQUIPMENTS.filter(d => d.online).length)

function switchRole() {
  ui.roleSwitch = true
}

function resetData() {
  resetDemoData()
  toast.success('示范数据已重置')
  setTimeout(() => {
    uni.reLaunch({ url: '/pages/index/index' })
  }, 200)
}
</script>

<template>
  <view class="page-wraper tabbar-wraper yl-screen" :class="{ 'yl-big': isElder && mobile.bigMode }">
    <!-- ================= 老人端 ================= -->
    <view v-if="isElder" class="yl-page yl-page--elder">
      <view class="yl-head">
        <view class="min-w-0 flex-1">
          <view class="yl-hi" style="font-size: 20px">
            我的
          </view>
        </view>
      </view>

      <view class="yl-card yl-mb14">
        <view class="yl-profile">
          <view class="yl-avatar yl-avatar--warm">
            {{ elder.name.slice(0, 1) }}
          </view>
          <view class="min-w-0 flex-1">
            <view class="yl-item__t mb-0">
              <text>{{ elder.name }}</text>
              <YlPill :text="abilityText(elder.ability)" tone="warning" />
            </view>
            <view class="yl-faint mt-1">
              {{ elder.age }} 岁 · {{ elder.living }} · 档案 {{ elder.id.slice(-6) }}
            </view>
          </view>
          <view class="yl-btn yl-btn--soft yl-btn--sm" @click="openInfo('profile')">
            档案
          </view>
        </view>
      </view>

      <!-- 服务设置 -->
      <view class="yl-sec">
        <text class="yl-sec__title">服务设置</text>
      </view>
      <view class="yl-list">
        <view class="yl-item yl-row yl-row--between">
          <view class="yl-grow">
            <view class="yl-item__t mb-0">
              大字版
            </view>
            <view class="yl-faint">
              正文字号 ≥14px，按钮 ≥44px
            </view>
          </view>
          <wd-switch :model-value="mobile.bigMode" size="22px" @change="toggleBig" />
        </view>
        <view class="yl-item yl-row yl-row--between">
          <view class="yl-grow">
            <view class="yl-item__t mb-0">
              语音提示
            </view>
            <view class="yl-faint">
              操作结果将被朗读
            </view>
          </view>
          <wd-switch :model-value="mobile.voice" size="22px" @change="toggleVoice" />
        </view>
        <view class="yl-item yl-row yl-row--between">
          <view class="yl-grow">
            <view class="yl-item__t mb-0">
              家属代办
            </view>
            <view class="yl-faint">
              已授权 王小军（长子）
            </view>
          </view>
          <wd-switch :model-value="mobile.familyMode" size="22px" @change="ui.authorize = true" />
        </view>
      </view>

      <!-- 我的设备 -->
      <view class="yl-sec">
        <text class="yl-sec__title">我的设备</text>
        <text class="yl-sec__link is-primary" @click="openInfo('devices')">
          管理 ›
        </text>
      </view>
      <view class="yl-list">
        <view v-for="(d, i) in EQUIPMENTS.filter(x => x.online)" :key="i" class="yl-item yl-row yl-row--between">
          <view class="yl-grow">
            <view class="yl-item__t mb-0">
              {{ d.name }}
            </view>
            <view class="yl-faint">
              {{ d.desc }}
            </view>
          </view>
          <YlPill text="在线" tone="success" />
        </view>
      </view>
      <view class="yl-faint yl-mt8">
        共 {{ EQUIPMENTS.length }} 台设备，{{ onlineDevices }} 台在线
      </view>

      <!-- 其他 -->
      <view class="yl-sec">
        <text class="yl-sec__title">其他</text>
      </view>
      <view class="yl-list">
        <view
          v-for="item in elderOthers" :key="item.key" class="yl-item yl-row yl-row--between"
          @click="openInfo(item.key)"
        >
          <view class="yl-grow">
            <view class="yl-item__t mb-0">
              {{ item.title }}
            </view>
            <view class="yl-faint">
              {{ item.sub }}
            </view>
          </view>
          <text class="yl-faint">
            ›
          </text>
        </view>
      </view>

      <view class="yl-btn yl-btn--block yl-mt16" @click="openInfo('call')">
        📞 电话下单 / 联系服务站
      </view>
      <view class="yl-btn yl-btn--ghost yl-btn--block yl-mt8" @click="switchRole">
        切换角色（演示）
      </view>
      <view class="yl-btn yl-btn--ghost yl-btn--block yl-mt8" @click="resetData">
        重置示范数据
      </view>
    </view>

    <!-- ================= 家属端 ================= -->
    <view v-else-if="isFamily" class="yl-page yl-page--family">
      <view class="yl-head">
        <view class="min-w-0 flex-1">
          <view class="yl-hi" style="font-size: 20px">
            我的
          </view>
        </view>
      </view>

      <view class="yl-card yl-mb14">
        <view class="yl-profile">
          <view class="yl-avatar">
            王
          </view>
          <view class="min-w-0 flex-1">
            <view class="yl-item__t mb-0">
              <text>王小军</text>
              <YlPill text="已授权" tone="success" />
            </view>
            <view class="yl-faint mt-1">
              长子 · 已实名认证 · 关联 2 位老人
            </view>
          </view>
        </view>
      </view>

      <view class="yl-list">
        <view
          v-for="item in familyOthers" :key="item.key" class="yl-item yl-row yl-row--between"
          @click="openInfo(item.key)"
        >
          <view class="yl-grow">
            <view class="yl-item__t mb-0">
              {{ item.title }}
            </view>
            <view class="yl-faint">
              {{ item.sub }}
            </view>
          </view>
          <text class="yl-faint">
            ›
          </text>
        </view>
      </view>

      <YlNote type="info" text="家属端不是老人端的附属，而是通过「长者模式」获得代办权限的独立客户端。" />
      <view class="yl-btn yl-btn--ghost yl-btn--block yl-mt12" @click="switchRole">
        切换角色（演示）
      </view>
      <view class="yl-btn yl-btn--ghost yl-btn--block yl-mt8" @click="resetData">
        重置示范数据
      </view>
    </view>

    <!-- ================= 护理员端 ================= -->
    <view v-else class="yl-page yl-page--worker">
      <view class="yl-wk-head">
        <view class="yl-wk-head__h">
          我的
        </view>
        <view class="yl-wk-head__p">
          王阿姨 · 康乐家政 · 养老护理员四级
        </view>
      </view>

      <view class="yl-card yl-mb14">
        <view class="yl-row" style="gap: 12px">
          <view class="yl-avatar yl-avatar--green">
            王
          </view>
          <view class="min-w-0 flex-1">
            <view class="yl-item__t mb-0">
              <text>王阿姨</text>
              <YlPill text="在岗" tone="success" />
            </view>
            <view class="yl-faint mt-1">
              证书有效期至 2028-05-20
            </view>
          </view>
        </view>
        <view class="yl-grid3 yl-mt12">
          <view v-for="s in WORKER_STATS" :key="s.label" class="yl-stat">
            <text class="yl-stat__v" :style="s.tone === 'green' ? 'color: var(--yl-green)' : s.tone === 'amber' ? 'color: #d97706' : ''">{{ s.value }}</text>
            <text class="yl-stat__l">{{ s.label }}</text>
          </view>
        </view>
      </view>

      <view class="yl-sec">
        <text class="yl-sec__title">我的服务</text>
      </view>
      <view class="yl-list">
        <view
          v-for="item in workerOthers" :key="item.key" class="yl-item yl-row yl-row--between"
          @click="item.key === 'rule' || item.key === 'train' ? toast.success('内容已加载') : openInfo(item.key)"
        >
          <view class="yl-grow">
            <view class="yl-item__t mb-0">
              {{ item.title }}
            </view>
            <view class="yl-faint">
              {{ item.sub }}
            </view>
          </view>
          <text class="yl-faint">
            ›
          </text>
        </view>
      </view>

      <YlNote type="info" text="护理员仅能读写本人名下工单，看不到费用明细，避免价格争议影响履约。" />
      <view class="yl-btn yl-btn--ghost yl-btn--block yl-mt12" @click="switchRole">
        切换角色（演示）
      </view>
      <view class="yl-btn yl-btn--ghost yl-btn--block yl-mt8" @click="resetData">
        重置示范数据
      </view>
    </view>
  </view>
</template>
