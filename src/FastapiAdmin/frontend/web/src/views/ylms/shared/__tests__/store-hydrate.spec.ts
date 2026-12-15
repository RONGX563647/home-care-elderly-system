/**
 * 居家养老管理端 · 后端数据水合（store.hydrateFromBackend）行为单测
 *
 * `shared/remote.ts` 的适配层已有 45 条单测，但真正决定「页面会不会白屏」的是
 * store 里的水合编排：拉取 → 判空 → 整体替换 → 失败回落。这里用 `vi.mock` 替换
 * 接口层，断言四条对外承诺：
 *
 * 1. 后端有数据 → 业务数组被整体替换，`dataSource = "remote"`；
 * 2. 后端能连通但业务库为空 → **保留演示数据**（否则 10 个页面全部变成空数组）；
 * 3. 任一接口失败 → 保留演示数据、不抛异常，`dataSource` 回到 `"seed"`；
 * 4. 并发/重复调用只发一轮请求（页面外壳 10 个实例依次挂载）。
 */
import { beforeEach, describe, expect, it, vi } from "vitest";

/** 构造一个「一切为空」的接口返回，测试里按需覆盖具体模块 */
const emptyResponse = () => Promise.resolve({ data: { data: [] } } as never);

/** 每个接口各自独立，避免测试间互相污染；`vi.hoisted` 保证 factory 能看到这些桩 */
const api = vi.hoisted(() => {
  const mod = () => ({
    all: vi.fn(() => Promise.resolve({ data: { data: [] } })),
    list: vi.fn(() => Promise.resolve({ data: { data: { items: [] } } })),
    detail: vi.fn(),
    detailByCode: vi.fn(),
    create: vi.fn(),
    update: vi.fn(),
    delete: vi.fn(),
    restore: vi.fn(),
    path: "",
  });
  return {
    module: mod,
    CommunityAPI: mod(),
    ElderAPI: mod(),
    FamilyAPI: mod(),
    AddressAPI: mod(),
    AssessmentAPI: mod(),
    DeviceAPI: mod(),
    AlertAPI: mod(),
    ProviderAPI: mod(),
    CaregiverAPI: mod(),
    ServiceItemAPI: mod(),
    PriceRuleAPI: mod(),
    OrderAPI: mod(),
    OrderLogAPI: mod(),
    BillAPI: mod(),
    SubsidyAPI: mod(),
    ComplaintAPI: mod(),
    VisitAPI: mod(),
    CreditAPI: mod(),
    AuditAPI: { list: vi.fn(() => Promise.resolve({ data: { data: { items: [] } } })) },
    StatsAPI: { overview: vi.fn(), settle: vi.fn(), reconcile: vi.fn(), report: vi.fn() },
  };
});

vi.mock("@/api/module_eldercare", () => api);

/** 任意接口设为成功返回指定数组 */
function reply<T>(target: { all: ReturnType<typeof vi.fn> }, rows: T[]) {
  target.all.mockImplementation(() => Promise.resolve({ data: { data: rows } } as never));
}

describe("hydrateFromBackend", () => {
  beforeEach(async () => {
    vi.resetModules();
    for (const key of Object.keys(api)) {
      const target = api[key as keyof typeof api] as { all?: ReturnType<typeof vi.fn> };
      if (key === "module") continue;
      if (target.all) target.all.mockReset();
      if (target.all) target.all.mockImplementation(emptyResponse);
    }
    api.AuditAPI.list.mockReset();
    api.AuditAPI.list.mockImplementation(() =>
      Promise.resolve({ data: { data: { items: [] } } } as never)
    );
  });

  it("后端有数据时整体替换并标记为 remote", async () => {
    reply(api.ElderAPI, [{ id: 1, elder_id: "310101000001", name: "李桂英" }]);
    reply(api.OrderAPI, [{ id: 1, order_id: "SO1", order_status: 0 }]);
    reply(api.ProviderAPI, [{ id: 1, provider_id: "P00310000", provider_name: "康乐服务社" }]);
    reply(api.ServiceItemAPI, [{ id: 1, item_id: "SI000001", item_name: "助浴" }]);

    const store = await import("../store");
    const ok = await store.hydrateFromBackend();

    expect(ok).toBe(true);
    expect(store.dataSource.value).toBe("remote");
    expect(store.ylms.elders.length).toBeGreaterThan(0);
    expect(store.ylms.elders[0]?.id).toBe("310101000001");
  });

  it("后端可连通但业务库为空时保留演示数据（不白屏）", async () => {
    const store = await import("../store");
    const before = store.ylms.elders.length;
    expect(before).toBeGreaterThan(0); // 种子数据本身非空

    const ok = await store.hydrateFromBackend();

    expect(ok).toBe(false);
    expect(store.dataSource.value).toBe("seed");
    // 四个核心表都返回 []，绝不能把种子数组替换成空数组
    expect(store.ylms.elders.length).toBe(before);
    expect(store.ylms.orders.length).toBeGreaterThan(0);
    expect(store.ylms.providers.length).toBeGreaterThan(0);
  });

  it("接口失败时回落种子数据且不抛异常", async () => {
    api.ElderAPI.all.mockImplementation(() => Promise.reject(new Error("network down")));

    const store = await import("../store");
    const before = store.ylms.elders.length;

    await expect(store.hydrateFromBackend()).resolves.toBe(false);
    expect(store.dataSource.value).toBe("seed");
    expect(store.ylms.elders.length).toBe(before);
  });

  it("并发调用只发一轮请求", async () => {
    reply(api.ElderAPI, [{ id: 1, elder_id: "310101000001", name: "李桂英" }]);
    reply(api.OrderAPI, [{ id: 1, order_id: "SO1", order_status: 0 }]);
    reply(api.ProviderAPI, [{ id: 1, provider_id: "P00310000", provider_name: "康乐服务社" }]);
    reply(api.ServiceItemAPI, [{ id: 1, item_id: "SI000001", item_name: "助浴" }]);

    const store = await import("../store");
    // 10 个页面外壳同时挂载
    const results = await Promise.all(Array.from({ length: 10 }, () => store.hydrateFromBackend()));

    expect(results.every(Boolean)).toBe(true);
    expect(api.ElderAPI.all).toHaveBeenCalledTimes(1);
    expect(api.OrderAPI.all).toHaveBeenCalledTimes(1);
  });

  it("重置守卫后可以重新拉取", async () => {
    const store = await import("../store");
    await store.hydrateFromBackend();
    store.resetHydrationGuard();
    await store.hydrateFromBackend();
    expect(api.ElderAPI.all).toHaveBeenCalledTimes(2);
  });
});
