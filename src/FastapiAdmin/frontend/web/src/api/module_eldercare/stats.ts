/**
 * 居家养老 —— 统计接口。
 *
 * 后端契约（与 CRUD 模块同信封 `ApiResponse<T>`）：
 * - `GET /eldercare/stats/overview`                    总览
 * - `GET /eldercare/stats/settle?month=YYYY-MM`        结算汇总
 * - `GET /eldercare/stats/reconcile?month=YYYY-MM`     对账结果
 * - `GET /eldercare/stats/report?start=&end=`          运营报表
 *
 * 这些接口由后端并行实现；前端在调用失败时按「保留演示数据」处理（见
 * `shared/store.ts` 的 `hydrateFromBackend`），不做任何本地推算兜底。
 */
import { request } from "@utils";
import type { EldercareRequestOptions } from "./base";
import type { StatsOverview, StatsReconcile, StatsReport, StatsSettle } from "./types";

const API_PATH = "/eldercare/stats";

/** 统一的请求选项合并（silent → 不弹全局错误提示） */
const silent = (options?: EldercareRequestOptions) =>
  options?.silent ? { showErrorMessage: false } : {};

export const StatsAPI = {
  overview(options?: EldercareRequestOptions) {
    return request<ApiResponse<StatsOverview>>({
      url: `${API_PATH}/overview`,
      method: "get",
      ...silent(options),
    });
  },

  settle(month: string, options?: EldercareRequestOptions) {
    return request<ApiResponse<StatsSettle>>({
      url: `${API_PATH}/settle`,
      method: "get",
      params: { month },
      ...silent(options),
    });
  },

  reconcile(month: string, options?: EldercareRequestOptions) {
    return request<ApiResponse<StatsReconcile>>({
      url: `${API_PATH}/reconcile`,
      method: "get",
      params: { month },
      ...silent(options),
    });
  },

  report(start: string, end: string, options?: EldercareRequestOptions) {
    return request<ApiResponse<StatsReport>>({
      url: `${API_PATH}/report`,
      method: "get",
      params: { start, end },
      ...silent(options),
    });
  },
};

export default StatsAPI;
