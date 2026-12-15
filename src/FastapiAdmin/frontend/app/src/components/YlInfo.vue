<script setup lang="ts">
/**
 * 通用信息弹层（档案 / 设备 / 联系人 / 隐私 / 评估 / 帮助 / 证书 / 结算 / 排班 …）
 *
 * 这些页面只读、无业务状态，按 ui.infoKey 渲染不同内容；
 * 统一入口可避免为每条说明单独建组件。
 */
import { currentElder, familyElder, mobile, ui } from '@/ylms'
import {
  ASSESS_ADL,
  CONTACTS,
  EQUIPMENTS,
  WORKER_CERTS,
  WORKER_SCHEDULE,
} from '@/ylms/demo'

const toast = useToast()

const visible = computed({
  get: () => Boolean(ui.infoKey),
  set: (v: boolean) => {
    if (!v)
      ui.infoKey = ''
  },
})

const key = computed(() => ui.infoKey)
const isFamily = computed(() => mobile.role === 'family')
const elder = computed(() => (isFamily.value ? familyElder() : currentElder()))

const TITLES: Record<string, { title: string, sub: string }> = {
  profile: { title: '我的档案', sub: '一数一源，非必要不重复采集' },
  devices: { title: '设备管理', sub: 'MQTT 网关接入，心跳超时自动离线预警' },
  contacts: { title: '紧急联系人', sub: '紧急联系人与监护关系分离设置' },
  privacy: { title: '隐私与授权', sub: '最小必要采集 · 单独同意 · 限期留存' },
  assess: { title: '能力评估记录', sub: 'ADL 六项 + IADL 量表，持证评估员上门完成' },
  help: { title: '帮助与教学', sub: '电话下单 / 子女代办 图文指引' },
  call: { title: '电话下单', sub: '不会使用智能手机也可获得服务' },
  'family-contacts': { title: '紧急联系人（代为设置）', sub: '可新增邻居、社区值班等非亲属联系人' },
  'family-assess': { title: '能力评估记录', sub: '仅展示与服务相关的结论，原始量表需老人授权' },
  'family-device': { title: '设备状态', sub: '离线与异常体征自动预警' },
  'family-visit': { title: '服务记录', sub: '每条记录含签到时间、定位与照片' },
  auth: { title: '授权管理', sub: '可逐项撤销，撤销后立即生效' },
  record: { title: '代办记录', sub: '近 30 天代下单与代付明细' },
  notify: { title: '通知设置', sub: '告警电话 + 微信推送' },
  cert: { title: '我的证书', sub: '证书到期前 60 天系统提醒' },
  settle: { title: '结算记录', sub: '结算周期：每月 10 日' },
  schedule: { title: '排班与请假', sub: '本周 5 天 · 周三休息' },
  'subsidy-ledger': { title: '补贴台账说明', sub: '按人、月、类型归档' },
}

const meta = computed(() => TITLES[key.value] ?? { title: '详情', sub: '' })

const RECORD_ROWS = [
  { d: '12-14', t: '助洁服务 · 王阿姨', s: '服务中，13:58 签到 · 定位偏差 12m', st: '进行中' },
  { d: '12-13', t: '关怀探访 · 孙师傅', s: '10:02 签到，11:05 签退，服务 63 分钟 · 照片 2 张', st: '已完成' },
  { d: '12-11', t: '助餐 · 赵阿姨', s: '11:30 签到，12:15 签退 · 照片 1 张', st: '已完成' },
]

const HELP_ITEMS = [
  { t: '如何电话下单？', s: '拨打 021-6xxx 8800，报出身份证号后 4 位即可。坐席将为您代录工单，并电话回读确认。' },
  { t: '子女如何帮我代办？', s: '在「我的-家属代办」中授权，家属即可在其手机上下单、付费，权限可随时撤销。' },
  { t: '上门服务怎么确认？', s: '护理员上门后会扫码签到，您的手机会收到「已到场」提醒；服务完成后可查看照片与时长。' },
  { t: '紧急情况怎么办？', s: '按红色的 SOS 按钮，或直接拨 120。系统会同时通知家属、网格员与社区值班。' },
]

const AUTH_LIST = ['代办下单', '代为支付', '查看服务进度', '接收告警通知']

const RECORD_LIST = [
  { t: '代下单 · 助洁', s: '12-14 09:12 · 由王小军为母亲预约 · 待派单', amount: '¥24.00' },
  { t: '代付 · 压疮护理', s: '12-13 · 账单 BL20261213000018 · 已支付', amount: '¥15.00' },
]

const SETTLE_ROWS = [
  { k: '工单服务费', v: '¥4,820.00', tone: '' },
  { k: '质量扣款', v: '-¥120.00', tone: 'danger' },
  { k: '奖励（全勤）', v: '+¥180.00', tone: 'green' },
]

function close() {
  ui.infoKey = ''
}

function callService() {
  toast.success('正在拨号…')
  close()
}

function addContact() {
  toast.success('已新增一位紧急联系人')
}

function addFamilyContact() {
  toast.success('联系人已添加，已同步至老人端')
}

function selfCheck() {
  toast.success('设备自检中…')
}

function testSos() {
  close()
  setTimeout(() => {
    ui.sos = true
  }, 120)
}

function saveContacts() {
  toast.success('联系人设置已保存')
  close()
}

function applyCopy() {
  toast.success('已生成个人信息副本，将发送至预留手机号')
}

function requestReview() {
  toast.success('已提交复评预约申请')
  close()
}

function repair() {
  toast.success('已申请更换门磁电池')
  close()
}

function revokeAuth(item: string) {
  toast.success(`已撤销：${item}`)
}

function revokeAll() {
  mobile.familyMode = false
  close()
  toast.success('已解除全部代办授权')
}

function saveNotify() {
  toast.success('通知设置已保存')
  close()
}

function requestLeave() {
  toast.success('请假申请已提交至服务商')
  close()
}
</script>

<template>
  <YlSheet v-model="visible" :title="meta.title" :sub="meta.sub">
    <!-- 老人：我的档案 -->
    <template v-if="key === 'profile'">
      <view class="yl-profile">
        <view class="yl-avatar yl-avatar--warm">
          {{ elder.name.slice(0, 1) }}
        </view>
        <view class="min-w-0 flex-1">
          <view class="yl-item__t mb-0">
            <text>{{ elder.name }}</text>
          </view>
          <view class="yl-faint mt-1">
            {{ elder.id }}
          </view>
        </view>
        <YlPill :text="['自理', '轻度失能', '中度失能', '重度失能'][elder.ability] ?? '未评估'" tone="warning" />
      </view>
      <view class="yl-kv">
        <text class="yl-kv__k">性别 / 年龄</text>
        <text class="yl-kv__v">{{ elder.gender === 'F' ? '女' : '男' }} · {{ elder.age }} 岁</text>
      </view>
      <view class="yl-kv">
        <text class="yl-kv__k">居住方式</text>
        <text class="yl-kv__v">{{ elder.living }}</text>
      </view>
      <view class="yl-kv">
        <text class="yl-kv__k">主要供养者</text>
        <text class="yl-kv__v">{{ elder.supporter }}</text>
      </view>
      <view class="yl-kv">
        <text class="yl-kv__k">所在社区</text>
        <text class="yl-kv__v">{{ elder.street }} {{ elder.community }}</text>
      </view>
      <view class="yl-kv">
        <text class="yl-kv__k">住址</text>
        <text class="yl-kv__v">{{ elder.addr }}</text>
      </view>
      <view class="yl-kv">
        <text class="yl-kv__k">身份证号</text>
        <text class="yl-kv__v">3101**********5521</text>
      </view>
      <view class="yl-kv">
        <text class="yl-kv__k">补贴类型</text>
        <text class="yl-kv__v">{{ elder.subsidy }} ¥{{ elder.subsidyAmt }}/月</text>
      </view>
      <view class="yl-kv">
        <text class="yl-kv__k">主监护人</text>
        <text class="yl-kv__v">{{ elder.family }}</text>
      </view>
      <YlNote type="neutral" text="身份证号与健康信息加密存储，界面脱敏显示；修改需网格员上门核实。" />
    </template>

    <!-- 老人：设备管理 -->
    <template v-else-if="key === 'devices'">
      <view class="yl-checks">
        <view
          v-for="(d, i) in EQUIPMENTS" :key="i" class="yl-check"
          :class="d.online ? 'is-ok' : 'is-no'"
        >
          <text class="yl-check__mark">●</text>
          <text class="yl-check__text">{{ d.name }}　{{ d.desc }}</text>
          <text class="yl-check__st">{{ d.extra }}</text>
        </view>
      </view>
      <YlNote type="warn" text="设备离线超过 12 小时将生成「设备离线」告警并转派网格员核实。" />
    </template>

    <!-- 老人：紧急联系人 -->
    <template v-else-if="key === 'contacts'">
      <YlNote type="info" text="谢桂华（2009）指出赡养强度取决于居住安排而非子女数量；独居老人即使有子女，也可能需要把邻居或社区纳入联络链。" />
      <view class="yl-checks yl-mt12">
        <view v-for="c in CONTACTS" :key="c.order" class="yl-check is-ok">
          <text class="yl-check__mark">{{ c.order }}</text>
          <text class="yl-check__text">{{ c.name }}　{{ c.phone }}</text>
          <text class="yl-check__st">{{ c.st }}</text>
        </view>
      </view>
      <view class="yl-sheet__dsec">
        调整顺序
      </view>
      <view class="yl-chips">
        <view class="yl-chip is-on">
          家属 → 网格员 → 邻居
        </view>
        <view class="yl-chip">
          网格员 → 家属 → 邻居
        </view>
      </view>
      <view class="yl-field__hint">
        告警同时通知，顺序仅用于拨号优先级
      </view>
    </template>

    <!-- 老人：隐私与授权 -->
    <template v-else-if="key === 'privacy'">
      <view class="yl-checks">
        <view class="yl-check is-ok">
          <text class="yl-check__mark">✓</text>
          <text class="yl-check__text">健康与能力评估信息（用于服务匹配）</text>
          <text class="yl-check__st">有效期 1 年</text>
        </view>
        <view class="yl-check is-ok">
          <text class="yl-check__mark">✓</text>
          <text class="yl-check__text">服务期间位置信息（仅签到签退两点留存）</text>
          <text class="yl-check__st">工单后 3 年</text>
        </view>
        <view class="yl-check">
          <text class="yl-check__mark">○</text>
          <text class="yl-check__text">家属查看完整健康档案</text>
          <text class="yl-check__st">部分可见</text>
        </view>
        <view class="yl-check is-no">
          <text class="yl-check__mark">✕</text>
          <text class="yl-check__text">向第三方服务商共享用药记录</text>
          <text class="yl-check__st">不允许</text>
        </view>
      </view>
      <YlNote type="neutral" text="位置数据仅在工单有效期内可见，结算后仅保留签到与签退两个时点的坐标用于举证。" />
      <view class="yl-btn yl-btn--block yl-mt12" @click="applyCopy">
        申请个人信息副本
      </view>
    </template>

    <!-- 老人：评估记录 -->
    <template v-else-if="key === 'assess'">
      <view class="yl-fee" style="margin-top: 0">
        <view class="yl-fee__line">
          <text>评估日期</text><text>2026-06-18</text>
        </view>
        <view class="yl-fee__line">
          <text>评估员</text><text>持证评估员 王静</text>
        </view>
        <view class="yl-fee__line is-big">
          <text>能力等级</text><text>中度失能</text>
        </view>
      </view>
      <view class="yl-sheet__dsec">
        ADL 六项得分
      </view>
      <view class="yl-checks">
        <view v-for="a in ASSESS_ADL" :key="a.name" class="yl-check">
          <text class="yl-check__k">{{ a.name }}</text>
          <text class="yl-check__text">{{ a.level }}</text>
          <text class="yl-check__st">3/4</text>
        </view>
      </view>
      <YlNote type="warn" text="下次复评到期日 2026-12-18，系统将在到期前 30 天生成待办。" />
    </template>

    <!-- 老人 / 家属 / 护理员：帮助 -->
    <template v-else-if="key === 'help'">
      <view class="yl-list">
        <view v-for="(h, i) in HELP_ITEMS" :key="i" class="yl-item">
          <view class="yl-item__t">
            {{ h.t }}
          </view>
          <view class="yl-item__s">
            {{ h.s }}
          </view>
        </view>
      </view>
    </template>

    <!-- 电话下单 -->
    <template v-else-if="key === 'call'">
      <view class="py-3 text-center">
        <view class="yl-ok-mark" style="background: var(--yl-blue-soft); color: var(--yl-blue)">
          📞
        </view>
        <view class="yl-item__t yl-mt12" style="justify-content: center; font-size: 19px">
          021-6xxx 8800
        </view>
        <view class="yl-faint mt-1">
          服务站坐席 7:00—21:00 · 紧急热线 24 小时
        </view>
      </view>
      <YlNote type="neutral" text="坐席受理时录入的信息将与电话录音绑定留痕，工单号会以短信发送给您。" />
    </template>

    <!-- 家属：紧急联系人 -->
    <template v-else-if="key === 'family-contacts'">
      <view class="yl-checks">
        <view class="yl-check is-ok">
          <text class="yl-check__mark">1</text>
          <text class="yl-check__text">王小军（本人）　139****8812</text>
          <text class="yl-check__st">主联系人</text>
        </view>
        <view v-for="c in CONTACTS.slice(1)" :key="c.order" class="yl-check is-ok">
          <text class="yl-check__mark">{{ c.order }}</text>
          <text class="yl-check__text">{{ c.name }}　{{ c.phone }}</text>
          <text class="yl-check__st">{{ c.st }}</text>
        </view>
      </view>
      <view class="yl-sheet__dsec">
        新增联系人
      </view>
      <view class="yl-grid2">
        <view class="yl-field">
          <view class="yl-field__label">
            姓名
          </view>
          <input class="yl-input" placeholder="如：社区值班">
        </view>
        <view class="yl-field">
          <view class="yl-field__label">
            电话
          </view>
          <input class="yl-input" placeholder="手机号或座机">
        </view>
      </view>
      <YlNote type="neutral" text="告警时系统会同时通知全部联系人；顺序仅用于拨号优先级。" />
    </template>

    <!-- 家属：能力评估 -->
    <template v-else-if="key === 'family-assess'">
      <view class="yl-fee" style="margin-top: 0">
        <view class="yl-fee__line">
          <text>最近评估</text><text>2026-06-18</text>
        </view>
        <view class="yl-fee__line">
          <text>评估员</text><text>王静（持证）</text>
        </view>
        <view class="yl-fee__line is-big">
          <text>能力等级</text><text>中度失能</text>
        </view>
      </view>
      <view class="yl-sheet__dsec">
        服务包配置（按等级自动生成）
      </view>
      <view class="yl-checks">
        <view class="yl-check is-ok">
          <text class="yl-check__mark">✓</text>
          <text class="yl-check__text">助洁 2 次 / 月 · 补贴 60%</text>
          <text class="yl-check__st">已启用</text>
        </view>
        <view class="yl-check is-ok">
          <text class="yl-check__mark">✓</text>
          <text class="yl-check__text">助浴 1 次 / 月 · 补贴 80%</text>
          <text class="yl-check__st">已启用</text>
        </view>
        <view class="yl-check is-ok">
          <text class="yl-check__mark">✓</text>
          <text class="yl-check__text">关怀探访 1 次 / 周 · 全额补贴</text>
          <text class="yl-check__st">已启用</text>
        </view>
      </view>
      <YlNote type="warn" text="下次复评 2026-12-18，可提前预约评估员上门。" />
    </template>

    <!-- 家属：设备状态 -->
    <template v-else-if="key === 'family-device'">
      <view class="yl-checks">
        <view
          v-for="(d, i) in EQUIPMENTS" :key="i" class="yl-check"
          :class="d.online ? 'is-ok' : 'is-no'"
        >
          <text class="yl-check__mark">●</text>
          <text class="yl-check__text">{{ d.name }}　{{ d.desc }}</text>
          <text class="yl-check__st">{{ d.online ? '正常' : '已转派网格员' }}</text>
        </view>
      </view>
      <YlNote type="warn" text="13:58 触发了一次 SOS，处置进展：调度员已接听、网格员已上门。" />
    </template>

    <!-- 家属：服务记录 -->
    <template v-else-if="key === 'family-visit'">
      <view class="yl-list">
        <view v-for="(r, i) in RECORD_ROWS" :key="i" class="yl-item">
          <view class="yl-item__t">
            <text>{{ r.t }}</text>
            <YlPill :text="r.st" :tone="r.st === '已完成' ? 'success' : 'primary'" />
          </view>
          <view class="yl-item__s">
            {{ r.d }} · {{ r.s }}
          </view>
        </view>
      </view>
    </template>

    <!-- 家属：授权管理 -->
    <template v-else-if="key === 'auth'">
      <view class="yl-checks">
        <view v-for="a in AUTH_LIST" :key="a" class="yl-check is-ok">
          <text class="yl-check__mark">✓</text>
          <text class="yl-check__text">{{ a }}</text>
          <text class="yl-check__st" style="color: var(--yl-red)" @click="revokeAuth(a)">
            撤销
          </text>
        </view>
      </view>
      <YlNote type="neutral" text="授权由老人端发起并可随时撤回；系统留存授权与撤回记录。" />
    </template>

    <!-- 家属：代办记录 -->
    <template v-else-if="key === 'record'">
      <view class="yl-list">
        <view v-for="(r, i) in RECORD_LIST" :key="i" class="yl-item">
          <view class="yl-item__t">
            <text>{{ r.t }}</text>
            <text class="yl-strong">{{ r.amount }}</text>
          </view>
          <view class="yl-item__s">
            {{ r.s }}
          </view>
        </view>
      </view>
      <YlNote type="info" text="代办记录与授权范围、月度额度一并留痕，可按月导出。" />
    </template>

    <!-- 家属：通知设置 -->
    <template v-else-if="key === 'notify'">
      <view class="yl-list">
        <view class="yl-item yl-row yl-row--between">
          <view class="yl-grow">
            <view class="yl-item__t mb-0">
              告警电话
            </view>
            <view class="yl-faint">
              告警 30 秒未响应时自动外呼
            </view>
          </view>
          <wd-switch :model-value="true" size="22px" />
        </view>
        <view class="yl-item yl-row yl-row--between">
          <view class="yl-grow">
            <view class="yl-item__t mb-0">
              微信推送
            </view>
            <view class="yl-faint">
              服务动态、账单与补贴到账
            </view>
          </view>
          <wd-switch :model-value="true" size="22px" />
        </view>
        <view class="yl-item yl-row yl-row--between">
          <view class="yl-grow">
            <view class="yl-item__t mb-0">
              到岗提醒
            </view>
            <view class="yl-faint">
              护理员签到后立即推送
            </view>
          </view>
          <wd-switch :model-value="true" size="22px" />
        </view>
      </view>
    </template>

    <!-- 护理员：证书 -->
    <template v-else-if="key === 'cert'">
      <view class="yl-checks">
        <view v-for="(c, i) in WORKER_CERTS" :key="i" class="yl-check is-ok">
          <text class="yl-check__mark">✓</text>
          <text class="yl-check__text">{{ c.name }}</text>
          <text class="yl-check__st">{{ c.until }}</text>
        </view>
      </view>
      <YlNote type="warn" text="证书到期前 60 天系统提醒，过期将暂停接单。" />
    </template>

    <!-- 护理员：结算 -->
    <template v-else-if="key === 'settle'">
      <view class="yl-fee" style="margin-top: 0">
        <view v-for="r in SETTLE_ROWS" :key="r.k" class="yl-fee__line">
          <text>{{ r.k }}</text>
          <text :class="r.tone === 'green' ? 'is-green' : ''" :style="r.tone === 'danger' ? 'color: var(--yl-red)' : ''">
            {{ r.v }}
          </text>
        </view>
        <view class="yl-fee__line is-big">
          <text>本月应发</text><text>¥4,880.00</text>
        </view>
      </view>
      <view class="yl-kv yl-mt12">
        <text class="yl-kv__k">结算周期</text>
        <text class="yl-kv__v">每月 10 日</text>
      </view>
      <view class="yl-kv">
        <text class="yl-kv__k">发放状态</text>
        <text class="yl-kv__v">已发放</text>
      </view>
      <YlNote type="info" text="质量扣款与奖励明细可在管理端结算页查看，如对金额有异议可发起申诉。" />
    </template>

    <!-- 护理员：排班 -->
    <template v-else-if="key === 'schedule'">
      <view class="yl-list">
        <view
          v-for="s in WORKER_SCHEDULE" :key="s.day" class="yl-item yl-row yl-row--between"
        >
          <view>
            <view class="yl-item__t mb-0">
              {{ s.day }}
            </view>
            <view class="yl-faint">
              {{ s.count }}
            </view>
          </view>
          <YlPill :text="s.st" :tone="s.rest ? 'info' : 'success'" />
        </view>
      </view>
    </template>

    <!-- 补贴台账说明 -->
    <template v-else-if="key === 'subsidy-ledger'">
      <view class="yl-list">
        <view class="yl-item">
          <view class="yl-item__t">
            按人归档
          </view>
          <view class="yl-item__s">
            每位老人独立台账，补贴类型与额度以能力等级和民政政策为准。
          </view>
        </view>
        <view class="yl-item">
          <view class="yl-item__t">
            按月核销
          </view>
          <view class="yl-item__s">
            每次服务账单生成即核销对应补贴，月度封顶后自动转自费。
          </view>
        </view>
        <view class="yl-item">
          <view class="yl-item__t">
            逐笔勾稽
          </view>
          <view class="yl-item__s">
            账单、支付流水与民政拨付单逐笔勾稽，可供审计导出。
          </view>
        </view>
      </view>
    </template>

    <template #footer>
      <!-- 设备 -->
      <template v-if="key === 'devices'">
        <view class="yl-btn" @click="selfCheck">
          设备自检
        </view>
        <view class="yl-btn yl-btn--primary" @click="testSos">
          测试 SOS
        </view>
      </template>
      <!-- 老人：紧急联系人 -->
      <template v-else-if="key === 'contacts'">
        <view class="yl-btn" @click="addContact">
          新增联系人
        </view>
        <view class="yl-btn yl-btn--primary" @click="saveContacts">
          保存
        </view>
      </template>
      <!-- 电话下单 -->
      <template v-else-if="key === 'call'">
        <view class="yl-btn yl-btn--ghost" @click="close">
          取消
        </view>
        <view class="yl-btn yl-btn--primary" @click="callService">
          拨打
        </view>
      </template>
      <!-- 家属：紧急联系人 -->
      <template v-else-if="key === 'family-contacts'">
        <view class="yl-btn yl-btn--ghost" @click="close">
          取消
        </view>
        <view class="yl-btn yl-btn--primary" @click="addFamilyContact">
          添加
        </view>
      </template>
      <!-- 家属：评估 -->
      <template v-else-if="key === 'family-assess'">
        <view class="yl-btn" @click="requestReview">
          预约复评
        </view>
        <view class="yl-btn yl-btn--primary" @click="close">
          关闭
        </view>
      </template>
      <!-- 家属：设备 -->
      <template v-else-if="key === 'family-device'">
        <view class="yl-btn" @click="repair">
          报修
        </view>
        <view class="yl-btn yl-btn--primary" @click="close">
          关闭
        </view>
      </template>
      <!-- 家属：授权 -->
      <template v-else-if="key === 'auth'">
        <view class="yl-btn yl-btn--danger" @click="revokeAll">
          解除全部授权
        </view>
        <view class="yl-btn yl-btn--primary" @click="close">
          完成
        </view>
      </template>
      <!-- 家属：通知 -->
      <template v-else-if="key === 'notify'">
        <view class="yl-btn yl-btn--primary yl-btn--block" @click="saveNotify">
          保存设置
        </view>
      </template>
      <!-- 护理员：排班 -->
      <template v-else-if="key === 'schedule'">
        <view class="yl-btn" @click="requestLeave">
          申请请假
        </view>
        <view class="yl-btn yl-btn--primary" @click="close">
          关闭
        </view>
      </template>
      <template v-else>
        <view class="yl-btn yl-btn--primary yl-btn--block" @click="close">
          关闭
        </view>
      </template>
    </template>
  </YlSheet>
</template>
