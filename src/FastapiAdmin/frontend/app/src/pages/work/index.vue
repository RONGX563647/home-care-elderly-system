<script setup lang="ts">
/**
 * 第二个 tab 页（按角色渲染）
 * - 老人端：我的工单（全部 / 进行中 / 已完成）
 * - 家属端：家人与住址（照护对象、家庭成员、住址门牌）
 * - 护理员端：扫码（点击即打开扫码签到弹层，页面本身给出入口说明）
 *
 * 对应 FR-07 / FR-08 / FR-11。
 */
import type { Order } from '@/ylms/seed'
import {
  abilityText,
  currentElder,
  familyElder,
  itemOf,
  mobile,
  money,
  openBooking,
  ordersOfElder,
  planText,
  providerOf,
  ui,
} from '@/ylms'
import { FAMILY_MEMBERS } from '@/ylms/demo'
import { useYlmsScan } from '@/ylms/useYlmsScan'
import { useYlmsNavTitle } from '@/ylms/useYlmsNavTitle'

definePage({
  name: 'work',
  layout: 'tabbar',
  style: { navigationBarTitleText: '工单' },
})

const role = computed(() => mobile.role)
const isElder = computed(() => role.value === 'elder')
const isFamily = computed(() => role.value === 'family')

useYlmsNavTitle(() => (isElder.value ? '我的工单' : isFamily.value ? '家人与住址' : '扫码签到'))

const { openScan } = useYlmsScan()

/* ---------------- 老人端：工单列表 ---------------- */

type OrderFilter = 'all' | 'doing' | 'done'

const filter = ref<OrderFilter>('all')

const FILTERS: { key: OrderFilter, label: string }[] = [
  { key: 'all', label: '全部' },
  { key: 'doing', label: '进行中' },
  { key: 'done', label: '已完成' },
]

const elder = computed(() => currentElder())

const allOrders = computed(() => [...ordersOfElder(elder.value.id)].reverse())

const doingCount = computed(() =>
  allOrders.value.filter(o => !['已完成', '已结算', '已取消'].includes(o.status)).length,
)

const filteredOrders = computed<Order[]>(() => {
  if (filter.value === 'doing')
    return allOrders.value.filter(o => !['已完成', '已结算', '已取消'].includes(o.status))
  if (filter.value === 'done')
    return allOrders.value.filter(o => ['已完成', '已结算'].includes(o.status))
  return allOrders.value
})

function statusTone(status: string) {
  if (status === '已超时')
    return 'danger'
  if (status === '服务中' || status === '已完成')
    return 'success'
  if (status === '已结算' || status === '已取消')
    return 'info'
  return 'primary'
}

function providerText(order: Order) {
  return order.provider ? providerOf(order.provider)?.name ?? '—' : '待派单'
}

/* ---------------- 家属端：家人 ---------------- */

const careElder = computed(() => familyElder())
</script>

<template>
  <view class="page-wraper tabbar-wraper yl-screen" :class="{ 'yl-big': isElder && mobile.bigMode }">
    <!-- ================= 老人端：工单 ================= -->
    <view v-if="isElder" class="yl-page yl-page--elder">
      <view class="yl-head">
        <view class="min-w-0 flex-1">
          <view class="yl-hi" style="font-size: 20px">
            我的工单
          </view>
          <view class="yl-sub">
            共 {{ allOrders.length }} 单 · {{ doingCount }} 单进行中
          </view>
        </view>
        <view class="yl-btn yl-btn--soft yl-btn--sm" @click="openBooking('IT-003', 'elder')">
          预约服务
        </view>
      </view>

      <view class="yl-chips yl-mb12">
        <view
          v-for="f in FILTERS" :key="f.key" class="yl-chip"
          :class="{ 'is-on': filter === f.key }" @click="filter = f.key"
        >
          {{ f.label }}
        </view>
      </view>

      <view v-if="filteredOrders.length" class="yl-list">
        <view v-for="o in filteredOrders" :key="o.id" class="yl-item">
          <view class="yl-item__t">
            <text>{{ itemOf(o.itemId)?.name }}</text>
            <YlPill :text="o.status" :tone="statusTone(o.status)" />
          </view>
          <view class="yl-item__s">
            {{ planText(o) }} · {{ o.caregiver || '待分配护理员' }}<br>
            {{ providerText(o) }} · 编号 {{ o.id.slice(-8) }}
          </view>
          <view class="yl-item__foot">
            <text class="yl-faint">
              {{ o.pay === '已付' ? `已支付 ${money(o.self)}` : `待支付 ${money(o.self)}` }}
            </text>
            <view class="yl-row">
              <view
                v-if="o.status === '已完成' && !o.rate" class="yl-btn yl-btn--sm"
                @click="ui.rateId = o.id"
              >
                评价
              </view>
              <view v-else-if="o.status === '已完成' && o.rate" class="yl-faint">
                已评价 {{ o.rate }} 星
              </view>
              <view class="yl-btn yl-btn--sm yl-btn--soft" @click="ui.orderDetailId = o.id">
                详情
              </view>
            </view>
          </view>
        </view>
      </view>
      <view v-else class="yl-empty">
        暂无{{ FILTERS.find(f => f.key === filter)?.label }}工单
      </view>
    </view>

    <!-- ================= 家属端：家人与住址 ================= -->
    <view v-else-if="isFamily" class="yl-page yl-page--family">
      <view class="yl-head">
        <view class="min-w-0 flex-1">
          <view class="yl-hi" style="font-size: 20px">
            家人与住址
          </view>
        </view>
        <text class="yl-sec__link is-primary" @click="ui.switchElder = true">
          切换
        </text>
      </view>

      <view class="yl-fm-elder">
        <view class="yl-avatar">
          {{ careElder.name.slice(0, 1) }}
        </view>
        <view class="min-w-0 flex-1">
          <view class="yl-item__t mb-0">
            <text>{{ careElder.name }}（母亲）· {{ careElder.age }} 岁</text>
          </view>
          <view class="yl-faint mt-1">
            {{ careElder.street }} {{ careElder.community }} · {{ careElder.living }}
          </view>
        </view>
        <YlPill :text="abilityText(careElder.ability)" tone="warning" />
      </view>

      <!-- 家庭成员 -->
      <view class="yl-sec">
        <text class="yl-sec__title">家庭成员</text>
        <text class="yl-sec__link is-primary" @click="ui.addMember = true">
          添加 ›
        </text>
      </view>
      <view class="yl-list">
        <view v-for="(m, i) in FAMILY_MEMBERS" :key="i" class="yl-item">
          <view class="yl-item__t">
            <text>{{ m.name }}（{{ m.rel }}）</text>
            <YlPill :text="m.tag" :tone="m.tone" />
          </view>
          <view class="yl-item__s">
            {{ m.phone }} · {{ m.desc }}
          </view>
        </view>
      </view>

      <!-- 住址与门牌 -->
      <view class="yl-sec">
        <text class="yl-sec__title">住址与门牌</text>
        <text class="yl-sec__link is-primary" @click="ui.address = true">
          修改申请 ›
        </text>
      </view>
      <view class="yl-card">
        <view class="yl-kv">
          <text class="yl-kv__k">服务地址</text>
          <text class="yl-kv__v">{{ careElder.addr }}</text>
        </view>
        <view class="yl-kv">
          <text class="yl-kv__k">所属网格</text>
          <text class="yl-kv__v">{{ careElder.street }} {{ careElder.community }} · 第 3 网格</text>
        </view>
        <view class="yl-kv">
          <text class="yl-kv__k">门禁方式</text>
          <text class="yl-kv__v">单元门密码 · 已授权护理员临时开门</text>
        </view>
        <view class="yl-kv">
          <text class="yl-kv__k">服务范围</text>
          <text class="yl-kv__v">3 公里圈内 · 8 家服务商可派</text>
        </view>
      </view>
      <YlNote type="info" text="地址变更需网格员上门核实后生效，避免派单到错误地址。" />

      <view class="yl-btn yl-btn--primary yl-btn--block yl-mt16" @click="openBooking('IT-003', 'family')">
        为母亲预约服务
      </view>
    </view>

    <!-- ================= 护理员端：扫码入口 ================= -->
    <view v-else class="yl-page yl-page--worker">
      <view class="yl-wk-head">
        <view class="yl-wk-head__h">
          扫码签到
        </view>
        <view class="yl-wk-head__p">
          扫码 + 定位双校验，生成不可补造的到岗证据
        </view>
      </view>

      <view class="yl-card yl-mb14">
        <view class="yl-scan-box" @click="openScan">
          <view class="yl-scan-frame">
            <view class="yl-scan-frame__i" />
            <view class="yl-scan-line" />
          </view>
          <text class="yl-scan-cap">
            将门牌二维码置于取景框内
          </text>
        </view>
        <view class="yl-btn yl-btn--primary yl-btn--block yl-mt12" @click="openScan">
          开始扫码
        </view>
      </view>

      <view class="yl-list">
        <view class="yl-item">
          <view class="yl-item__t">
            <text>工单校验</text>
            <YlPill text="自动" tone="info" />
          </view>
          <view class="yl-item__s">
            扫码后自动校验工单号、服务时段与门牌是否匹配
          </view>
        </view>
        <view class="yl-item">
          <view class="yl-item__t">
            <text>定位校验</text>
            <YlPill text="≤100 米" tone="primary" />
          </view>
          <view class="yl-item__s">
            偏差超 100 米需填写异常签到说明，由调度员复核
          </view>
        </view>
        <view class="yl-item">
          <view class="yl-item__t">
            <text>时间校验</text>
            <YlPill text="准时" tone="success" />
          </view>
          <view class="yl-item__s">
            签到时间与计划时间偏差超 15 分钟将触发回访核查
          </view>
        </view>
      </view>
    </view>
  </view>
</template>
