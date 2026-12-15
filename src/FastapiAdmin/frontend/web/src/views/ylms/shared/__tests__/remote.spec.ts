/**
 * 居家养老 · 后端 DTO → 页面形态适配层单测
 *
 * 覆盖范围（纯函数，无网络 / 无 Vue）：
 * - 金额 分 ↔ 元 边界换算
 * - 枚举整数 → 中文标签（含越界兜底）
 * - 日期 / 时刻格式化与年龄推导（含闰年）
 * - 可选字段缺失时的兜底（页面直接 .slice() / .filter()，任何 undefined 都会炸）
 * - 关联字段拼接（住址、设备、工单轨迹、投诉服务商）
 * - 快照级 `adaptSnapshot` 的整体一致性
 */
import { describe, expect, it } from "vitest";
import type {
  AddressOut,
  AlertOut,
  AssessmentOut,
  BillOut,
  CaregiverOut,
  CommunityOut,
  ComplaintOut,
  DeviceOut,
  ElderOut,
  OrderLogOut,
  OrderOut,
  PriceRuleOut,
  ProviderOut,
  ServiceItemOut,
  SubsidyOut,
  VisitOut,
} from "@/api/module_eldercare/types";
import {
  addressLabel,
  adaptAlert,
  adaptAudit,
  adaptCaregiver,
  adaptComplaint,
  adaptElder,
  adaptOrder,
  adaptOrderTrace,
  adaptProvider,
  adaptServiceItem,
  adaptSnapshot,
  adaptSubsidy,
  ageFromBirth,
  dateLabel,
  deviceLabel,
  fenToYuan,
  labelToEnum,
  timeLabel,
  yuanToFen,
} from "../remote";

// ──────── 夹具 ────────

const baseAudit = {
  id: 1,
  created_time: "2026-12-14 09:00:00",
  updated_time: null,
  is_deleted: false,
};

function elderDto(patch: Partial<ElderOut> = {}): ElderOut {
  return {
    ...baseAudit,
    elder_id: "310113000001",
    name: "王秀英",
    gender: "F",
    birth_date: "1944-03-12",
    id_card: "310113194403120007",
    phone: "13800005521",
    ability_level: 2,
    subsidy_type: 2,
    living_arrange: 0,
    main_supporter: 0,
    community_id: "3101130101",
    service_status: 1,
    archive_date: "2025-01-01",
    remark: "高血压、脑梗史",
    ...patch,
  };
}

const communityDto: CommunityOut = {
  ...baseAudit,
  community_id: "3101130101",
  community_name: "清河街道幸福里社区",
  street_code: "310113010",
  grid_code: "G310113-0101",
  lng: 121.4,
  lat: 31.18,
  elder_count: 12,
  status: 0,
};

const addressDto: AddressOut = {
  ...baseAudit,
  address_id: "31011300000101",
  elder_id: "310113000001",
  community_id: "3101130101",
  grid_code: "G310113-01",
  building: "3号楼",
  unit_no: "1单元",
  room_no: "502室",
  lng: 121.4,
  lat: 31.18,
};

const deviceDto: DeviceOut = {
  ...baseAudit,
  device_id: "DEV-0031",
  elder_id: "310113000001",
  device_type: 1,
  device_sn: "SN0001",
  vendor: "某厂",
  install_date: "2025-06-01",
  online_status: 1,
  battery: 80,
  status: 0,
};

const orderDto: OrderOut = {
  ...baseAudit,
  order_id: "SO20261214000028",
  elder_id: "310113000001",
  item_id: "SI000003",
  provider_id: "P00310000",
  caregiver_id: "C003100000",
  plan_time: "2026-12-14 14:00:00",
  start_time: "2026-12-14 14:02:00",
  end_time: null,
  status: 3,
  amount: 6000,
  subsidy_amount: 3600,
  self_amount: 2400,
  rule_version: "R-2026Q4",
  source: 1,
  creator: "张敏",
  cancel_reason: null,
};

// ──────── 金额 ────────

describe("fenToYuan / yuanToFen", () => {
  it("分 → 元，保留两位以内的精度", () => {
    expect(fenToYuan(6000)).toBe(60);
    expect(fenToYuan(1800)).toBe(18);
    expect(fenToYuan(1260)).toBe(12.6);
    expect(fenToYuan(1)).toBe(0.01);
    expect(fenToYuan(0)).toBe(0);
  });

  it("空值按 0 处理（后端金额列必填，但 detail 兜底可能为 null）", () => {
    expect(fenToYuan(null)).toBe(0);
    expect(fenToYuan(undefined)).toBe(0);
  });

  it("元 → 分：反向换算，避免 0.1 + 0.2 浮点误差", () => {
    expect(yuanToFen(12.6)).toBe(1260);
    expect(yuanToFen(0.07)).toBe(7);
    expect(yuanToFen(0.1 + 0.2)).toBe(30);
    expect(yuanToFen(undefined)).toBe(0);
  });

  it("往返换算不变（整数分）", () => {
    for (const fen of [0, 1, 7, 999, 123456]) {
      expect(yuanToFen(fenToYuan(fen))).toBe(fen);
    }
  });
});

// ──────── 日期 / 年龄 ────────

describe("dateLabel / timeLabel", () => {
  it("截取日期与时刻", () => {
    expect(dateLabel("2026-12-14 08:30:00")).toBe("2026-12-14");
    expect(timeLabel("2026-12-14 08:30:00")).toBe("08:30");
    expect(timeLabel("08:30")).toBe("08:30");
  });

  it("缺失或非法值回退 —，不返回 undefined", () => {
    expect(dateLabel(null)).toBe("—");
    expect(dateLabel("")).toBe("—");
    expect(dateLabel("not-a-date")).toBe("—");
    expect(timeLabel(undefined)).toBe("—");
    expect(timeLabel("2026-12-14")).toBe("—");
  });
});

describe("ageFromBirth", () => {
  it("生日已过：整年差", () => {
    expect(ageFromBirth("1944-03-12", "2026-12-14")).toBe(82);
  });

  it("生日未到：减一岁", () => {
    expect(ageFromBirth("1944-12-20", "2026-12-14")).toBe(81);
  });

  it("生日当天：已满岁（月份与日期相等）", () => {
    expect(ageFromBirth("1944-12-14", "2026-12-14")).toBe(82);
  });

  it("闰日出生：平年 2 月 28 日未满，3 月 1 日才满", () => {
    expect(ageFromBirth("2000-02-29", "2026-02-28")).toBe(25);
    expect(ageFromBirth("2000-02-29", "2026-03-01")).toBe(26);
    // 闰年当年同样成立
    expect(ageFromBirth("2000-02-29", "2024-02-29")).toBe(24);
  });

  it("非法输入返回 0（页面需要数字渲染）", () => {
    expect(ageFromBirth(null, "2026-12-14")).toBe(0);
    expect(ageFromBirth("1944-03-12", null)).toBe(0);
  });
});

// ──────── 标签字典 ────────

describe("标签字典反查", () => {
  it("labelToEnum 命中与未命中", () => {
    expect(labelToEnum({ 待派单: 0, 已派单: 1 }, "已派单")).toBe(1);
    expect(labelToEnum({ 待派单: 0 }, "不存在")).toBeUndefined();
    expect(labelToEnum({ 待派单: 0 }, null)).toBeUndefined();
  });
});

// ──────── 老人 ────────

describe("adaptElder", () => {
  const ctx = {
    today: "2026-12-14",
    communities: [communityDto],
    addresses: [addressDto],
    devices: [deviceDto],
    assessments: [
      {
        ...baseAudit,
        assess_id: "A2",
        elder_id: "310113000001",
        assess_date: "2026-06-18",
        next_date: "2026-12-18",
        adl_score: 60,
        iadl_score: 40,
        level: 2,
        assessor: "王静",
        assess_org: "区评估中心",
        status: 3,
      } satisfies AssessmentOut,
      {
        ...baseAudit,
        id: 2,
        assess_id: "A1",
        elder_id: "310113000001",
        assess_date: "2025-12-18",
        next_date: "2026-06-18",
        adl_score: 50,
        iadl_score: 30,
        level: 2,
        assessor: "王静",
        assess_org: "区评估中心",
        status: 3,
      } satisfies AssessmentOut,
    ],
    families: [
      {
        ...baseAudit,
        elder_id: "310113000001",
        name: "王小军",
        relation: 0,
        phone: "13900008812",
        is_guardian: 1,
        is_emergency: 1,
        address: null,
      },
    ],
    subsidies: [
      {
        ...baseAudit,
        elder_id: "310113000001",
        subsidy_type: 2,
        subsidy_month: "2026-11",
        amount: 50000,
        audit_status: 1,
      } satisfies SubsidyOut,
      {
        ...baseAudit,
        id: 2,
        elder_id: "310113000001",
        subsidy_type: 2,
        subsidy_month: "2026-12",
        amount: 60000,
        audit_status: 1,
      } satisfies SubsidyOut,
    ],
  };

  it("枚举与关联字段全部落到页面口径", () => {
    const elder = adaptElder(elderDto(), ctx);
    expect(elder).toMatchObject({
      id: "310113000001",
      name: "王秀英",
      gender: "F",
      age: 82,
      birth: "1944-03-12",
      street: "清河街道",
      community: "清河街道幸福里社区",
      addr: "3号楼 1单元 502室",
      living: "独居",
      supporter: "子女",
      ability: 2,
      subsidy: "失能护理补贴",
      // 取最新月份（2026-12）的台账：60000 分 = 600 元
      subsidyAmt: 600,
      family: "王小军（子女）",
      familyPhone: "13900008812",
      status: "在服务",
      device: "SOS 按钮",
      // 取最新一条评估
      lastAssess: "2026-06-18",
      nextAssess: "2026-12-18",
      overdue: false,
      conditions: "高血压、脑梗史",
    });
    expect(elder.tag).toEqual([]);
  });

  it("复评到期日早于基准日 → overdue", () => {
    const elder = adaptElder(elderDto(), { ...ctx, today: "2026-12-30" });
    expect(elder.nextAssess).toBe("2026-12-18");
    expect(elder.overdue).toBe(true);
  });

  it("缺省可选字段时不返回 undefined（页面直接 .slice()）", () => {
    const elder = adaptElder(
      elderDto({
        phone: null,
        community_id: null,
        remark: null,
        ability_level: 0,
        subsidy_type: 0,
        living_arrange: 4,
        main_supporter: 2,
        service_status: 0,
      }),
      { today: "2026-12-14" }
    );
    expect(elder.phone).toBe("—");
    expect(elder.street).toBe("—");
    expect(elder.community).toBe("—");
    expect(elder.addr).toBe("—");
    expect(elder.device).toBe("—");
    expect(elder.family).toBe("—");
    expect(elder.familyPhone).toBe("—");
    expect(elder.lastAssess).toBe("—");
    expect(elder.nextAssess).toBe("—");
    expect(elder.overdue).toBe(false);
    expect(elder.conditions).toBeUndefined();
    expect(elder.living).toBe("机构居住");
    expect(elder.supporter).toBe("社会供养");
    expect(elder.status).toBe("待评估");
    expect(elder.subsidyAmt).toBe(0);
    // 所有必填字符串都非空，且没有 undefined
    for (const [key, value] of Object.entries(elder)) {
      if (key === "conditions" || key === "overdue") continue;
      expect(value).not.toBeUndefined();
    }
  });

  it("越界枚举值兜底为 —（不抛异常）", () => {
    const elder = adaptElder(elderDto({ ability_level: 9, living_arrange: 9 }), {
      today: "2026-12-14",
    });
    expect(elder.living).toBe("—");
    expect(elder.ability).toBe(3);
  });
});

// ──────── 住址 / 设备 ────────

describe("addressLabel / deviceLabel", () => {
  it("拼接楼栋单元门牌", () => {
    expect(addressLabel([addressDto], "310113000001")).toBe("3号楼 1单元 502室");
  });

  it("部分字段为空时只拼有值的部分", () => {
    const partial = { ...addressDto, unit_no: null, room_no: "  " };
    expect(addressLabel([partial], "310113000001")).toBe("3号楼");
  });

  it("无关联住址 / 全空 → —", () => {
    expect(addressLabel([], "310113000001")).toBe("—");
    expect(addressLabel(null, "310113000001")).toBe("—");
    expect(
      addressLabel([{ ...addressDto, building: "", unit_no: null, room_no: null }], "310113000001")
    ).toBe("—");
  });

  it("多台设备按 + 连接并去重", () => {
    const devices: DeviceOut[] = [
      deviceDto,
      { ...deviceDto, id: 2, device_id: "D2", device_type: 2 },
      { ...deviceDto, id: 3, device_id: "D3", device_type: 2 },
      { ...deviceDto, id: 4, device_id: "D4", elder_id: "other" },
    ];
    expect(deviceLabel(devices, "310113000001")).toBe("SOS 按钮 + 智能手环");
  });

  it("无设备 → —", () => {
    expect(deviceLabel([], "310113000001")).toBe("—");
    expect(deviceLabel(undefined, "310113000001")).toBe("—");
  });
});

// ──────── 服务项目 ────────

describe("adaptServiceItem", () => {
  it("价格分转元、分类映射、封顶为 0", () => {
    const item: ServiceItemOut = {
      ...baseAudit,
      item_id: "SI000003",
      item_name: "助浴上门服务",
      category: 2,
      unit: "次",
      duration: 90,
      price: 12000,
      subsidy_ratio: 0.8,
      status: 0,
    };
    expect(adaptServiceItem(item)).toEqual({
      id: "SI000003",
      name: "助浴上门服务",
      cat: "助浴",
      price: 120,
      dur: 90,
      subRate: 0.8,
      cap: 0,
    });
  });

  it("Decimal 以字符串返回时仍可解析", () => {
    const item: ServiceItemOut = {
      ...baseAudit,
      item_id: "SI000004",
      item_name: "助餐",
      category: 1,
      unit: "次",
      duration: 45,
      price: 1800,
      subsidy_ratio: "0.60",
      status: 0,
    };
    expect(adaptServiceItem(item).subRate).toBe(0.6);
  });

  it("未知分类兜底为「其他」", () => {
    const item: ServiceItemOut = {
      ...baseAudit,
      item_id: "X",
      item_name: "X",
      category: 99,
      unit: "次",
      duration: 0,
      price: 0,
      subsidy_ratio: 0,
      status: 0,
    };
    expect(adaptServiceItem(item).cat).toBe("其他");
  });
});

// ──────── 服务商 ────────

describe("adaptProvider", () => {
  const provider: ProviderOut = {
    ...baseAudit,
    provider_id: "P00310000",
    provider_name: "安康居家养老服务社",
    license_no: "SH-LIC-2020-0000",
    service_scope: "助浴,助医,助行",
    contact_name: "郑主任",
    contact_phone: "021-69195298",
    address: "上海市黄浦区某某路208号",
    rating: 4.5,
    credit_score: 92,
    status: 0,
  };

  const caregivers: CaregiverOut[] = [
    {
      ...baseAudit,
      caregiver_id: "C1",
      provider_id: "P00310000",
      name: "朱杰",
      gender: "M",
      phone: "13500000000",
      cert_no: "HY1",
      cert_level: 3,
      skill_tags: "助浴,助医",
      work_status: 0,
    },
    {
      ...baseAudit,
      id: 2,
      caregiver_id: "C2",
      provider_id: "P00310000",
      name: "何萍",
      gender: "F",
      phone: "13500000001",
      cert_no: "HY2",
      cert_level: 2,
      skill_tags: "助洁",
      work_status: 2,
    },
    {
      ...baseAudit,
      id: 3,
      caregiver_id: "C3",
      provider_id: "OTHER",
      name: "杨霞",
      gender: "F",
      phone: "13500000002",
      cert_no: "HY3",
      cert_level: 1,
      skill_tags: null,
      work_status: 0,
    },
  ];

  it("服务范围换成顿号、护理员计数、季度信用派生", () => {
    const adapted = adaptProvider(provider, {
      caregivers,
      credits: [
        {
          ...baseAudit,
          provider_id: "P00310000",
          quarter: "2026Q2",
          score: 80,
          order_count: 100,
          complaint_count: 1,
          on_time_rate: 90,
          rank_no: 3,
        },
        {
          ...baseAudit,
          id: 2,
          provider_id: "P00310000",
          quarter: "2026Q4",
          score: 92,
          order_count: 120,
          complaint_count: 3,
          on_time_rate: "96.10",
          rank_no: 1,
        },
      ],
      orders: [
        orderDto,
        { ...orderDto, id: 2, order_id: "SO2", status: 5, amount: 1000 },
        { ...orderDto, id: 3, order_id: "SO3", status: 4, amount: 9999 },
      ],
    });

    expect(adapted.scope).toBe("助浴、助医、助行");
    expect(adapted.staff).toBe(2);
    expect(adapted.quarter).toBe("2026Q4");
    expect(adapted.ontime).toBe(0.961);
    expect(adapted.complaints).toBe(3);
    // 仅统计已结算（status=5）的工单：1000 分 = 10 元（orderDto 是服务中，不计）
    expect(adapted.settled).toBe(10);
    expect(adapted.score).toEqual({ ontime: 96, quality: 90, complaint: 88, credit: 92 });
    expect(adapted.status).toBe("正常");
  });

  it("无信用 / 无工单 / 空服务范围时全部兜底", () => {
    const adapted = adaptProvider({ ...provider, service_scope: "", status: 2 }, {});
    expect(adapted.scope).toBe("—");
    expect(adapted.staff).toBe(0);
    expect(adapted.quarter).toBe("—");
    expect(adapted.ontime).toBe(0);
    expect(adapted.complaints).toBe(0);
    expect(adapted.settled).toBe(0);
    expect(adapted.status).toBe("停用");
  });
});

// ──────── 护理员 ────────

describe("adaptCaregiver", () => {
  const caregiver: CaregiverOut = {
    ...baseAudit,
    caregiver_id: "C003100000",
    provider_id: "P00310000",
    name: "朱杰",
    gender: "M",
    phone: "13515551720",
    cert_no: "HY202000000",
    cert_level: 3,
    skill_tags: "助浴, 助医 ,助餐",
    work_status: 2,
  };

  it("技能标签拆分去空格、证书等级映射、评级取服务商", () => {
    const adapted = adaptCaregiver(caregiver, {
      providers: [
        {
          ...baseAudit,
          provider_id: "P00310000",
          provider_name: "安康",
          license_no: "L",
          service_scope: "助浴",
          rating: 4.5,
          credit_score: 92,
          status: 0,
        },
      ],
    });
    expect(adapted.skills).toEqual(["助浴", "助医", "助餐"]);
    expect(adapted.cert).toBe("养老护理员高级");
    expect(adapted.status).toBe("休假");
    expect(adapted.rating).toBe(4.5);
    // 后端无实时距离与当日单量，占位为 0
    expect(adapted.dist).toBe(0);
    expect(adapted.today).toBe(0);
  });

  it("skill_tags 为空 / 服务商不存在时兜底", () => {
    const adapted = adaptCaregiver({ ...caregiver, skill_tags: null }, { providers: [] });
    expect(adapted.skills).toEqual([]);
    expect(adapted.rating).toBe(0);
  });
});

// ──────── 工单 ────────

describe("adaptOrder", () => {
  const caregivers: CaregiverOut[] = [
    {
      ...baseAudit,
      caregiver_id: "C003100000",
      provider_id: "P00310000",
      name: "朱杰",
      gender: "M",
      phone: "1",
      cert_level: 3,
      work_status: 0,
    },
  ];
  const bills: BillOut[] = [
    {
      ...baseAudit,
      bill_id: "B1",
      order_id: "SO20261214000028",
      elder_id: "310113000001",
      total_amt: 6000,
      subsidy_amt: 3600,
      self_amt: 2400,
      pay_status: 1,
      pay_time: "2026-12-14 13:50:00",
      pay_channel: 1,
      settle_date: null,
    },
  ];

  it("计划/创建时刻、金额、护理员姓名、支付状态、轨迹", () => {
    const logs: OrderLogOut[] = [
      {
        ...baseAudit,
        order_id: "SO20261214000028",
        event_time: "2026-12-14 13:12:00",
        event_type: 1,
        operator: "张敏",
        remark: "小程序预约",
      },
      {
        ...baseAudit,
        id: 2,
        order_id: "SO20261214000028",
        event_time: "2026-12-14 13:20:00",
        event_type: 2,
        operator: "张敏",
        remark: "派单给康乐家政",
      },
      {
        ...baseAudit,
        id: 3,
        order_id: "SO20261214000028",
        event_time: "2026-12-13 09:00:00",
        event_type: 4,
        operator: null,
        remark: "签到",
      },
    ];

    const order = adaptOrder(orderDto, {
      today: "2026-12-14",
      caregivers,
      bills,
      logs,
      addresses: [addressDto],
    });

    expect(order).toMatchObject({
      id: "SO20261214000028",
      elderId: "310113000001",
      itemId: "SI000003",
      provider: "P00310000",
      caregiver: "朱杰",
      plan: "14:00",
      planDate: "2026-12-14",
      created: "09:00", // 夹具 created_time = 09:00:00
      status: "服务中",
      pay: "已付",
      amount: 60,
      subsidy: 36,
      self: 24,
      source: "小程序",
      addr: "3号楼 1单元 502室",
    });

    // 轨迹按事件时间升序：跨日条目在前，同日条目只显示 HH:mm
    expect(order.trace.map((t) => t.name)).toEqual(["服务中", "已下单", "已派单"]);
    expect(order.trace[0]?.time).toBe("12-13 09:00");
    expect(order.trace[1]?.time).toBe("13:12");
    expect(order.trace[2]?.operator).toBe("张敏");
  });

  it("护理员/账单缺失：caregiver 为空串、pay 未付、trace 空数组", () => {
    const order = adaptOrder(
      { ...orderDto, caregiver_id: null, provider_id: null, cancel_reason: "老人住院" },
      { today: "2026-12-14" }
    );
    expect(order.caregiver).toBe("");
    expect(order.provider).toBe("");
    expect(order.pay).toBe("未付");
    expect(order.trace).toEqual([]);
    expect(order.remark).toBe("老人住院");
  });

  it("未知状态枚举兜底为待派单", () => {
    const order = adaptOrder({ ...orderDto, status: 42 }, { today: "2026-12-14" });
    expect(order.status).toBe("待派单");
  });
});

describe("adaptOrderTrace", () => {
  it("事件类型映射与同日时间格式化", () => {
    const log: OrderLogOut = {
      ...baseAudit,
      order_id: "SO1",
      event_time: "2026-12-14 08:05:30",
      event_type: 6,
      operator: "王阿姨",
    };
    expect(adaptOrderTrace(log, "2026-12-14")).toEqual({
      name: "已完成",
      time: "08:05",
      desc: "",
      operator: "王阿姨",
    });
  });

  it("未知事件类型与非法时间兜底", () => {
    const log: OrderLogOut = {
      ...baseAudit,
      order_id: "SO1",
      event_time: "bad",
      event_type: 99,
    };
    expect(adaptOrderTrace(log, "2026-12-14")).toMatchObject({
      name: "状态变更",
      time: "—",
      desc: "",
    });
  });
});

// ──────── 告警 ────────

describe("adaptAlert", () => {
  const alertDto: AlertOut = {
    ...baseAudit,
    alert_id: "AL20261214001",
    elder_id: "310113000001",
    device_id: "DEV-0031",
    alert_type: 1,
    alert_level: 1,
    trigger_time: "2026-12-14 13:58:02",
    resp_time: null,
    handler: null,
    result: null,
    status: 0,
  };

  it("未响应告警：状态待响应、resp 为空、轨迹 1 条", () => {
    const alert = adaptAlert(alertDto, { devices: [deviceDto], addresses: [addressDto] });
    expect(alert).toMatchObject({
      id: "AL20261214001",
      elderId: "310113000001",
      device: "SOS 按钮",
      type: "SOS 紧急呼叫",
      level: 1,
      time: "13:58",
      elapsed: 0,
      status: "待响应",
      resp: "",
      result: "",
      addr: "3号楼 1单元 502室",
    });
    expect(alert.trace).toHaveLength(1);
    expect(alert.trace[0]?.[0]).toBe("13:58:02");
  });

  it("已响应告警：轨迹 2 条、elapsed 为秒差", () => {
    const alert = adaptAlert(
      {
        ...alertDto,
        resp_time: "2026-12-14 14:01:32",
        handler: "张网格员",
        result: "已上门处置",
        status: 2,
      },
      {}
    );
    expect(alert.status).toBe("已关闭");
    expect(alert.elapsed).toBe(210);
    expect(alert.resp).toBe("14:01 张网格员");
    expect(alert.trace).toHaveLength(2);
    expect(alert.trace[1]?.[1]).toContain("已上门处置");
    // 设备缺失时回退为 device_id
    expect(alert.device).toBe("DEV-0031");
  });

  it("误报（status=3）归入已关闭，未知类型有兜底", () => {
    const alert = adaptAlert({ ...alertDto, status: 3, alert_type: 99 }, {});
    expect(alert.status).toBe("已关闭");
    expect(alert.type).toBe("设备告警");
  });

  it("等级越界夹到 1—4（页面按数值着色）", () => {
    expect(adaptAlert({ ...alertDto, alert_level: 9 }, {}).level).toBe(4);
    expect(adaptAlert({ ...alertDto, alert_level: 0 }, {}).level).toBe(1);
  });
});

// ──────── 投诉 ────────

describe("adaptComplaint", () => {
  const complaintDto: ComplaintOut = {
    ...baseAudit,
    complaint_id: "CP-2026-0418",
    order_id: "SO20261214000028",
    elder_id: "310113000001",
    complaint_type: 3,
    content: "预约 14:00 上门，15:10 才到",
    channel: 1,
    status: 2,
    handler: "陈静",
    handle_result: "已批评教育",
    handle_time: "2026-12-14 18:00:00",
  };

  it("服务商由工单反查、回访取最新一条、级别按类型派生", () => {
    const visits: VisitOut[] = [
      {
        ...baseAudit,
        order_id: "SO20261214000028",
        elder_id: "310113000001",
        visit_type: 2,
        visit_time: "2026-12-14 20:00:00",
        visit_result: "家属接受道歉",
      },
      {
        ...baseAudit,
        id: 2,
        order_id: "SO20261214000028",
        elder_id: "310113000001",
        visit_type: 2,
        visit_time: "2026-12-15 20:00:00",
        visit_result: "回访完成",
      },
    ];
    const complaint = adaptComplaint(complaintDto, { orders: [orderDto], visits });
    expect(complaint).toMatchObject({
      id: "CP-2026-0418",
      orderId: "SO20261214000028",
      provider: "P00310000",
      type: "超时未到",
      level: "较重",
      status: "已完成",
      owner: "陈静",
      reply: "已批评教育",
    });
    expect(complaint.visit).toBe("12-15 20:00 回访：回访完成");
  });

  it("无关联工单 / 无回访 / 缺处理人时兜底", () => {
    const complaint = adaptComplaint(
      {
        ...complaintDto,
        order_id: null,
        handler: null,
        handle_result: null,
        status: 0,
        complaint_type: 1,
      },
      {}
    );
    expect(complaint.orderId).toBe("—");
    expect(complaint.provider).toBe("");
    expect(complaint.owner).toBe("—");
    expect(complaint.reply).toBe("");
    expect(complaint.visit).toBe("");
    expect(complaint.level).toBe("一般");
    expect(complaint.status).toBe("处理中");
  });
});

// ──────── 补贴 ────────

describe("adaptSubsidy", () => {
  it("金额分转元、审核状态映射、used 为展示派生值 0", () => {
    const subsidy: SubsidyOut = {
      ...baseAudit,
      id: 7,
      elder_id: "310113000001",
      order_id: "SO20261214000028",
      subsidy_type: 2,
      subsidy_month: "2026-12",
      amount: 60000,
      audit_status: 1,
      auditor: "张莉",
      audit_time: "2026-12-10 10:00:00",
    };
    expect(adaptSubsidy(subsidy)).toEqual({
      id: "SB-202612-007",
      elderId: "310113000001",
      type: "失能护理补贴",
      month: "2026-12",
      amount: 600,
      used: 0,
      status: "通过",
      orderId: "SO20261214000028",
    });
  });

  it("待审 / 驳回 / 无关联单号", () => {
    const base: SubsidyOut = {
      ...baseAudit,
      id: 1,
      elder_id: "E",
      subsidy_type: 1,
      subsidy_month: "2026-12",
      amount: 30000,
      audit_status: 0,
    };
    expect(adaptSubsidy(base).status).toBe("待审");
    expect(adaptSubsidy(base).orderId).toBe("—");
    expect(adaptSubsidy({ ...base, audit_status: 2 }).status).toBe("驳回");
  });
});

// ──────── 审计 ────────

describe("adaptAudit", () => {
  it("状态映射成功/失败，action 取路由摘要", () => {
    const row = adaptAudit({
      id: 1,
      username: "admin",
      status: 0,
      description: "创建老人档案",
      request_path: "/eldercare/elder/create",
      request_method: "post",
      response_code: 201,
      request_ip: "10.0.0.8",
      created_time: "2026-12-14 14:12:06",
    });
    expect(row).toMatchObject({
      time: "14:12:06",
      user: "admin",
      action: "创建老人档案",
      target: "/eldercare/elder/create",
      ip: "10.0.0.8",
      result: "成功",
      detail: "创建老人档案",
    });
  });

  it("缺 description 时用方法+路径，失败状态与空 IP 兜底", () => {
    const row = adaptAudit({
      id: 2,
      username: "",
      status: 1,
      description: null,
      request_path: "/eldercare/order/delete",
      request_method: "delete",
      response_code: 500,
      created_time: null,
    });
    expect(row).toMatchObject({
      user: "—",
      action: "delete /eldercare/order/delete",
      ip: "—",
      result: "失败",
      time: "—",
    });
    expect(row.detail).toBeUndefined();
  });
});

// ──────── 快照 ────────

describe("adaptSnapshot", () => {
  it("整体映射：数组一一对应、规则版本取最新生效日", () => {
    const priceRules: PriceRuleOut[] = [
      {
        ...baseAudit,
        rule_version: "R-2026Q3",
        item_id: "SI000003",
        subsidy_type: 2,
        price: 12000,
        subsidy_ratio: 0.8,
        effective_date: "2026-07-01",
        expire_date: null,
        status: 1,
      },
      {
        ...baseAudit,
        id: 2,
        rule_version: "R-2026Q4",
        item_id: "SI000003",
        subsidy_type: 2,
        price: 12000,
        subsidy_ratio: 0.8,
        effective_date: "2026-10-01",
        expire_date: null,
        status: 0,
      },
    ];

    const data = adaptSnapshot(
      {
        communities: [communityDto],
        elders: [elderDto()],
        families: [],
        addresses: [addressDto],
        assessments: [],
        devices: [deviceDto],
        alerts: [],
        providers: [],
        caregivers: [],
        items: [
          {
            ...baseAudit,
            item_id: "SI000003",
            item_name: "助浴上门服务",
            category: 2,
            unit: "次",
            duration: 90,
            price: 12000,
            subsidy_ratio: 0.8,
            status: 0,
          },
        ],
        priceRules,
        orders: [orderDto],
        orderLogs: [],
        bills: [],
        subsidies: [],
        complaints: [],
        visits: [],
        credits: [],
        audit: [],
      },
      "2026-12-14"
    );

    expect(data.elders).toHaveLength(1);
    expect(data.elders[0]?.community).toBe("清河街道幸福里社区");
    expect(data.items[0]?.price).toBe(120);
    expect(data.orders[0]?.amount).toBe(60);
    expect(data.ruleVersion).toBe("R-2026Q4");
  });

  it("空快照 → 空数组、规则版本 —（不抛异常）", () => {
    const data = adaptSnapshot({}, "2026-12-14");
    expect(data.elders).toEqual([]);
    expect(data.orders).toEqual([]);
    expect(data.alerts).toEqual([]);
    expect(data.audit).toEqual([]);
    expect(data.ruleVersion).toBe("—");
  });
});
