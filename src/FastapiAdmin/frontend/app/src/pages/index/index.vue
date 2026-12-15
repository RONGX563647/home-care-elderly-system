<script setup lang="ts">
/**
 * 首页（按角色渲染）
 * - 老人端：SOS 一键呼叫 / 六助服务入口 / 进行中工单 / 补贴与探访快捷入口
 * - 家属端：照护对象 / 长者模式 / 今日服务时间线 / 快捷代办 / 消息预览
 * - 护理员端：今日任务（待接单 / 进行中 / 已完成）
 *
 * 对应 FR-01 / FR-05 / FR-07 / FR-12，交互原型 prototype/js/mobile.js。
 */
import type { WorkerTask } from '@/ylms/store'
import {
  currentElder,
  dataSource,
  familyElder,
  HOME_SERVICES,
  itemOf,
  mobile,
  nowClock,
  openBooking,
  ordersOfElder,
  persist,
  planText,
  ui,
  unpaidBillOrderOf,
  unpaidSummary,
  workerActiveOrder,
  workerTasks,
  ylms,
} from '@/ylms'
import { ELDER_MESSAGES, FAMILY_MESSAGES } from '@/ylms/demo'
import { useYlmsScan } from '@/ylms/useYlmsScan'
import { useYlmsNavTitle } from '@/ylms/useYlmsNavTitle'

definePage({
  name: 'home',
  layout: 'tabbar',
  style: { navigationBarTitleText: '居家养老' },
})

const role = computed(() => mobile.role)
const isElder = computed(() => role.value === 'elder')
const isFamily = computed(() => role.value === 'family')
const isWorker = computed(() => role.value === 'worker')

useYlmsNavTitle(() => (isElder.value ? '居家养老' : isFamily.value ? '家属端' : '今日任务'))

const toast = useToast()
const { openScan } = useYlmsScan()

const elder = computed(() => currentElder())
const careElder = computed(() => familyElder())

const greeting = computed(() => {
  // 与演示时钟一致（种子基准 14:12），避免真实时间与演示数据日期对不上
  const h = Number(nowClock().slice(0, 2)) || 12
  if (h < 11)
    return '早上好'
  if (h < 14)
    return '中午好'
  if (h < 18)
    return '下午好'
  return '晚上好'
})

/** 演示日期（与 ylms.today 同源，改种子日期时首页不再写死） */
const demoDate = computed(() => {
  const [, m, d] = ylms.today.split('-')
  return `${Number(m)} 月 ${Number(d)} 日`
})

/** 数据来源标签：与 Web 后台的「已连接后端 / 演示数据」徽标保持同一口径 */
const sourceTip = computed(() => (dataSource.value === 'remote' ? '已连接后端' : '演示数据'))

/** 本周计划上门服务次数（演示口径） */
const weekVisits = 2

/* ---------------- 老人端 ---------------- */

/** 首页展示的「进行中」工单：优先取超时/服务中的最新一单 */
const activeOrder = computed(() => {
  const list = ordersOfElder(elder.value.id)
  return list.find(o => o.status === '服务中')
    ?? list.find(o => o.status === '已超时')
    ?? list.find(o => ['已派单', '已接单', '待派单'].includes(o.status))
})

const activeItem = computed(() => (activeOrder.value ? itemOf(activeOrder.value.itemId) : undefined))

/** 进度：服务中 46%，其余按状态给出演示值 */
const progress = computed(() => {
  const st = activeOrder.value?.status
  if (st === '服务中')
    return 46
  if (st === '已超时')
    return 46
  if (st === '已接单' || st === '已派单')
    return 20
  return 10
})

const unreadCount = computed(() => ELDER_MESSAGES.length)

const subsidyLeft = computed(() => Math.max(0, elder.value.subsidyAmt === 600 ? 180 : Math.round(elder.value.subsidyAmt * 0.3)))

/* ---------------- 家属端 ---------------- */

const familyModeText = computed(() =>
  mobile.familyMode
    ? `可代为下单 · 代为支付 · 月度额度上限 ¥${mobile.quota}`
    : '无法代办，仅可查看公开进度',
)

const todayTraces = [
  { name: '已下单', desc: '助洁服务 · 14:00—15:00', time: '09:12', done: true },
  { name: '王阿姨已出发', desc: '预计 14:05 到达', time: '13:40', done: true },
  { name: '服务进行中', desc: '预计 15:00 结束', time: '14:05', done: false },
  { name: '待签退与评价', desc: '服务完成后推送照片', time: '—', done: false },
]

const familyQuick = computed(() => [
  { key: 'book', icon: '＋', title: '代下单', sub: '选择服务', cls: 'is-blue' },
  { key: 'pay', icon: '￥', title: '代付账单', sub: familyUnpaid.value.count ? `${familyUnpaid.value.count} 张待付` : '暂无待付', cls: 'is-orange' },
  { key: 'quota', icon: '额', title: '额度设置', sub: '', cls: 'is-green' },
  { key: 'contacts', icon: '☎', title: '紧急联系人', sub: '3 位', cls: 'is-red' },
  { key: 'assess', icon: '▤', title: '能力评估', sub: '中度失能', cls: 'is-violet' },
  { key: 'device', icon: '◎', title: '设备状态', sub: '2 台在线', cls: 'is-blue' },
])

/** 家属当前照护对象的未付账单（切换照护对象后自动跟随） */
const familyUnpaid = computed(() => unpaidSummary(careElder.value.id))

function familyQuickTap(key: string) {
  if (key === 'book') {
    if (!mobile.familyMode) {
      ui.authorize = true
      return
    }
    openBooking('IT-003', 'family')
    return
  }
  if (key === 'pay') {
    const target = unpaidBillOrderOf(careElder.value.id)
    // 无待付时也打开弹层，由弹层给出空态与「暂无待付账单」提示
    if (target)
      ui.familyPayOrderId = target.id
    else
      ui.familyPayOrderId = 'none'
    return
  }
  if (key === 'quota') {
    ui.quota = true
    return
  }
  if (key === 'contacts')
    ui.infoKey = 'family-contacts'
  else if (key === 'assess')
    ui.infoKey = 'family-assess'
  else if (key === 'device')
    ui.infoKey = 'family-device'
}

function openProfile(key: string) {
  ui.infoKey = `family-${key}`
}

/* ---------------- 护理员端 ---------------- */

const WORKER_TABS: { key: WorkerTask['tab'], label: string }[] = [
  { key: 'todo', label: '待接单' },
  { key: 'doing', label: '进行中' },
  { key: 'done', label: '已完成' },
]

const tasks = computed(() => workerTasks())

const taskList = computed(() => tasks.value.filter(t => t.tab === mobile.workerTab))

const doingCount = computed(() => tasks.value.filter(t => t.tab === 'doing').length)
const doneCount = computed(() => tasks.value.filter(t => t.tab === 'done').length)

function setWorkerTab(tab: WorkerTask['tab']) {
  mobile.workerTab = tab
  persist()
}

function taskTone(task: WorkerTask) {
  if (task.urgent)
    return 'danger'
  if (task.tab === 'doing')
    return 'success'
  if (task.tab === 'done')
    return 'info'
  return 'warning'
}

function taskStateText(task: WorkerTask) {
  return task.extra.split(' · ')[0] ?? task.extra
}

function acceptTask(task: WorkerTask) {
  ui.workerAcceptId = task.order.id
}

function rejectTask(task: WorkerTask) {
  ui.workerRejectId = task.order.id
}

function startService(task: WorkerTask) {
  if (task.order.status === '服务中')
    ui.serviceId = task.order.id
  else
    openScan(task.order.id)
}

function viewReceipt(task: WorkerTask) {
  ui.receiptId = task.order.id
}

function goWork() {
  uni.switchTab({ url: '/pages/work/index' })
}

function goSubsidy() {
  uni.switchTab({ url: '/pages/subsidy/index' })
}
</script>

<template>
  <view class="page-wraper tabbar-wraper yl-screen" :class="{ 'yl-big': isElder && mobile.bigMode }">
    <!-- ================= 老人端首页 ================= -->
    <view v-if="isElder" class="yl-page yl-page--elder">
      <view class="yl-head">
        <view class="min-w-0 flex-1">
          <view class="yl-hi">
            {{ greeting }}，{{ elder.name }}
          </view>
          <view class="yl-sub">
            {{ demoDate }} · 晴 8℃ · 本周 {{ weekVisits }} 次上门服务 · {{ sourceTip }}
          </view>
        </view>
        <view class="yl-msg-btn" @click="ui.messages = true">
          消息
          <text v-if="unreadCount" class="yl-msg-dot" />
        </view>
      </view>

      <!-- 一键呼叫 -->
      <view class="yl-sos-card">
        <view class="yl-sos" @click="ui.sos = true">
          <text class="yl-sos__main">SOS</text>
          <text class="yl-sos__cap">一键呼叫</text>
        </view>
        <view class="yl-sos-tip">
          一键呼叫 · 紧急求助<br>平均 30 秒内响应 · 已授权 3 位紧急联系人
        </view>
      </view>

      <!-- 常用服务 -->
      <view class="yl-sec">
        <text class="yl-sec__title">常用服务</text>
        <text class="yl-sec__link is-primary" @click="ui.services = true">
          更多服务 ›
        </text>
      </view>
      <view class="yl-tiles">
        <view
          v-for="svc in HOME_SERVICES" :key="svc.id" class="yl-tile"
          @click="openBooking(svc.id, 'elder')"
        >
          <view class="yl-tile__ic">
            {{ svc.icon }}
          </view>
          <text class="yl-tile__name">{{ svc.name }}</text>
          <text class="yl-tile__price">{{ svc.price }}</text>
        </view>
      </view>

      <!-- 进行中工单 -->
      <view class="yl-sec">
        <text class="yl-sec__title">我的工单</text>
        <text class="yl-sec__link" @click="goWork">
          查看全部 ›
        </text>
      </view>
      <view v-if="activeOrder" class="yl-now-card">
        <view class="yl-now-card__top">
          <text class="yl-now-card__ttl">{{ activeItem?.name ?? '上门服务' }}</text>
          <YlPill :text="activeOrder.status" :tone="activeOrder.status === '已超时' ? 'danger' : 'primary'" />
        </view>
        <view class="yl-mini-lines">
          护理员 {{ activeOrder.caregiver || '待分配' }} · {{ planText(activeOrder) }} · {{ activeOrder.addr }}<br>
          {{ activeOrder.status === '已超时' ? `已超时 ${activeOrder.late ?? 12} 分钟，已自动催单` : '服务进度实时同步，签到后可见照片' }}
        </view>
        <view class="yl-progress">
          <text class="yl-progress__bar" :style="{ width: `${progress}%` }" />
        </view>
        <view class="yl-row yl-row--between">
          <text class="yl-faint">服务进度 {{ progress }}%</text>
          <view class="yl-btn yl-btn--soft yl-btn--sm" @click="ui.orderDetailId = activeOrder.id">
            查看详情
          </view>
        </view>
      </view>
      <view v-else class="yl-empty">
        暂无进行中的工单，点击上方服务即可预约
      </view>

      <!-- 快捷入口 -->
      <view class="yl-quick">
        <view class="yl-quick__item" @click="goSubsidy">
          补贴查询
          <small>余额 ¥{{ subsidyLeft }} · 12 月</small>
        </view>
        <view class="yl-quick__item" @click="ui.careVisit = true">
          关怀探访
          <small>本周三 14:00</small>
        </view>
      </view>
    </view>

    <!-- ================= 家属端首页 ================= -->
    <view v-else-if="isFamily" class="yl-page yl-page--family">
      <view class="yl-head">
        <view class="min-w-0 flex-1">
          <view class="yl-hi">
            我的家人
          </view>
        </view>
        <text class="yl-sec__link is-primary" @click="ui.switchElder = true">
          切换
        </text>
      </view>

      <view class="yl-fm-elder">
        <view class="yl-avatar yl-avatar--warm">
          {{ careElder.name.slice(0, 1) }}
        </view>
        <view class="min-w-0 flex-1">
          <view class="yl-item__t mb-0">
            <text>{{ careElder.name }}（母亲）· {{ careElder.age }} 岁 · {{ careElder.living }}</text>
          </view>
          <view class="yl-faint mt-1">
            {{ careElder.street }} {{ careElder.community }}
          </view>
        </view>
        <view class="yl-btn yl-btn--ghost yl-btn--sm" @click="ui.switchElder = true">
          切换 ›
        </view>
      </view>

      <!-- 长者模式 -->
      <view class="yl-mode-card">
        <view class="min-w-0 flex-1">
          <text class="yl-mode-card__t">{{ mobile.familyMode ? '长者模式已开启' : '长者模式已关闭' }}</text>
          <text class="yl-mode-card__s">{{ familyModeText }}</text>
        </view>
        <wd-switch
          :model-value="mobile.familyMode"
          size="22px"
          @change="ui.authorize = true"
        />
      </view>

      <!-- 今日服务 -->
      <view class="yl-sec">
        <text class="yl-sec__title">今日服务</text>
        <text class="yl-sec__link" @click="openProfile('visit')">
          全部记录 ›
        </text>
      </view>
      <view class="yl-card yl-card--flat">
        <view class="yl-timeline">
          <view
            v-for="(t, i) in todayTraces" :key="i" class="yl-tl"
            :class="t.done ? 'is-done' : (i === 2 ? 'is-now' : '')"
          >
            <text class="yl-tl__nd" />
            <view class="yl-tl__c">
              <text class="yl-tl__name">{{ t.name }}</text>
              <text class="yl-tl__desc">{{ t.desc }}</text>
            </view>
            <text class="yl-tl__tm">{{ t.time }}</text>
          </view>
        </view>
      </view>
      <YlNote type="info" text="最关心的信息优先：人到了没有、服务做没做，而不是工单状态码。" />

      <!-- 快捷代办 -->
      <view class="yl-sec">
        <text class="yl-sec__title">快捷代办</text>
      </view>
      <view class="yl-tiles">
        <view v-for="q in familyQuick" :key="q.key" class="yl-tile" @click="familyQuickTap(q.key)">
          <view class="yl-tile__ic" :style="q.key === 'pay' ? 'background: var(--yl-amber-soft); color: var(--yl-amber)' : q.key === 'quota' ? 'background: var(--yl-green-soft); color: var(--yl-green)' : ''">
            {{ q.icon }}
          </view>
          <text class="yl-tile__name">{{ q.title }}</text>
          <text class="yl-tile__price">{{ q.key === 'quota' ? `¥${mobile.quota}` : q.sub }}</text>
        </view>
      </view>

      <!-- 消息预览 -->
      <view class="yl-sec">
        <text class="yl-sec__title">消息提醒</text>
        <text class="yl-sec__link" @click="goSubsidy">
          全部 ›
        </text>
      </view>
      <view class="yl-list">
        <view v-for="(m, i) in FAMILY_MESSAGES.slice(1, 3)" :key="i" class="yl-item">
          <view class="yl-item__t">
            <text>{{ m.title }}</text>
            <text class="yl-faint">{{ m.time }}</text>
          </view>
          <view class="yl-item__s">
            {{ m.body }}
          </view>
        </view>
      </view>
    </view>

    <!-- ================= 护理员端：今日任务 ================= -->
    <view v-else class="yl-page yl-page--worker">
      <view class="yl-wk-head">
        <view class="yl-wk-head__h">
          今日任务
        </view>
        <view class="yl-wk-head__p">
          王阿姨 · 康乐家政 · 共 {{ tasks.length }} 单 · 进行中 {{ doingCount }} 单 · 已完成 {{ doneCount }} 单
        </view>
      </view>

      <view class="yl-tabs">
        <view
          v-for="t in WORKER_TABS" :key="t.key" class="yl-tabs__item"
          :class="{ 'is-on': mobile.workerTab === t.key }" @click="setWorkerTab(t.key)"
        >
          {{ t.label }}
        </view>
      </view>

      <template v-if="taskList.length">
        <view v-for="task in taskList" :key="task.order.id" class="yl-wk-card">
          <view class="yl-wk-card__h">
            <view class="min-w-0 flex-1">
              <text class="yl-wk-card__t">{{ task.title }}</text>
              <text class="yl-wk-card__s">{{ task.time }} · 工单 {{ task.order.id.slice(-8) }}</text>
            </view>
            <YlPill :text="taskStateText(task)" :tone="taskTone(task)" />
          </view>
          <view class="yl-wk-meta">
            <view class="yl-wk-meta__r">
              <b>地址</b><text>{{ task.addr }}</text>
            </view>
            <view class="yl-wk-meta__r">
              <b>备注</b><text>{{ task.remark }}</text>
            </view>
            <view class="yl-wk-meta__r">
              <b>补贴</b><text>{{ task.tab === 'done' ? '已结算' : '系统自动核算，无需手工填单' }}</text>
            </view>
          </view>
          <view class="yl-wk-actions">
            <template v-if="task.tab === 'todo'">
              <view class="yl-btn yl-btn--primary" @click="acceptTask(task)">
                接单
              </view>
              <view class="yl-btn" @click="rejectTask(task)">
                无法接单
              </view>
            </template>
            <template v-else-if="task.tab === 'doing'">
              <view class="yl-btn yl-btn--primary" @click="startService(task)">
                {{ task.order.status === '服务中' ? '服务中' : '扫码签到' }}
              </view>
              <view class="yl-btn" @click="ui.serviceId = task.order.id">
                服务留痕
              </view>
            </template>
            <template v-else>
              <view class="yl-btn yl-btn--soft yl-btn--block" @click="viewReceipt(task)">
                查看服务凭证
              </view>
            </template>
          </view>
        </view>
        <view class="yl-item yl-mt12">
          <view class="yl-item__s">
            提示：拒单需填写原因并申请调度重新派单，频繁拒单将影响个人信用分。
          </view>
        </view>
      </template>
      <view v-else class="yl-empty">
        暂无{{ WORKER_TABS.find(t => t.key === mobile.workerTab)?.label }}任务
      </view>
    </view>
  </view>
</template>
