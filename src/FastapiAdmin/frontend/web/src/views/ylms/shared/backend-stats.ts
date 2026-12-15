/**
 * 居家养老管理端 · 后端统计接口的薄封装
 *
 * 与业务数据水合（`store.ts` 的 `hydrateFromBackend`）互不依赖：
 * - 页面只在 `isRemote` 为真时调用，避免演示模式下多打一轮无意义请求；
 * - 任一接口失败（后端未部署 / 权限不足 / 返回空）一律返回 `null`，不抛异常，
 *   调用方保留原有演示内容即可，不需要 try/catch；
 * - 金额口径与 DTO 一致：接口返回「分」，展示前用 `fenToYuan` 转「元」。
 */
import { StatsAPI, type EldercareResponse } from "@/api/module_eldercare";
import type {
  StatsOverview,
  StatsReconcile,
  StatsReport,
  StatsSettle,
} from "@/api/module_eldercare/types";

/** 统计请求统一静默：失败时页面继续展示现有内容，不弹全局错误提示 */
const SILENT = { silent: true } as const;

/** 统一解包 `AxiosResponse<ApiResponse<T>>`；任何异常或空载荷都返回 null */
async function unwrap<T>(call: () => EldercareResponse<T>): Promise<T | null> {
  try {
    const resp = await call();
    return resp.data?.data ?? null;
  } catch {
    return null;
  }
}

/** 总览指标（失败返回 null） */
export function loadOverview(silent = true): Promise<StatsOverview | null> {
  return unwrap(() => StatsAPI.overview({ silent }));
}

/** 结算汇总（失败返回 null） */
export function loadSettle(month: string): Promise<StatsSettle | null> {
  return unwrap(() => StatsAPI.settle(month, SILENT));
}

/** 对账结果（失败返回 null） */
export function loadReconcile(month: string): Promise<StatsReconcile | null> {
  return unwrap(() => StatsAPI.reconcile(month, SILENT));
}

/** 运营报表（失败返回 null） */
export function loadReport(start: string, end: string): Promise<StatsReport | null> {
  return unwrap(() => StatsAPI.report(start, end, SILENT));
}

// ──────── 纯格式化（无副作用，便于单测） ────────

/** 分 → 元（四舍五入到分，结果最多 2 位小数） */
export function fenToYuan(fen?: number | null): number {
  return Math.round(Number(fen ?? 0)) / 100;
}

/** 占比：`part / total` 的百分比文本，分母非正时返回占位符 */
export function pct(part?: number | null, total?: number | null): string {
  const t = Number(total ?? 0);
  if (!Number.isFinite(t) || t <= 0) return "—";
  return `${((Number(part ?? 0) / t) * 100).toFixed(1)}%`;
}

const pad2 = (n: number) => String(n).padStart(2, "0");

/** 报表区间选择（与报表页下拉一致） */
export type ReportPeriod = "month" | "quarter" | "year";

/**
 * 报表周期 → `[start, end]`（均为 `YYYY-MM-DD`，含端点）。
 *
 * 以演示时钟 `today` 为基准，保证与页面上的示范数据同一天，不随浏览器日期漂移。
 * `today` 非法时回落到真实当天。
 */
export function periodRange(period: ReportPeriod, today: string): [string, string] {
  const raw = /^\d{4}-\d{2}-\d{2}/.test(today)
    ? today.slice(0, 10)
    : new Date().toISOString().slice(0, 10);
  const year = Number(raw.slice(0, 4));
  const month = Number(raw.slice(5, 7));
  if (period === "year") return [`${year}-01-01`, raw];
  if (period === "quarter") {
    const firstMonth = Math.floor((month - 1) / 3) * 3 + 1;
    return [`${year}-${pad2(firstMonth)}-01`, raw];
  }
  return [`${year}-${pad2(month)}-01`, raw];
}
