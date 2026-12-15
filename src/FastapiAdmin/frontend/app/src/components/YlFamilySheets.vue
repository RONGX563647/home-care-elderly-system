<script setup lang="ts">
/**
 * 家属端：照护对象 / 家庭成员 / 住址 / 授权与额度
 *
 * FR-15：长者模式=一次性授权 + 月度额度上限 + 可撤销，避免「不知情代决策」。
 */
import type { Elder } from '@/ylms/seed'
import {
  abilityText,
  familyElder,
  mobile,
  money,
  persist,
  ui,
  unpaidSummary,
  useSheet,
  ylms,
} from '@/ylms'

const toast = useToast()

const switchVisible = useSheet('switchElder')
const addVisible = useSheet('addMember')
const addressVisible = useSheet('address')
const authorizeVisible = useSheet('authorize')
const quotaVisible = useSheet('quota')

const careElder = computed(() => familyElder())

/** 可切换的照护对象（与原型一致：2 位） */
const candidates = computed<Elder[]>(() =>
  ylms.elders.filter(e => ['310113000001', '310113000003'].includes(e.id)),
)

function pick(el: Elder) {
  mobile.familyElderId = el.id
  persist()
  switchVisible.value = false
  toast.success('已切换照护对象')
}

/* ---------- 添加成员 ---------- */
const member = reactive({ name: '', rel: '子女', phone: '' })
const MEMBER_AUTH = ['代为下单', '代为支付', '查看能力评估']
const memberAuth = ref<string[]>([])

watch(addVisible, (open) => {
  if (open) {
    member.name = ''
    member.rel = '子女'
    member.phone = ''
    memberAuth.value = []
  }
})

function toggleMemberAuth(a: string) {
  const i = memberAuth.value.indexOf(a)
  if (i >= 0)
    memberAuth.value.splice(i, 1)
  else
    memberAuth.value.push(a)
}

function submitMember() {
  if (!member.name.trim() || !member.phone.trim()) {
    toast.warning('请填写姓名与手机号')
    return
  }
  addVisible.value = false
  toast.success('邀请已发送，待老人确认授权')
}

/* ---------- 住址变更 ---------- */
const addrForm = reactive({ addr: '', street: '', community: '' })
const STREETS = ['清河街道', '锦华街道', '南苑街道']
const COMMUNITIES: Record<string, string[]> = {
  清河街道: ['幸福里社区', '清河苑社区'],
  锦华街道: ['锦华一社区', '锦华二社区'],
  南苑街道: ['南苑二社区', '南苑三社区'],
}

watch(addressVisible, (open) => {
  if (!open)
    return
  addrForm.addr = careElder.value.addr
  addrForm.street = careElder.value.street
  addrForm.community = careElder.value.community
})

function submitAddress() {
  if (!addrForm.addr.trim()) {
    toast.warning('请填写新地址')
    return
  }
  addressVisible.value = false
  toast.success('变更申请已提交，网格员将在 2 个工作日内上门核实')
}

/* ---------- 长者模式 / 授权 ---------- */
const QUOTAS = [300, 500, 1000] as const
const quotaDraft = ref(500)

const AUTH_ITEMS = [
  { key: '代办下单', allow: true },
  { key: '代为支付', allow: true },
  { key: '查看服务进度', allow: true },
  { key: '接收告警通知', allow: true },
]

function confirmAuthorize() {
  mobile.quota = quotaDraft.value
  mobile.familyMode = true
  persist()
  authorizeVisible.value = false
  toast.success('长者模式已开启，老人已收到通知')
}

function closeAuthorize() {
  authorizeVisible.value = false
}

function disableFamilyMode() {
  mobile.familyMode = false
  persist()
  authorizeVisible.value = false
  toast.success('长者模式已关闭')
}

/* ---------- 额度 ---------- */
const careUnpaid = computed(() => unpaidSummary(careElder.value.id))

const quotaUsed = computed(() => {
  // 演示口径：已用额度 = 45 元 + 当前照护对象已代付的账单（无待付即视为已付）
  return 45 + (careUnpaid.value.count ? 0 : 15)
})

watch(quotaVisible, (open) => {
  if (open)
    quotaDraft.value = mobile.quota
})

function saveQuota() {
  mobile.quota = quotaDraft.value
  persist()
  quotaVisible.value = false
  toast.success('额度已更新，已通知老人')
}

const quotaPct = computed(() => Math.min(100, Math.round((quotaUsed.value / Math.max(1, mobile.quota)) * 100)))
</script>

<template>
  <!-- 切换照护对象 -->
  <YlSheet v-model="switchVisible" title="切换照护对象" sub="您已获授权照护 2 位老人">
    <view
      v-for="el in candidates" :key="el.id" class="yl-elder-pick"
      :class="{ 'is-on': mobile.familyElderId === el.id }" @click="pick(el)"
    >
      <view class="yl-avatar yl-avatar--warm">
        {{ el.name.slice(0, 1) }}
      </view>
      <view class="min-w-0 flex-1">
        <view class="yl-item__t mb-0">
          <text>{{ el.name }} · {{ el.age }} 岁</text>
          <YlPill :text="abilityText(el.ability)" tone="warning" />
        </view>
        <view class="yl-faint mt-1">
          {{ el.living }} · {{ el.street }} {{ el.community }}
        </view>
      </view>
    </view>
    <template #footer>
      <view class="yl-btn yl-btn--ghost yl-btn--block" @click="switchVisible = false">
        取消
      </view>
    </template>
  </YlSheet>

  <!-- 添加家庭成员 -->
  <YlSheet v-model="addVisible" title="添加家庭成员" sub="新增成员需老人端确认授权范围">
    <view class="yl-field">
      <view class="yl-field__label">
        姓名 <text class="req">*</text>
      </view>
      <input v-model="member.name" class="yl-input" placeholder="如：王小丽">
    </view>
    <view class="yl-field">
      <view class="yl-field__label">
        关系 <text class="req">*</text>
      </view>
      <view class="yl-chips">
        <view
          v-for="r in ['子女', '配偶', '兄弟姐妹', '其他亲属']" :key="r" class="yl-chip"
          :class="{ 'is-on': member.rel === r }" @click="member.rel = r"
        >
          {{ r }}
        </view>
      </view>
    </view>
    <view class="yl-field">
      <view class="yl-field__label">
        手机号 <text class="req">*</text>
      </view>
      <input v-model="member.phone" class="yl-input" placeholder="用于接收告警与服务通知" :maxlength="11">
    </view>

    <view class="yl-sheet__dsec">
      授权范围
    </view>
    <view class="yl-checks">
      <view class="yl-check is-ok">
        <text class="yl-check__mark">✓</text>
        <text class="yl-check__text">查看服务进度与到场证明</text>
        <text class="yl-check__st">默认</text>
      </view>
      <view class="yl-check is-ok">
        <text class="yl-check__mark">✓</text>
        <text class="yl-check__text">接收告警通知</text>
        <text class="yl-check__st">默认</text>
      </view>
    </view>
    <view class="yl-chips yl-mt12">
      <view
        v-for="a in MEMBER_AUTH" :key="a" class="yl-chip"
        :class="{ 'is-on': memberAuth.includes(a) }" @click="toggleMemberAuth(a)"
      >
        {{ a }}
      </view>
    </view>
    <YlNote type="warn" text="代办类授权需老人本人确认，未确认前仅可查看。" />

    <template #footer>
      <view class="yl-btn yl-btn--ghost" @click="addVisible = false">
        取消
      </view>
      <view class="yl-btn yl-btn--primary" @click="submitMember">
        发送邀请
      </view>
    </template>
  </YlSheet>

  <!-- 住址变更申请 -->
  <YlSheet v-model="addressVisible" title="住址变更申请" sub="提交后由所属网格员上门核实，生效前仍按原地址派单">
    <view class="yl-kv">
      <text class="yl-kv__k">当前地址</text>
      <text class="yl-kv__v">{{ careElder.addr }}</text>
    </view>
    <view class="yl-field yl-mt12">
      <view class="yl-field__label">
        新地址 <text class="req">*</text>
      </view>
      <textarea v-model="addrForm.addr" class="yl-input yl-input--area" placeholder="精确到楼栋、单元、门牌" />
    </view>
    <view class="yl-grid2">
      <view class="yl-field">
        <view class="yl-field__label">
          所属街道
        </view>
        <view class="yl-chips">
          <view
            v-for="s in STREETS" :key="s" class="yl-chip"
            :class="{ 'is-on': addrForm.street === s }"
            @click="addrForm.street = s; addrForm.community = COMMUNITIES[s]![0]!"
          >
            {{ s }}
          </view>
        </view>
      </view>
      <view class="yl-field">
        <view class="yl-field__label">
          所属社区
        </view>
        <view class="yl-chips">
          <view
            v-for="c in COMMUNITIES[addrForm.street] ?? []" :key="c" class="yl-chip"
            :class="{ 'is-on': addrForm.community === c }" @click="addrForm.community = c"
          >
            {{ c }}
          </view>
        </view>
      </view>
    </view>

    <view class="yl-sheet__dsec">
      证明材料
    </view>
    <view class="yl-photos">
      <view class="yl-photo is-filled">
        <text class="yl-photo__ic">🖼</text>门牌照
      </view>
      <view class="yl-photo">
        <text class="yl-photo__ic">＋</text>上传
      </view>
      <view class="yl-photo">
        <text class="yl-photo__ic">＋</text>上传
      </view>
    </view>
    <YlNote type="info" text="跨街道变更会触发服务范围与补贴归属重新校验，审核期间不影响已有订单。" />

    <template #footer>
      <view class="yl-btn yl-btn--ghost" @click="addressVisible = false">
        取消
      </view>
      <view class="yl-btn yl-btn--primary" @click="submitAddress">
        提交申请
      </view>
    </template>
  </YlSheet>

  <!-- 长者模式授权 -->
  <YlSheet
    v-model="authorizeVisible"
    :title="mobile.familyMode ? '关闭长者模式？' : '开启长者模式'"
    :sub="mobile.familyMode ? '关闭后您将无法代老人下单与支付，已有的服务不受影响' : '需老人端确认授权，授权内容与额度一并可见'"
  >
    <view v-if="mobile.familyMode">
      <YlNote type="warn" text="关闭后您将无法代老人下单与支付，已有的服务不受影响。" />
      <view class="yl-sheet__dsec">
        关闭后保留
      </view>
      <view class="yl-checks">
        <view class="yl-check is-ok">
          <text class="yl-check__mark">✓</text>
          <text class="yl-check__text">查看服务进度与到场证明</text>
          <text class="yl-check__st">保留</text>
        </view>
        <view class="yl-check is-no">
          <text class="yl-check__mark">✕</text>
          <text class="yl-check__text">代为下单、代为支付</text>
          <text class="yl-check__st">解除</text>
        </view>
      </view>
    </view>

    <view v-else>
      <YlNote type="info" text="为避免家属在不知情状态下代为决策，授权需由老人本人确认（或由网格员上门见证）。" />
      <view class="yl-sheet__dsec">
        授权内容
      </view>
      <view class="yl-checks">
        <view v-for="a in AUTH_ITEMS" :key="a.key" class="yl-check is-ok">
          <text class="yl-check__mark">✓</text>
          <text class="yl-check__text">{{ a.key }}</text>
          <text class="yl-check__st">允许</text>
        </view>
      </view>

      <view class="yl-sheet__dsec">
        月度额度
      </view>
      <view class="yl-chips">
        <view
          v-for="q in QUOTAS" :key="q" class="yl-chip"
          :class="{ 'is-on': quotaDraft === q }" @click="quotaDraft = q"
        >
          ¥{{ q }}
        </view>
      </view>

      <view class="yl-sheet__dsec">
        授权有效期
      </view>
      <view class="yl-chips">
        <view class="yl-chip is-on">
          1 年（默认）
        </view>
        <view class="yl-chip">
          6 个月
        </view>
        <view class="yl-chip">
          长期，可随时撤销
        </view>
      </view>
    </view>

    <template #footer>
      <view class="yl-btn yl-btn--ghost" @click="closeAuthorize">
        取消
      </view>
      <view v-if="mobile.familyMode" class="yl-btn yl-btn--danger" @click="disableFamilyMode">
        确认关闭
      </view>
      <view v-else class="yl-btn yl-btn--primary" @click="confirmAuthorize">
        发送授权请求
      </view>
    </template>
  </YlSheet>

  <!-- 代办额度 -->
  <YlSheet v-model="quotaVisible" title="代办额度设置" sub="额度上限是「不知情代决策」的防线">
    <view class="yl-field">
      <view class="yl-field__label">
        月度额度上限
      </view>
      <view class="yl-chips">
        <view
          v-for="q in QUOTAS" :key="q" class="yl-chip"
          :class="{ 'is-on': quotaDraft === q }" @click="quotaDraft = q"
        >
          ¥{{ q }}
        </view>
      </view>
      <view class="yl-field__hint">
        本月已使用 ¥{{ quotaUsed.toFixed(2) }}
      </view>
    </view>
    <YlNote type="neutral" text="额度调整将通知老人本人；达到上限后系统自动拦截代办支付。" />

    <view class="yl-sheet__dsec">
      当前使用
    </view>
    <view class="yl-progress">
      <text class="yl-progress__bar" :style="{ width: `${quotaPct}%` }" />
    </view>
    <view class="yl-row yl-row--between">
      <text class="yl-faint">¥{{ quotaUsed.toFixed(2) }}</text>
      <text class="yl-faint">¥{{ mobile.quota }}</text>
    </view>
    <view class="yl-faint yl-mt8">
      待付账单：{{ careUnpaid.count ? `${careUnpaid.count} 张 · ${money(careUnpaid.self)}` : '无' }}
    </view>

    <template #footer>
      <view class="yl-btn yl-btn--ghost" @click="quotaVisible = false">
        取消
      </view>
      <view class="yl-btn yl-btn--primary" @click="saveQuota">
        保存
      </view>
    </template>
  </YlSheet>
</template>
