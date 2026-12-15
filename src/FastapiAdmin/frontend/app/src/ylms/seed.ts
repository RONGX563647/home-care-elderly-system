/**
 * 居家养老智慧服务管理系统 · 示范数据
 *
 * 数据取自交互原型 `prototype/js/store.js`，作为前后端联调前的界面示范数据；
 * 业务字段与 Excel 需求文档（FR-01 ~ FR-20）中的实体口径保持一致：
 * 老人主档、服务项目目录、服务商、护理员、工单（含状态机轨迹）、告警、结算、投诉、补贴、审计。
 */

export interface Elder {
  id: string;
  name: string;
  gender: "F" | "M";
  age: number;
  birth: string;
  phone: string;
  street: string;
  community: string;
  addr: string;
  living: string;
  supporter: string;
  ability: number;
  subsidy: string;
  subsidyAmt: number;
  family: string;
  familyPhone: string;
  status: string;
  tag: string[];
  device: string;
  lastAssess: string;
  nextAssess: string;
  overdue?: boolean;
}

export interface ServiceItem {
  id: string;
  name: string;
  cat: string;
  price: number;
  dur: number;
  subRate: number;
  cap: number;
  hot?: boolean;
}

export interface Provider {
  id: string;
  name: string;
  credit: number;
  rating: number;
  scope: string;
  staff: number;
  ontime: number;
  complaints: number;
  status: string;
  license: string;
  settled: number;
  quarter: string;
  score: { ontime: number; quality: number; complaint: number; credit: number };
}

export interface Caregiver {
  id: string;
  name: string;
  provider: string;
  cert: string;
  phone: string;
  status: string;
  dist: number;
  rating: number;
  today: number;
  skills: string[];
}

export type OrderStatus =
  | "待派单"
  | "已派单"
  | "已接单"
  | "服务中"
  | "已完成"
  | "已结算"
  | "已取消"
  | "已超时";

export interface OrderTrace {
  name: string;
  time: string;
  desc: string;
  operator?: string;
}

export interface Order {
  id: string;
  elderId: string;
  itemId: string;
  provider: string;
  caregiver: string;
  plan: string;
  status: OrderStatus;
  pay: "已付" | "未付";
  amount: number;
  subsidy: number;
  self: number;
  created: string;
  source: string;
  late?: number;
  addr: string;
  trace: OrderTrace[];
  rate?: number;
  remark?: string;
  /** 预约日期（YYYY-MM-DD），plan 仅保留时段文本 */
  planDate?: string;
  /** 真实签到时间（HH:mm），用于签退时长计算 */
  checkinAt?: string;
  /** 真实签退时间（HH:mm） */
  checkoutAt?: string;
  /** 异常签到（定位偏差超阈值）留痕 */
  detour?: { reason: string; distance: number; text: string };
  /** 评价标签 */
  rateTags?: string[];
  /** 评价文字 */
  rateText?: string;
}

export interface AlertItem {
  id: string;
  elderId: string;
  device: string;
  type: string;
  level: 1 | 2 | 3 | 4;
  time: string;
  elapsed: number;
  status: "待响应" | "已转派" | "已接听" | "处置中" | "已关闭";
  resp: string;
  result: string;
  addr: string;
  trace: [string, string][];
}

export interface Complaint {
  id: string;
  orderId: string;
  elderId: string;
  provider: string;
  type: string;
  content: string;
  time: string;
  level: string;
  status: "处理中" | "已完成" | "已驳回";
  owner: string;
  visit: string;
  reply: string;
}

export interface Subsidy {
  id: string;
  elderId: string;
  type: string;
  month: string;
  amount: number;
  used: number;
  status: string;
  orderId: string;
}

export interface AuditRow {
  time: string;
  user: string;
  role: string;
  action: string;
  target: string;
  ip: string;
  result: string;
}

export interface SettleRow {
  provider: string;
  orders: number;
  subsidy: number;
  self: number;
  status: string;
}

export interface YlmsState {
  today: string;
  now: string;
  elders: Elder[];
  items: ServiceItem[];
  providers: Provider[];
  caregivers: Caregiver[];
  orders: Order[];
  alerts: AlertItem[];
  complaints: Complaint[];
  subsidies: Subsidy[];
  audit: AuditRow[];
  settle: { month: string; providers: SettleRow[] };
  charts: { week: number[]; weeks: string[] };
  ruleVersion: string;
  familyQuota: number;
  familyMode: boolean;
  bigMode: boolean;
}

export const seed: YlmsState = {
  today: "2026-12-14",
  now: "14:12",
  elders: [
    {
      id: "310113000001",
      name: "王秀英",
      gender: "F",
      age: 82,
      birth: "1944-03-12",
      phone: "138****5521",
      street: "清河街道",
      community: "幸福里社区",
      addr: "幸福里 3 号楼 502",
      living: "独居",
      supporter: "子女",
      ability: 2,
      subsidy: "失能护理补贴",
      subsidyAmt: 600,
      family: "王小军（长子）",
      familyPhone: "139****8812",
      status: "在服务",
      tag: ["独居", "重度风险", "家属代办"],
      device: "SOS 按钮 + 手环",
      lastAssess: "2026-06-18",
      nextAssess: "2026-12-18",
    },
    {
      id: "310113000002",
      name: "李国栋",
      gender: "M",
      age: 78,
      birth: "1948-09-02",
      phone: "136****2013",
      street: "锦华街道",
      community: "锦华一社区",
      addr: "锦华苑 6 号楼 301",
      living: "与配偶同住",
      supporter: "配偶",
      ability: 1,
      subsidy: "高龄津贴",
      subsidyAmt: 300,
      family: "李婷（女儿）",
      familyPhone: "137****3390",
      status: "在服务",
      tag: ["空巢", "助餐常客"],
      device: "门磁",
      lastAssess: "2026-08-11",
      nextAssess: "2027-02-11",
    },
    {
      id: "310113000003",
      name: "张淑芬",
      gender: "F",
      age: 86,
      birth: "1940-01-25",
      phone: "135****7746",
      street: "清河街道",
      community: "幸福里社区",
      addr: "幸福里 8 号楼 201",
      living: "子女异地",
      supporter: "子女",
      ability: 3,
      subsidy: "失能护理补贴",
      subsidyAmt: 900,
      family: "张伟（次子）",
      familyPhone: "138****0091",
      status: "在服务",
      tag: ["重度失能", "长期护理"],
      device: "SOS 按钮",
      lastAssess: "2026-05-03",
      nextAssess: "2026-11-03",
      overdue: true,
    },
    {
      id: "310113000004",
      name: "刘万山",
      gender: "M",
      age: 74,
      birth: "1952-11-09",
      phone: "139****1120",
      street: "南苑街道",
      community: "南苑二社区",
      addr: "南苑小区 12 号楼 103",
      living: "与配偶同住",
      supporter: "配偶",
      ability: 0,
      subsidy: "无",
      subsidyAmt: 0,
      family: "刘蕊（女儿）",
      familyPhone: "136****6688",
      status: "在服务",
      tag: ["自理", "社区活动"],
      device: "—",
      lastAssess: "2026-09-20",
      nextAssess: "2027-03-20",
    },
    {
      id: "310113000005",
      name: "陈桂芳",
      gender: "F",
      age: 80,
      birth: "1946-07-30",
      phone: "137****4432",
      street: "清河街道",
      community: "幸福里社区",
      addr: "幸福里 5 号楼 401",
      living: "独居",
      supporter: "社会供养",
      ability: 2,
      subsidy: "政府购买服务",
      subsidyAmt: 480,
      family: "陈明（侄子）",
      familyPhone: "135****2211",
      status: "待评估",
      tag: ["独居", "政府购买"],
      device: "手环",
      lastAssess: "2025-12-15",
      nextAssess: "2026-06-15",
    },
    {
      id: "310113000006",
      name: "黄永福",
      gender: "M",
      age: 69,
      birth: "1957-02-14",
      phone: "150****9021",
      street: "锦华街道",
      community: "锦华三社区",
      addr: "锦华苑 2 号楼 802",
      living: "与子女同住",
      supporter: "子女",
      ability: 0,
      subsidy: "无",
      subsidyAmt: 0,
      family: "黄蕾（女儿）",
      familyPhone: "150****9021",
      status: "在服务",
      tag: ["自理", "志愿互助"],
      device: "—",
      lastAssess: "2026-10-08",
      nextAssess: "2027-04-08",
    },
  ],
  items: [
    { id: "IT-001", name: "助餐（午/晚餐）", cat: "助餐", price: 18, dur: 45, subRate: 0.7, cap: 30, hot: true },
    { id: "IT-002", name: "助浴（上门洗浴）", cat: "助浴", price: 120, dur: 90, subRate: 0.8, cap: 0, hot: true },
    { id: "IT-003", name: "助洁（居家保洁）", cat: "助洁", price: 60, dur: 60, subRate: 0.6, cap: 0, hot: true },
    { id: "IT-004", name: "助医（陪诊就医）", cat: "助医", price: 90, dur: 120, subRate: 0.7, cap: 0, hot: true },
    { id: "IT-005", name: "助行（外出陪同）", cat: "助行", price: 50, dur: 60, subRate: 0.5, cap: 0 },
    { id: "IT-006", name: "助急（紧急上门）", cat: "助急", price: 0, dur: 30, subRate: 1, cap: 0 },
    { id: "IT-007", name: "关怀探访（陪伴聊天）", cat: "关怀", price: 20, dur: 60, subRate: 1, cap: 0 },
    { id: "IT-008", name: "身体清洁护理", cat: "护理", price: 80, dur: 45, subRate: 0.85, cap: 0 },
    { id: "IT-009", name: "压疮护理", cat: "护理", price: 150, dur: 60, subRate: 0.9, cap: 0 },
    { id: "IT-010", name: "康复训练（居家）", cat: "护理", price: 110, dur: 60, subRate: 0.75, cap: 0 },
    { id: "IT-011", name: "社区文娱活动", cat: "文娱", price: 0, dur: 90, subRate: 1, cap: 0 },
    { id: "IT-012", name: "代购代缴", cat: "助行", price: 25, dur: 40, subRate: 0.5, cap: 0 },
  ],
  providers: [
    {
      id: "PV-01",
      name: "康乐家政服务有限公司",
      credit: 92,
      rating: 4.7,
      scope: "助餐、助洁、助浴",
      staff: 86,
      ontime: 0.961,
      complaints: 3,
      status: "正常",
      license: "沪家政2019-0082",
      settled: 286400,
      quarter: "2026Q4",
      score: { ontime: 96, quality: 93, complaint: 90, credit: 92 },
    },
    {
      id: "PV-02",
      name: "安康为老服务中心",
      credit: 88,
      rating: 4.5,
      scope: "助浴、助医、护理",
      staff: 62,
      ontime: 0.943,
      complaints: 5,
      status: "正常",
      license: "沪为老2020-0151",
      settled: 213900,
      quarter: "2026Q4",
      score: { ontime: 94, quality: 89, complaint: 82, credit: 88 },
    },
    {
      id: "PV-03",
      name: "颐康养老服务有限公司",
      credit: 85,
      rating: 4.4,
      scope: "助餐、助医、康复",
      staff: 48,
      ontime: 0.928,
      complaints: 4,
      status: "正常",
      license: "沪养老2021-0233",
      settled: 168200,
      quarter: "2026Q4",
      score: { ontime: 92, quality: 86, complaint: 78, credit: 85 },
    },
    {
      id: "PV-04",
      name: "暖心社区服务社",
      credit: 79,
      rating: 4.1,
      scope: "助洁、关怀、文娱",
      staff: 34,
      ontime: 0.897,
      complaints: 9,
      status: "观察",
      license: "沪社区2022-0107",
      settled: 96400,
      quarter: "2026Q4",
      score: { ontime: 89, quality: 78, complaint: 66, credit: 79 },
    },
    {
      id: "PV-05",
      name: "博爱护理站",
      credit: 90,
      rating: 4.6,
      scope: "护理、助浴",
      staff: 41,
      ontime: 0.952,
      complaints: 2,
      status: "正常",
      license: "沪护理2018-0071",
      settled: 147800,
      quarter: "2026Q4",
      score: { ontime: 95, quality: 91, complaint: 85, credit: 90 },
    },
  ],
  caregivers: [
    { id: "CG-101", name: "王阿姨", provider: "PV-01", cert: "养老护理员四级", phone: "138****2210", status: "在岗", dist: 0.8, rating: 4.9, today: 4, skills: ["助餐", "助洁", "助浴"] },
    { id: "CG-102", name: "李师傅", provider: "PV-01", cert: "养老护理员三级", phone: "139****7712", status: "在岗", dist: 1.4, rating: 4.7, today: 3, skills: ["助洁", "助行"] },
    { id: "CG-103", name: "周护士", provider: "PV-02", cert: "执业护士", phone: "137****3320", status: "在岗", dist: 2.2, rating: 4.8, today: 2, skills: ["助医", "护理"] },
    { id: "CG-104", name: "赵阿姨", provider: "PV-03", cert: "养老护理员四级", phone: "136****8845", status: "在岗", dist: 1.1, rating: 4.6, today: 3, skills: ["助餐", "护理"] },
    { id: "CG-105", name: "孙师傅", provider: "PV-04", cert: "养老护理员五级", phone: "135****9903", status: "在岗", dist: 3, rating: 4.2, today: 1, skills: ["助洁", "关怀"] },
    { id: "CG-106", name: "钱阿姨", provider: "PV-05", cert: "养老护理员三级", phone: "150****1188", status: "休假", dist: 1.9, rating: 4.8, today: 0, skills: ["助浴", "护理"] },
    { id: "CG-107", name: "吴师傅", provider: "PV-02", cert: "康复师", phone: "133****5567", status: "在岗", dist: 2.7, rating: 4.7, today: 2, skills: ["助医", "康复"] },
  ],
  orders: [
    {
      id: "SO20261214000028",
      elderId: "310113000001",
      itemId: "IT-003",
      provider: "PV-01",
      caregiver: "王阿姨",
      plan: "14:00—15:00",
      planDate: "2026-12-14",
      status: "已超时",
      pay: "已付",
      amount: 60,
      subsidy: 36,
      self: 24,
      created: "13:12",
      source: "小程序",
      late: 12,
      addr: "幸福里 3 号楼 502",
      trace: [
        { name: "已下单", time: "13:12", desc: "王秀英通过小程序预约" },
        { name: "已派单", time: "13:20", desc: "调度员张敏派单给康乐家政" },
        { name: "已接单", time: "13:38", desc: "护理员王阿姨接单" },
      ],
    },
    {
      id: "SO20261214000031",
      elderId: "310113000002",
      itemId: "IT-001",
      provider: "PV-01",
      caregiver: "赵阿姨",
      plan: "14:30—15:30",
      planDate: "2026-12-14",
      status: "服务中",
      pay: "已付",
      amount: 18,
      subsidy: 12.6,
      self: 5.4,
      created: "12:40",
      source: "电话",
      addr: "锦华苑 6 号楼 301",
      trace: [
        { name: "已下单", time: "12:40", desc: "电话坐席受理（李婷代订）" },
        { name: "已派单", time: "13:02", desc: "调度员张敏派单" },
        { name: "已接单", time: "13:20", desc: "护理员赵阿姨接单" },
        { name: "服务中", time: "14:28", desc: "扫码签到成功（定位偏差 12m）" },
      ],
    },
    {
      id: "SO20261214000033",
      elderId: "310113000003",
      itemId: "IT-002",
      provider: "PV-02",
      caregiver: "钱阿姨",
      plan: "15:00—16:00",
      planDate: "2026-12-14",
      status: "已派单",
      pay: "未付",
      amount: 120,
      subsidy: 96,
      self: 24,
      created: "13:05",
      source: "家属代办",
      addr: "幸福里 8 号楼 201",
      trace: [
        { name: "已下单", time: "13:05", desc: "家属张伟代办下单" },
        { name: "已派单", time: "13:33", desc: "调度员张敏派单给安康为老" },
      ],
    },
    {
      id: "SO20261214000035",
      elderId: "310113000004",
      itemId: "IT-004",
      provider: "",
      caregiver: "",
      plan: "15:30—16:30",
      planDate: "2026-12-14",
      status: "待派单",
      pay: "未付",
      amount: 90,
      subsidy: 0,
      self: 90,
      created: "13:50",
      source: "小程序",
      addr: "南苑小区 12 号楼 103",
      trace: [{ name: "已下单", time: "13:50", desc: "刘万山通过小程序预约（超时未派 22 分钟）" }],
    },
    {
      id: "SO20261214000036",
      elderId: "310113000005",
      itemId: "IT-001",
      provider: "PV-03",
      caregiver: "赵阿姨",
      plan: "16:00—17:00",
      planDate: "2026-12-14",
      status: "已接单",
      pay: "未付",
      amount: 18,
      subsidy: 18,
      self: 0,
      created: "13:30",
      source: "网格员代录",
      addr: "幸福里 5 号楼 401",
      trace: [
        { name: "已下单", time: "13:30", desc: "网格员周敏代录" },
        { name: "已派单", time: "13:42", desc: "调度员张敏派单" },
        { name: "已接单", time: "14:00", desc: "护理员赵阿姨接单，待上门签到" },
      ],
    },
    {
      id: "SO20261214000037",
      elderId: "310113000006",
      itemId: "IT-003",
      provider: "",
      caregiver: "",
      plan: "16:30—17:30",
      planDate: "2026-12-14",
      status: "待派单",
      pay: "未付",
      amount: 60,
      subsidy: 0,
      self: 60,
      created: "14:02",
      source: "电话",
      addr: "锦华苑 2 号楼 802",
      trace: [{ name: "已下单", time: "14:02", desc: "电话坐席受理" }],
    },
    {
      id: "SO20261213000018",
      elderId: "310113000001",
      itemId: "IT-009",
      provider: "PV-02",
      caregiver: "周护士",
      plan: "昨日 14:00—15:00",
      status: "已完成",
      pay: "未付",
      amount: 150,
      subsidy: 135,
      self: 15,
      created: "昨日",
      source: "电话",
      addr: "幸福里 3 号楼 502",
      trace: [
        { name: "已下单", time: "12-13 09:20", desc: "电话坐席受理（李婷代订）" },
        { name: "已派单", time: "12-13 10:05", desc: "调度员张敏派单给安康为老" },
        { name: "已接单", time: "12-13 12:40", desc: "护理员周护士接单" },
        { name: "服务中", time: "12-13 14:02", desc: "签到成功（定位偏差 8m）" },
        { name: "已完成", time: "12-13 15:05", desc: "签退，服务 63 分钟，上传照片 2 张" },
      ],
    },
    {
      id: "SO20261213000012",
      elderId: "310113000001",
      itemId: "IT-007",
      provider: "PV-04",
      caregiver: "孙师傅",
      plan: "昨日 10:00—11:00",
      status: "已完成",
      pay: "已付",
      amount: 20,
      subsidy: 20,
      self: 0,
      created: "昨日",
      source: "小程序",
      addr: "幸福里 3 号楼 502",
      trace: [
        { name: "已下单", time: "12-13 09:00", desc: "" },
        { name: "服务中", time: "12-13 10:02", desc: "签到成功" },
        { name: "已完成", time: "12-13 11:05", desc: "签退，上传照片 2 张" },
      ],
      rate: 5,
    },
    {
      id: "SO20261213000019",
      elderId: "310113000003",
      itemId: "IT-009",
      provider: "PV-05",
      caregiver: "钱阿姨",
      plan: "昨日 14:00—15:00",
      status: "已结算",
      pay: "已付",
      amount: 150,
      subsidy: 135,
      self: 15,
      created: "昨日",
      source: "家属代办",
      addr: "幸福里 8 号楼 201",
      trace: [
        { name: "已下单", time: "12-13 09:12", desc: "" },
        { name: "已完成", time: "12-13 15:10", desc: "签退" },
        { name: "已结算", time: "12-14 01:00", desc: "账单生成并结算" },
      ],
      rate: 2,
    },
  ],
  alerts: [
    {
      id: "AL20261214001",
      elderId: "310113000001",
      device: "SOS 按钮",
      type: "SOS 紧急呼叫",
      level: 1,
      time: "13:58",
      elapsed: 14,
      status: "待响应",
      resp: "",
      result: "",
      addr: "幸福里 3 号楼 502",
      trace: [
        ["13:58:02", "终端上报 SOS（设备 DEV-0031）"],
        ["13:58:03", "告警服务落库并推送调度端独立通道"],
        ["13:58:04", "调度端弹窗 + 提示音，开始 30 秒倒计时"],
      ],
    },
    {
      id: "AL20261214002",
      elderId: "310113000002",
      device: "智能手环",
      type: "设备离线",
      level: 4,
      time: "12:40",
      elapsed: 92,
      status: "已转派",
      resp: "12:41 网格员",
      result: "已电话核实，手环充电中",
      addr: "锦华苑 6 号楼 301",
      trace: [
        ["12:40:11", "手环心跳超时 3 次，判定离线"],
        ["12:41:02", "自动转派社区网格员"],
        ["12:45:30", "网格员电话核实：设备充电中"],
      ],
    },
    {
      id: "AL20261214003",
      elderId: "310113000003",
      device: "门磁",
      type: "体征异常",
      level: 3,
      time: "11:22",
      elapsed: 170,
      status: "已关闭",
      resp: "11:23 家属",
      result: "家属陪同就医，已闭环",
      addr: "幸福里 8 号楼 201",
      trace: [
        ["11:22:40", "门磁 26 小时无开启记录"],
        ["11:23:10", "调度员电话家属，家属在旁"],
        ["11:50:00", "已闭环，24h 内自动回访"],
      ],
    },
    {
      id: "AL20261214004",
      elderId: "310113000005",
      device: "智能手环",
      type: "跌倒检测",
      level: 2,
      time: "09:15",
      elapsed: 297,
      status: "已关闭",
      resp: "09:16 网格员",
      result: "误报，老人自行按键测试",
      addr: "幸福里 5 号楼 401",
      trace: [
        ["09:15:02", "手环上报跌倒"],
        ["09:15:40", "调度员联系老人，老人无应答"],
        ["09:16:10", "网格员上门核实：测试误报"],
        ["09:30:00", "误报原因记入考核"],
      ],
    },
  ],
  complaints: [
    {
      id: "CP-2026-0418",
      orderId: "SO20261213000019",
      elderId: "310113000003",
      provider: "PV-05",
      type: "服务时长不足",
      content: "压疮护理实际服务 35 分钟，与订单约定 60 分钟不符。",
      time: "12-13 16:20",
      level: "一般",
      status: "处理中",
      owner: "监管员 陈静",
      visit: "",
      reply: "",
    },
    {
      id: "CP-2026-0412",
      orderId: "SO20261212000007",
      elderId: "310113000004",
      provider: "PV-04",
      type: "服务态度",
      content: "保洁人员未按约定使用自带清洁用品，沟通态度生硬。",
      time: "12-12 10:05",
      level: "一般",
      status: "已完成",
      owner: "监管员 陈静",
      visit: "12-15 回访：家属满意",
      reply: "已对服务人员批评教育，服务商扣 2 分",
    },
    {
      id: "CP-2026-0406",
      orderId: "SO20261205000042",
      elderId: "310113000003",
      provider: "PV-02",
      type: "费用争议",
      content: "账单显示自费 24 元，家属认为应全部由补贴承担。",
      time: "12-06 09:30",
      level: "较重",
      status: "已驳回",
      owner: "民政 张莉",
      visit: "—",
      reply: "补贴比例按规则执行，已向家属解释计费明细（规则版本 R-2026Q4）",
    },
    {
      id: "CP-2026-0391",
      orderId: "SO20261128000031",
      elderId: "310113000001",
      provider: "PV-04",
      type: "超时未到",
      content: "预约 14:00 上门，15:10 才到达，且未提前告知。",
      time: "11-28 15:20",
      level: "一般",
      status: "已完成",
      owner: "监管员 陈静",
      visit: "11-29 回访：老人接受道歉",
      reply: "服务商已补做一次关怀探访；准时率纳入季度评价",
    },
  ],
  subsidies: [
    { id: "SB-202612-001", elderId: "310113000001", type: "失能护理补贴", month: "2026-12", amount: 600, used: 420, status: "已核销", orderId: "SO20261213000012" },
    { id: "SB-202612-002", elderId: "310113000002", type: "高龄津贴", month: "2026-12", amount: 300, used: 180, status: "部分核销", orderId: "—" },
    { id: "SB-202612-003", elderId: "310113000003", type: "失能护理补贴", month: "2026-12", amount: 900, used: 900, status: "已核销", orderId: "SO20261213000019" },
    { id: "SB-202612-004", elderId: "310113000005", type: "政府购买服务", month: "2026-12", amount: 480, used: 96, status: "记账中", orderId: "SO20261214000036" },
  ],
  audit: [
    { time: "14:12:06", user: "调度员 张敏", role: "调度员", action: "派单", target: "SO20261214000037", ip: "10.12.4.31", result: "成功" },
    { time: "14:02:11", user: "调度员 张敏", role: "调度员", action: "登录", target: "调度工作台", ip: "10.12.4.31", result: "成功" },
    { time: "13:58:03", user: "系统", role: "告警服务", action: "告警上报", target: "AL20261214001", ip: "10.12.9.8", result: "成功" },
    { time: "13:40:22", user: "护理员 王阿姨", role: "护理员", action: "签到", target: "SO20261214000028", ip: "172.20.8.41", result: "定位偏差 12m" },
    { time: "12:05:40", user: "网格员 周敏", role: "网格员", action: "代录档案", target: "310113000005", ip: "172.20.8.17", result: "成功" },
    { time: "11:10:03", user: "民政 张莉", role: "民政监管", action: "导出报表", target: "2026年11月补贴拨付单", ip: "10.12.2.5", result: "已二次授权" },
    { time: "09:00:00", user: "系统", role: "调度", action: "账单生成", target: "T+1 批量 64 单", ip: "10.12.9.2", result: "成功" },
  ],
  settle: {
    month: "2026年11月",
    providers: [
      { provider: "PV-01", orders: 1240, subsidy: 234600, self: 51800, status: "已对账" },
      { provider: "PV-02", orders: 880, subsidy: 168400, self: 45500, status: "已对账" },
      { provider: "PV-03", orders: 642, subsidy: 128800, self: 39400, status: "差异挂起" },
      { provider: "PV-04", orders: 410, subsidy: 76100, self: 20300, status: "待对账" },
      { provider: "PV-05", orders: 702, subsidy: 118700, self: 29100, status: "已对账" },
    ],
  },
  charts: { week: [96, 112, 104, 128, 118, 102, 69], weeks: ["周一", "周二", "周三", "周四", "周五", "周六", "周日"] },
  ruleVersion: "R-2026Q4",
  familyQuota: 500,
  familyMode: true,
  bigMode: true,
};
