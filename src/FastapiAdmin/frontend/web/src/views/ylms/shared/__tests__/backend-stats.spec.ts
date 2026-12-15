/**
 * 居家养老 · 后端统计接口薄封装单测
 *
 * 覆盖范围（全部为纯函数 / 无网络）：
 * - 成功时解包 `resp.data.data`，失败时返回 null 且不抛异常
 * - 四个接口均以 silent 方式请求（失败不弹全局提示）
 * - 分 → 元、占比、报表周期区间
 */
import { describe, expect, it, vi, beforeEach } from "vitest";
import type { StatsOverview, StatsReport, StatsSettle } from "@/api/module_eldercare/types";

const api = vi.hoisted(() => ({
  overview: vi.fn(),
  settle: vi.fn(),
  reconcile: vi.fn(),
  report: vi.fn(),
}));

vi.mock("@/api/module_eldercare", () => ({ StatsAPI: api }));

import {
  fenToYuan,
  loadOverview,
  loadReconcile,
  loadReport,
  loadSettle,
  pct,
  periodRange,
} from "../backend-stats";

/** 构造与 request 一致的响应信封 */
function ok<T>(data: T) {
  return { data: { code: 200, data, msg: "ok", status_code: 200, success: true } };
}

const overviewFixture: StatsOverview = {
  today: "2026-12-14",
  elder: { total: 128, in_service: 96 },
  order: {
    total: 340,
    unpaid: 12,
    by_status: [{ status: 1, label: "待派单", count: 8 }],
  },
  alert: { total: 26, open: 3, overtime: 1 },
  caregiver: { total: 42, on_duty: 18 },
  provider: { total: 9, active: 7 },
  week: { labels: ["周一", "周二"], counts: [12, 15] },
  pending_settle: 6,
};

const settleFixture: StatsSettle = {
  month: "2026-12",
  totals: { orders: 10, amount: 12345, subsidy: 8000, self: 4345 },
  rows: [
    {
      provider_id: "PV-01",
      provider_name: "颐养服务中心",
      orders: 10,
      amount: 12345,
      subsidy: 8000,
      self: 4345,
      status: "待对账",
    },
  ],
};

const reportFixture: StatsReport = {
  start: "2026-12-01",
  end: "2026-12-14",
  order: {
    total: 340,
    amount: 45600,
    subsidy: 30000,
    self: 15600,
    by_category: [{ category: 1, label: "助餐", count: 120, amount: 18000 }],
    by_status: [{ status: 1, label: "待派单", count: 8 }],
  },
  alert: { total: 26, avg_response_minutes: 8, overtime: 1 },
  provider: [
    { provider_id: "PV-01", provider_name: "颐养服务中心", score: 92, orders: 10, amount: 12345 },
  ],
  months: [{ month: "2026-11", orders: 300, amount: 40000 }],
};

beforeEach(() => {
  vi.clearAllMocks();
});

describe("loadOverview", () => {
  it("成功时返回 payload 并按 silent 请求", async () => {
    api.overview.mockResolvedValue(ok(overviewFixture));
    await expect(loadOverview()).resolves.toEqual(overviewFixture);
    expect(api.overview).toHaveBeenCalledWith({ silent: true });
  });

  it("显式传 silent=false 时透传给接口", async () => {
    api.overview.mockResolvedValue(ok(overviewFixture));
    await loadOverview(false);
    expect(api.overview).toHaveBeenCalledWith({ silent: false });
  });

  it("接口抛异常时返回 null 且不抛出", async () => {
    api.overview.mockRejectedValue(new Error("network down"));
    await expect(loadOverview()).resolves.toBeNull();
  });

  it("信封缺少 data 时返回 null", async () => {
    api.overview.mockResolvedValue({ data: { code: 500, msg: "err" } });
    await expect(loadOverview()).resolves.toBeNull();
  });
});

describe("loadSettle / loadReconcile / loadReport", () => {
  it("loadSettle 传递月份并返回结算行", async () => {
    api.settle.mockResolvedValue(ok(settleFixture));
    const payload = await loadSettle("2026-12");
    expect(api.settle).toHaveBeenCalledWith("2026-12", { silent: true });
    expect(payload?.rows[0]?.provider_name).toBe("颐养服务中心");
  });

  it("loadReconcile 失败时返回 null", async () => {
    api.reconcile.mockRejectedValue(new Error("boom"));
    await expect(loadReconcile("2026-12")).resolves.toBeNull();
    expect(api.reconcile).toHaveBeenCalledWith("2026-12", { silent: true });
  });

  it("loadReport 传递起止日期并返回报表", async () => {
    api.report.mockResolvedValue(ok(reportFixture));
    const payload = await loadReport("2026-12-01", "2026-12-14");
    expect(api.report).toHaveBeenCalledWith("2026-12-01", "2026-12-14", { silent: true });
    expect(payload?.order.total).toBe(340);
  });
});

describe("fenToYuan", () => {
  it("12345 分 → 123.45 元", () => {
    expect(fenToYuan(12345)).toBe(123.45);
  });

  it("整数分保留两位精度，缺省按 0 处理", () => {
    expect(fenToYuan(100)).toBe(1);
    expect(fenToYuan(1)).toBe(0.01);
    expect(fenToYuan(undefined)).toBe(0);
    expect(fenToYuan(null)).toBe(0);
  });
});

describe("pct", () => {
  it("计算一位小数占比", () => {
    expect(pct(3, 26)).toBe("11.5%");
  });

  it("分母为 0 或缺失时返回占位符", () => {
    expect(pct(1, 0)).toBe("—");
    expect(pct(1, undefined)).toBe("—");
  });
});

describe("periodRange", () => {
  it("本月从当月 1 日到基准日", () => {
    expect(periodRange("month", "2026-12-14")).toEqual(["2026-12-01", "2026-12-14"]);
  });

  it("本季从季度首月 1 日起算", () => {
    expect(periodRange("quarter", "2026-12-14")).toEqual(["2026-10-01", "2026-12-14"]);
  });

  it("本年从 1 月 1 日起算", () => {
    expect(periodRange("year", "2026-12-14")).toEqual(["2026-01-01", "2026-12-14"]);
  });
});
