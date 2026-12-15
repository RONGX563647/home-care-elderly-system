<script setup lang="ts">
/**
 * 一键呼叫 SOS（老人端）
 *
 * 打开弹层即创建本次告警并保存 alertId；3 秒倒计时结束后把**这一条**改为「已接听」。
 * 取消呼叫 / 我已安全都只操作本次告警，不会动到种子里已有的旧告警。
 * 对应 FR-05：30 秒内响应，联动家属、网格员与 120，处置留痕。
 */
import type { AlertItem } from '@/ylms/seed'
import {
  answerSosAlert,
  cancelSosAlert,
  closeSosAlert,
  createSosAlert,
  currentElder,
  ui,
  useSheet,
  ylms,
} from '@/ylms'

const visible = useSheet('sos')
const elder = computed(() => currentElder())
const toast = useToast()

const STEP = 3
const second = ref(STEP)
const answered = ref(false)
/** 本次告警 id 存在 ui 上，多布局实例共用同一会话，避免重复落库 */
const alert = computed<AlertItem | null>(() => ylms.alerts.find(a => a.id === ui.sosAlertId) ?? null)
let timer: ReturnType<typeof setInterval> | undefined

function stopTimer() {
  if (timer) {
    clearInterval(timer)
    timer = undefined
  }
}

function reset() {
  stopTimer()
  second.value = STEP
  answered.value = false
}

/** 打开弹层即落库本次告警，倒计时结束时只改这一条 */
function start() {
  reset()
  if (!ui.sosAlertId)
    ui.sosAlertId = createSosAlert(elder.value.id).id
  timer = setInterval(() => {
    second.value -= 1
    if (second.value <= 0) {
      stopTimer()
      if (ui.sosAlertId)
        answerSosAlert(ui.sosAlertId)
      answered.value = true
    }
  }, 1000)
}

watch(visible, (open) => {
  if (open) {
    start()
  }
  else {
    stopTimer()
    // 下一次呼叫重新落库新告警
    ui.sosAlertId = ''
  }
})

/** 取消呼叫：只把本次告警标记为用户取消 */
function cancel() {
  stopTimer()
  if (ui.sosAlertId) {
    cancelSosAlert(ui.sosAlertId)
    toast.info('已取消本次呼叫，告警记录保留')
  }
  visible.value = false
}

/** 我已安全：只关闭本次告警 */
function handled() {
  stopTimer()
  const closed = ui.sosAlertId
    ? closeSosAlert(ui.sosAlertId, '老人确认安全，24 小时内回访')
    : undefined
  visible.value = false
  toast.success(closed ? '已记录：老人确认安全，24 小时内回访' : '已记录')
}

const barWidth = computed(() => `${Math.max(0, second.value) / STEP * 100}%`)
</script>

<template>
  <YlSheet
    v-model="visible"
    :title="answered ? '调度员已接听' : '正在呼叫紧急救援'"
    :sub="answered ? `${alert?.id ?? ''} · 通话已录音留痕` : '松开手指不会取消，请点击下方按钮'"
  >
    <template v-if="!answered">
      <view class="yl-hero">
        <view class="yl-hero__l1">
          <text class="yl-hero__live" />紧急呼叫已发起
        </view>
        <view class="yl-hero__t">
          正在接通调度中心
        </view>
        <view class="yl-hero__s">
          已同步您的位置与健康档案，调度员将在 30 秒内响应。
        </view>
        <view class="yl-timer">
          <text class="yl-timer__num">{{ Math.max(0, second) }}</text>
          <view class="yl-timer__track">
            <text class="yl-timer__bar" :style="{ width: barWidth }" />
          </view>
        </view>
      </view>

      <YlNote type="warn" text="同时通知：家属 王小军 · 网格员 周敏 · 社区值班 021-6xxx 8800" />

      <view class="yl-checks yl-mt12">
        <view class="yl-check is-ok">
          <text class="yl-check__mark">✓</text>
          <text class="yl-check__text">终端上报 SOS（SOS 按钮 DEV-0031）</text>
          <text class="yl-check__st">已上报</text>
        </view>
        <view class="yl-check is-ok">
          <text class="yl-check__mark">✓</text>
          <text class="yl-check__text">告警落库并推送调度端独立通道</text>
          <text class="yl-check__st">已推送</text>
        </view>
        <view class="yl-check">
          <text class="yl-check__mark">…</text>
          <text class="yl-check__text">等待调度员确认（告警 {{ alert?.id ?? '—' }}）</text>
          <text class="yl-check__st" style="color: var(--yl-amber)">进行中</text>
        </view>
      </view>
    </template>

    <template v-else>
      <YlNote type="ok" text="调度员张敏：王奶奶您好，请问您哪里不舒服？我们已通知您家属和网格员。" />
      <view class="yl-checks yl-mt12">
        <view class="yl-check is-ok">
          <text class="yl-check__mark">✓</text>
          <text class="yl-check__text">告警 {{ alert?.id ?? '—' }} 已被调度员接听</text>
          <text class="yl-check__st">{{ alert?.resp ?? '30 秒内响应' }}</text>
        </view>
        <view class="yl-check is-ok">
          <text class="yl-check__mark">✓</text>
          <text class="yl-check__text">通知家属 王小军</text>
          <text class="yl-check__st">已送达</text>
        </view>
        <view class="yl-check is-ok">
          <text class="yl-check__mark">✓</text>
          <text class="yl-check__text">通知网格员 周敏上门</text>
          <text class="yl-check__st">已接单</text>
        </view>
        <view class="yl-check is-ok">
          <text class="yl-check__mark">✓</text>
          <text class="yl-check__text">不需要急救车</text>
          <text class="yl-check__st">已确认</text>
        </view>
      </view>
      <YlNote type="neutral" text="网格员预计 8 分钟内到达。告警在 24 小时回访后才可闭环。" />
    </template>

    <template #footer>
      <template v-if="answered">
        <view class="yl-btn yl-btn--primary yl-btn--block" @click="handled">
          我已安全，结束呼叫
        </view>
      </template>
      <template v-else>
        <view class="yl-btn yl-btn--ghost" @click="cancel">
          取消呼叫
        </view>
        <view class="yl-btn yl-btn--danger" @click="handled">
          我已安全，结束呼叫
        </view>
      </template>
    </template>
  </YlSheet>
</template>
