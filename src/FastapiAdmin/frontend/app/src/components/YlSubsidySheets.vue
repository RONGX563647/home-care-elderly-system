<script setup lang="ts">
/**
 * 补贴相关弹层（老人端 / 家属端）
 * - subsidyApply：补贴资格申请（自动匹配 + 材料上传）
 * - appeal：补贴申诉
 * - familyPayOrderId：家属代付账单
 */
import {
  currentElder,
  familyElder,
  itemOf,
  markOrderPaid,
  mobile,
  money,
  planText,
  unpaidBillOrderOf,
  unpaidOrdersOfElder,
  unpaidSummary,
  ui,
  useIdSheet,
  useSheet,
} from '@/ylms'

const toast = useToast()

const applyVisible = useSheet('subsidyApply')
const appealVisible = useSheet('appeal')
const familyPayVisible = useIdSheet('familyPayOrderId')

const elder = computed(() => currentElder())

function submitApply() {
  applyVisible.value = false
  toast.success('申请已提交，民政将在 5 个工作日内审核')
}

const appeal = reactive({ type: '补贴金额不符', text: '' })
watch(appealVisible, (open) => {
  if (open) {
    appeal.type = '补贴金额不符'
    appeal.text = ''
  }
})

function submitAppeal() {
  if (!appeal.text.trim()) {
    toast.warning('请填写申诉说明')
    return
  }
  appealVisible.value = false
  toast.success('申诉已受理，编号 AP-2026-0126')
}

/* ---------- 家属代付（按当前照护对象的未付订单） ---------- */
const careElder = computed(() => familyElder())
const unpaidList = computed(() => unpaidOrdersOfElder(careElder.value.id))
const unpaidInfo = computed(() => unpaidSummary(careElder.value.id))
const billOrder = computed(() => unpaidBillOrderOf(careElder.value.id))
const billItem = computed(() => (billOrder.value ? itemOf(billOrder.value.itemId) : undefined))
const paid = computed(() => unpaidList.value.length === 0)
const billNo = computed(() => (billOrder.value ? `BL${billOrder.value.id.slice(2)}` : '—'))

function payBill() {
  if (!billOrder.value) {
    toast.warning('暂无待付账单')
    return
  }
  const amount = billOrder.value.self
  markOrderPaid(billOrder.value)
  if (unpaidList.value.length === 0)
    familyPayVisible.value = false
  toast.success(`已为${careElder.value.name}支付 ${money(amount)}，老人端已收到账单结清通知`)
}

function payLater() {
  familyPayVisible.value = false
}

const usedQuota = computed(() => 45 + (paid.value ? 15 : 0))
</script>

<template>
  <!-- 补贴资格申请 -->
  <YlSheet v-model="applyVisible" title="补贴资格申请" sub="系统自动匹配高龄、失能、政府购买三类补贴">
    <view class="yl-profile">
      <view class="yl-avatar yl-avatar--warm">
        {{ elder.name.slice(0, 1) }}
      </view>
      <view class="min-w-0 flex-1">
        <view class="yl-item__t mb-0">
          <text>{{ elder.name }} · {{ elder.age }} 岁</text>
        </view>
        <view class="yl-faint mt-1">
          {{ elder.street }} {{ elder.community }}
        </view>
      </view>
    </view>

    <view class="yl-sheet__dsec">
      自动匹配结果
    </view>
    <view class="yl-checks">
      <view class="yl-check is-ok">
        <text class="yl-check__mark">✓</text>
        <text class="yl-check__text">高龄津贴（≥80 岁）　¥300/月</text>
        <text class="yl-check__st">已享受</text>
      </view>
      <view class="yl-check is-ok">
        <text class="yl-check__mark">✓</text>
        <text class="yl-check__text">失能护理补贴（能力等级 {{ elder.ability }}）　¥{{ elder.subsidyAmt }}/月</text>
        <text class="yl-check__st">已享受</text>
      </view>
      <view class="yl-check is-no">
        <text class="yl-check__mark">✕</text>
        <text class="yl-check__text">政府购买服务（低保 / 特困）</text>
        <text class="yl-check__st">不符合</text>
      </view>
    </view>
    <YlNote type="ok" text="与民政补贴库比对通过，未发现重复享受。" />

    <view class="yl-sheet__dsec">
      申请材料
    </view>
    <view class="yl-photos">
      <view class="yl-photo is-filled">
        <text class="yl-photo__ic">🪪</text>身份证正面
      </view>
      <view class="yl-photo is-filled">
        <text class="yl-photo__ic">📄</text>能力评估报告
      </view>
      <view class="yl-photo">
        <text class="yl-photo__ic">＋</text>补充材料
      </view>
    </view>

    <template #footer>
      <view class="yl-btn yl-btn--ghost" @click="applyVisible = false">
        关闭
      </view>
      <view class="yl-btn yl-btn--primary" @click="submitApply">
        提交申请
      </view>
    </template>
  </YlSheet>

  <!-- 补贴申诉 -->
  <YlSheet v-model="appealVisible" title="补贴申诉" sub="申诉将转由民政监管员处理，24 小时内回访">
    <view class="yl-field">
      <view class="yl-field__label">
        申诉类型 <text class="req">*</text>
      </view>
      <view class="yl-chips">
        <view
          v-for="t in ['补贴金额不符', '补贴未到账', '资格被错误取消']" :key="t" class="yl-chip"
          :class="{ 'is-on': appeal.type === t }" @click="appeal.type = t"
        >
          {{ t }}
        </view>
      </view>
    </view>
    <view class="yl-field">
      <view class="yl-field__label">
        申诉说明 <text class="req">*</text>
      </view>
      <textarea v-model="appeal.text" class="yl-input yl-input--area" placeholder="请描述具体情况，便于核查…" />
    </view>
    <YlNote type="neutral" text="申诉编号将短信发送至您预留的手机号，可在「我的-消息」中查看进度。" />

    <template #footer>
      <view class="yl-btn yl-btn--ghost" @click="appealVisible = false">
        取消
      </view>
      <view class="yl-btn yl-btn--primary" @click="submitAppeal">
        提交申诉
      </view>
    </template>
  </YlSheet>

  <!-- 家属代付账单 -->
  <YlSheet
    v-model="familyPayVisible" title="代付账单"
    :sub="paid ? `${careElder.name} 名下账单已全部结清` : `${careElder.name} · 共 ${unpaidInfo.count} 张待付，合计 ${money(unpaidInfo.self)}`"
  >
    <template v-if="billOrder">
      <view class="yl-item" style="border-color: #fecdd3">
        <view class="yl-item__t">
          <text>{{ billItem?.name ?? '上门服务' }}</text>
          <YlPill :text="paid ? '已支付' : '未支付'" :tone="paid ? 'success' : 'warning'" />
        </view>
        <view class="yl-item__s">
          {{ careElder.name }} · {{ planText(billOrder) }} · 账单号 {{ billNo }}
        </view>
        <view class="yl-fee">
          <view class="yl-fee__line">
            <text>项目合计</text><text>{{ money(billOrder.amount) }}</text>
          </view>
          <view class="yl-fee__line">
            <text>补贴抵扣</text><text class="is-green">-{{ money(billOrder.subsidy) }}</text>
          </view>
          <view class="yl-fee__line is-big">
            <text>自费应付</text><text>{{ money(billOrder.self) }}</text>
          </view>
        </view>
        <view class="yl-chips yl-mt8">
          <view class="yl-chip">
            查看计费明细
          </view>
          <view class="yl-chip">
            规则版本 R-2026Q4
          </view>
        </view>
      </view>
    </template>

    <view v-else class="yl-empty">
      暂无待付账单
    </view>

    <view v-if="billOrder && unpaidInfo.count > 1" class="yl-faint yl-mt8">
      另有 {{ unpaidInfo.count - 1 }} 张待付账单，可在「账单支付」中逐笔处理。
    </view>

    <view class="yl-faint yl-mt12">
      本月已用额度 ¥{{ usedQuota.toFixed(2) }} / ¥{{ mobile.quota }}
    </view>

    <template #footer>
      <template v-if="paid">
        <view class="yl-btn yl-btn--block" @click="payLater">
          关闭
        </view>
      </template>
      <template v-else>
        <view class="yl-btn yl-btn--ghost" @click="payLater">
          稍后
        </view>
        <view class="yl-btn yl-btn--primary" @click="payBill">
          为{{ careElder.name }}支付 {{ money(billOrder?.self ?? 0) }}
        </view>
      </template>
    </template>
  </YlSheet>
</template>
