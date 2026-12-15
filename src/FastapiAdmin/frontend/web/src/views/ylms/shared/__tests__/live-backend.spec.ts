// @vitest-environment node
/**
 * 真实后端联调冒烟（默认跳过，手动开启）
 *
 * 单元测试用 mock 自证「适配层能处理我假想的 DTO」，无法证明后端真的返回那些字段。
 * 这个文件反过来：真启后端、真发 HTTP、真跑 `adaptSnapshot`，断言的对象是
 * `sql/02_test_data.sql` 灌进去的 3000+ 行真实数据 —— 字段名、单位（分/元）、
 * 枚举取值、外键能否解析，都是这一层才暴露得出来的。
 *
 * 前置：
 *   cd backend && DATABASE_NAME=ylms_demo \
 *     PYTHONUTF8=1 PYTHONIOENCODING=utf-8 \
 *     .venv/Scripts/python.exe -m uvicorn app:create_app --factory --port 8013
 *
 * 运行：
 *   YLMS_LIVE_BASE=http://127.0.0.1:8013 pnpm vitest run src/views/ylms/shared/__tests__/live-backend.spec.ts
 *
 * 不在 CI 里跑：CI 没有 MySQL/灌好的演示库，也没有起后端。
 */
import { describe, it, expect, beforeAll } from "vitest";
import { ABILITY_LABEL, adaptSnapshot } from "../remote";

const BASE = process.env.YLMS_LIVE_BASE ?? "";
const live = BASE ? describe : describe.skip;

/** 后端统一信封 */
interface Envelope<T> {
  code: number;
  msg: string;
  data: T;
  success: boolean;
}

async function login(): Promise<string> {
  const resp = await fetch(`${BASE}/system/auth/login`, {
    method: "POST",
    body: new URLSearchParams({ username: "super", password: "123456" }),
  });
  const json = (await resp.json()) as Envelope<{ access_token: string; token_type: string }>;
  expect(json.code, `登录失败：${json.msg}`).toBe(0);
  return json.data.access_token;
}

let token = "";

async function get<T>(path: string): Promise<T> {
  const resp = await fetch(`${BASE}${path}`, { headers: { Authorization: `Bearer ${token}` } });
  const json = (await resp.json()) as Envelope<T>;
  if (json.code !== 0) throw new Error(`${path} → code=${json.code} msg=${json.msg}`);
  return json.data;
}

/** 与 `store.ts` 的 `fetchSnapshot` 完全一致的 18 个 `/all` 接口 */
const SLUGS = {
  communities: "community",
  elders: "elder",
  families: "family",
  addresses: "address",
  assessments: "assessment",
  devices: "device",
  alerts: "alert",
  providers: "provider",
  caregivers: "caregiver",
  items: "service-item",
  priceRules: "price-rule",
  orders: "order",
  orderLogs: "order-log",
  bills: "bill",
  subsidies: "subsidy",
  complaints: "complaint",
  visits: "visit",
  credits: "credit",
} as const;

type SlugKey = keyof typeof SLUGS;

beforeAll(async () => {
  if (!BASE) return;
  token = await login();
});

live("真实后端联调", () => {
  const raw = {} as Record<SlugKey, unknown[]>;
  const snapshot = {} as Record<SlugKey, unknown[]>;
  let audit: { items: unknown[]; total: number } = { items: [], total: 0 };

  beforeAll(async () => {
    const keys = Object.keys(SLUGS) as SlugKey[];
    // 串行拉取：演示库在 SQLite 上，并发 18 个全表扫描没有收益，出问题时日志还更好读
    for (const key of keys) {
      raw[key] = await get<unknown[]>(`/eldercare/${SLUGS[key]}/all`);
    }
    audit = await get<{ items: unknown[]; total: number }>(
      "/system/log/operation/list?page_no=1&page_size=100"
    );
    Object.assign(snapshot, raw, { audit: audit.items });
  });

  it("18 个 /all 接口都返回非空数组（说明演示库已灌数）", () => {
    for (const key of Object.keys(SLUGS) as SlugKey[]) {
      expect(Array.isArray(raw[key]), `${SLUGS[key]}/all 不是数组`).toBe(true);
      expect(raw[key].length, `${SLUGS[key]}/all 为空`).toBeGreaterThan(0);
    }
  });

  it("操作日志分页信封是 PageResult 形状", () => {
    expect(Array.isArray(audit.items)).toBe(true);
    expect(typeof audit.total).toBe("number");
  });

  it("adaptSnapshot 不丢行", () => {
    const data = adaptSnapshot(snapshot as never, "2026-12-14");
    expect(data.elders).toHaveLength(raw.elders.length);
    expect(data.orders).toHaveLength(raw.orders.length);
    expect(data.providers).toHaveLength(raw.providers.length);
    expect(data.items).toHaveLength(raw.items.length);
    expect(data.caregivers).toHaveLength(raw.caregivers.length);
    expect(data.alerts).toHaveLength(raw.alerts.length);
    expect(data.complaints).toHaveLength(raw.complaints.length);
    expect(data.subsidies).toHaveLength(raw.subsidies.length);
    expect(data.audit).toHaveLength(audit.items.length);
  });

  it("适配后的字段是页面可直接渲染的值，不是 undefined", () => {
    const { elders, orders, providers, items, caregivers } = adaptSnapshot(
      snapshot as never,
      "2026-12-14"
    );

    // 页面会直接 .slice() / 字符串拼接这些字段，缺一个就会在运行时炸
    for (const e of elders.slice(0, 20)) {
      expect(e.id, "elder.id").toBeTruthy();
      expect(e.name, "elder.name").toBeTruthy();
      expect(Number.isFinite(e.age), "elder.age 必须是数字").toBe(true);
      // ability 是 ABILITY_LABEL 的下标（0~3），页面用它查表，越界会渲染出空标签
      expect(e.ability, "elder.ability 必须是 0~3 的下标").toBeGreaterThanOrEqual(0);
      expect(e.ability).toBeLessThanOrEqual(3);
      expect(ABILITY_LABEL[e.ability], "elder.ability 必须查得到中文标签").toBeTruthy();
      expect(e.community, "elder.community").toBeTruthy();
    }
    for (const o of orders.slice(0, 20)) {
      expect(o.id, "order.id").toBeTruthy();
      expect(Number.isFinite(o.amount), "order.amount 必须是数字（元）").toBe(true);
      expect(o.status, "order.status 必须是中文标签").toBeTruthy();
      expect(o.elderId, "order.elderId").toBeTruthy();
    }
    for (const p of providers.slice(0, 10)) {
      expect(p.id).toBeTruthy();
      expect(p.name).toBeTruthy();
      // score 是四维拆分的对象（页面逐项画条形图），每一项都必须是 0~100 的数
      for (const dim of ["ontime", "quality", "complaint", "credit"] as const) {
        expect(Number.isFinite(p.score[dim]), `provider.score.${dim}`).toBe(true);
        expect(p.score[dim]).toBeGreaterThanOrEqual(0);
        expect(p.score[dim]).toBeLessThanOrEqual(100);
      }
      expect(Number.isFinite(p.credit), "provider.credit").toBe(true);
      expect(p.status, "provider.status 是中文标签").toBeTruthy();
    }
    for (const i of items.slice(0, 10)) {
      expect(i.id).toBeTruthy();
      expect(i.name).toBeTruthy();
      expect(Number.isFinite(i.price), "item.price 必须是数字（元）").toBe(true);
      expect(i.cat, "item.cat 是六助中文标签").toBeTruthy();
    }
    for (const c of caregivers.slice(0, 10)) {
      expect(c.id).toBeTruthy();
      expect(c.name).toBeTruthy();
      expect(c.provider, "caregiver.provider 必须解析出服务商名").toBeTruthy();
      expect(c.cert, "caregiver.cert 必须解析出等级中文").toBeTruthy();
      expect(Array.isArray(c.skills), "caregiver.skills 必须是数组（页面 .slice()）").toBe(true);
    }
  });

  it("工单能解析到老人与服务项目（外键真的对得上）", () => {
    const { elders, orders, items } = adaptSnapshot(snapshot as never, "2026-12-14");
    const elderIds = new Set(elders.map((e) => e.id));
    const itemIds = new Set(items.map((i) => i.id));
    const sample = orders.slice(0, 50);
    const unresolvedElders = sample.filter((o) => o.elderId && !elderIds.has(o.elderId));
    const unresolvedItems = sample.filter((o) => o.itemId && !itemIds.has(o.itemId));
    expect(unresolvedElders.map((o) => o.id)).toEqual([]);
    expect(unresolvedItems.map((o) => o.id)).toEqual([]);
  });

  it("金额单位已从「分」换成「元」（量级合理）", () => {
    const { orders } = adaptSnapshot(snapshot as never, "2026-12-14");
    const amounts = orders.map((o) => o.amount).filter((n) => n > 0);
    expect(amounts.length).toBeGreaterThan(0);
    // 居家养老单笔 10~2000 元；若忘换算会是这个数 ×100
    expect(Math.min(...amounts)).toBeGreaterThan(1);
    expect(Math.max(...amounts)).toBeLessThan(10000);
  });

  it("价格规则版本取到最新一条", () => {
    const { ruleVersion } = adaptSnapshot(snapshot as never, "2026-12-14");
    expect(ruleVersion).not.toBe("—");
    expect(ruleVersion.length).toBeGreaterThan(0);
  });
});

live("统计接口契约", () => {
  it("/stats/overview 的计数与 /all 行数一致", async () => {
    const overview = await get<{
      today: string;
      elder: { total: number; in_service: number };
      order: {
        total: number;
        unpaid: number;
        by_status: { status: number; label: string; count: number }[];
      };
      alert: { total: number; open: number; overtime: number };
      week: { labels: string[]; counts: number[] };
      pending_settle: number;
    }>("/eldercare/stats/overview");

    const elders = await get<unknown[]>("/eldercare/elder/all");
    const orders = await get<unknown[]>("/eldercare/order/all");

    expect(overview.elder.total).toBe(elders.length);
    expect(overview.order.total).toBe(orders.length);
    expect(overview.elder.in_service).toBeLessThanOrEqual(overview.elder.total);

    // 7 天折线图：labels / counts 必须等长，页面按下标配对
    expect(overview.week.labels).toHaveLength(7);
    expect(overview.week.counts).toHaveLength(7);
    expect(overview.week.labels.every((l) => /^\d{2}-\d{2}$/.test(l))).toBe(true);

    // 状态分组的 count 之和不应超过总数（软删除/多状态口径可能不等，只校验上界）
    const byStatusTotal = overview.order.by_status.reduce((a, r) => a + r.count, 0);
    expect(byStatusTotal).toBeLessThanOrEqual(overview.order.total);
    expect(overview.order.by_status.every((r) => r.label.length > 0)).toBe(true);
  });

  it("/stats/settle 按月返回服务商行，金额是「分」", async () => {
    const settle = await get<{
      month: string;
      totals: { orders: number; amount: number; subsidy: number; self: number };
      rows: {
        provider_id: string;
        provider_name: string;
        orders: number;
        amount: number;
        subsidy: number;
        self: number;
        status: string;
      }[];
    }>("/eldercare/stats/settle?month=2026-01");

    expect(settle.month).toBe("2026-01");
    expect(settle.rows.length).toBeGreaterThan(0);
    for (const row of settle.rows) {
      expect(row.provider_name, "结算行必须有服务商名").toBeTruthy();
      expect(["已对账", "待对账", "差异挂起"]).toContain(row.status);
      // 分是整数，元会有小数
      expect(Number.isInteger(row.amount), "amount 必须是整数分").toBe(true);
      expect(row.subsidy + row.self).toBe(row.amount);
    }
    // totals 是各行求和（页面直接展示合计）
    const sum = settle.rows.reduce((a, r) => a + r.amount, 0);
    expect(settle.totals.amount).toBe(sum);
    expect(settle.totals.orders).toBe(settle.rows.reduce((a, r) => a + r.orders, 0));
    // 按金额降序（后端承诺的排序）
    const amounts = settle.rows.map((r) => r.amount);
    expect([...amounts].sort((a, b) => b - a)).toEqual(amounts);
  });

  it("/stats/reconcile 四项勾稽齐全", async () => {
    const data = await get<{
      month: string;
      checks: {
        key: string;
        label: string;
        total: number;
        passed: number;
        failed: number;
        ok: boolean;
      }[];
      discrepancies: unknown[];
    }>("/eldercare/stats/reconcile?month=2026-03");
    expect(data.month).toBe("2026-03");
    expect(data.checks.map((c) => c.key).sort()).toEqual([
      "bill_vs_order",
      "order_amount",
      "payment_vs_bill",
      "subsidy_vs_order",
    ]);
    for (const c of data.checks) {
      expect(c.total).toBe(c.passed + c.failed);
      expect(c.ok).toBe(c.failed === 0);
      expect(c.label.length).toBeGreaterThan(0);
    }
  });

  it("/stats/report 按自然月分桶且分类标签齐全", async () => {
    const data = await get<{
      start: string;
      end: string;
      order: {
        total: number;
        amount: number;
        by_category: { category: number; label: string; count: number; amount: number }[];
        by_status: unknown[];
      };
      alert: { total: number; avg_response_minutes: number };
      provider: { provider_name: string; score: number; orders: number }[];
      months: { month: string; orders: number; amount: number }[];
    }>("/eldercare/stats/report?start=2026-01-01&end=2026-03-31");

    expect(data.start).toBe("2026-01-01");
    expect(data.end).toBe("2026-03-31");
    expect(data.months.map((m) => m.month)).toEqual(["2026-01", "2026-02", "2026-03"]);
    expect(data.months.reduce((a, m) => a + m.orders, 0)).toBe(data.order.total);
    for (const c of data.order.by_category) expect(c.label.length).toBeGreaterThan(0);
    expect(data.provider.every((p) => p.provider_name.length > 0)).toBe(true);
    // 按工单数降序
    const counts = data.provider.map((p) => p.orders);
    expect([...counts].sort((a, b) => b - a)).toEqual(counts);
  });

  it("月度参数缺省/非法时给出可读错误而不是 500", async () => {
    const missing = await fetch(`${BASE}/eldercare/stats/settle`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    expect(missing.status).toBe(422);
    const bad = await fetch(`${BASE}/eldercare/stats/reconcile?month=2026-13`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    const body = (await bad.json()) as { code: number; msg: string };
    expect(bad.status).toBeLessThan(500);
    expect(body.code).not.toBe(0);
    expect(body.msg.length).toBeGreaterThan(0);
  });

  it("未带 token 的请求被拒绝", async () => {
    const resp = await fetch(`${BASE}/eldercare/stats/overview`);
    expect(resp.status).toBeGreaterThanOrEqual(401);
    expect(resp.status).toBeLessThan(404);
  });
});
