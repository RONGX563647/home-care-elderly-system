/**
 * 居家养老业务域 —— 通用 CRUD 请求基类。
 *
 * 21 个模块的接口形态完全一致（由后端 `gen_modules.py` 统一生成）：
 *
 * - `GET  /eldercare/<slug>/list`            分页（page_no / page_size / keyword / 等值过滤）
 * - `GET  /eldercare/<slug>/all`             全量（仅过滤字段，无分页）
 * - `GET  /eldercare/<slug>/detail/{id}`     按主键
 * - `GET  /eldercare/<slug>/detail-by-code/{code}` 按业务码（仅部分模块）
 * - `POST /eldercare/<slug>/create`          创建（201）
 * - `PUT  /eldercare/<slug>/update/{id}`     更新
 * - `DELETE /eldercare/<slug>/delete`        body `number[]`
 * - `PATCH /eldercare/<slug>/restore`        body `number[]`
 *
 * 这里把差异收敛成参数（业务码字段名 + 是否有 detail-by-code），
 * 各模块文件只做 `createEldercareApi<T>({...})` 声明。
 */
import type { AxiosResponse } from "axios";
import { request, type ExtendedRequestConfig } from "@utils";
import type { EldercareFilterQuery, EldercarePageQuery } from "./types";

/** 统一的请求返回类型 */
export type EldercareResponse<T> = Promise<AxiosResponse<ApiResponse<T>>>;

export interface EldercareModuleOptions {
  /** 后端路由前缀（不含 `/eldercare`），如 `service-item` */
  path: string;
  /** 业务码字段名；不传表示该模块没有 `detail-by-code` 接口 */
  codeField?: string;
}

/** 请求选项：`silent` 用于「后端可能尚未就绪」的水合场景，抑制全局错误提示 */
export interface EldercareRequestOptions {
  /**
   * 不弹全局错误提示（仍会 reject）。
   *
   * 数据水合是一组并行请求，后端整体不可用时如果逐个提示，用户会连收十几条
   * 相同错误；页面本身会自动回落到示范数据，只需要在控制台留一条 warn。
   */
  silent?: boolean;
}

export interface EldercareApi<T> {
  /** 后端路由前缀，供调用方拼接特殊接口（如 `/stats`）使用 */
  readonly path: string;
  list(
    query?: EldercarePageQuery,
    options?: EldercareRequestOptions
  ): EldercareResponse<PageResult<T>>;
  all(query?: EldercareFilterQuery, options?: EldercareRequestOptions): EldercareResponse<T[]>;
  detail(id: number): EldercareResponse<T>;
  detailByCode(code: string): EldercareResponse<T>;
  create(body: Partial<T>): EldercareResponse<T>;
  update(id: number, body: Partial<T>): EldercareResponse<T>;
  delete(ids: number[]): EldercareResponse<null>;
  restore(ids: number[]): EldercareResponse<null>;
}

/**
 * 创建一个模块的 CRUD 接口集合。
 *
 * `detailByCode` 在未声明 `codeField` 时也会存在，但调用会直接 reject ——
 * 这样类型上不需要区分「有/无业务码」两套接口，避免调用方到处做可选链；
 * 真正误用时能在控制台立刻看到原因，而不是静默 404。
 */
export function createEldercareApi<T>(options: EldercareModuleOptions): EldercareApi<T> {
  const { path, codeField } = options;
  const API_PATH = `/eldercare/${path}`;

  /** 合并请求配置（silent → showErrorMessage: false） */
  const withOptions = (
    config: ExtendedRequestConfig,
    options?: EldercareRequestOptions
  ): ExtendedRequestConfig => (options?.silent ? { ...config, showErrorMessage: false } : config);

  return {
    path: API_PATH,

    list(query, requestOptions) {
      return request<ApiResponse<PageResult<T>>>(
        withOptions(
          {
            url: `${API_PATH}/list`,
            method: "get",
            params: query,
          },
          requestOptions
        )
      );
    },

    all(query, requestOptions) {
      return request<ApiResponse<T[]>>(
        withOptions(
          {
            url: `${API_PATH}/all`,
            method: "get",
            params: query,
          },
          requestOptions
        )
      );
    },

    detail(id) {
      return request<ApiResponse<T>>({
        url: `${API_PATH}/detail/${id}`,
        method: "get",
      });
    },

    detailByCode(code) {
      if (!codeField) {
        return Promise.reject(new Error(`${API_PATH} 未声明业务码字段，不支持 detail-by-code`));
      }
      return request<ApiResponse<T>>({
        url: `${API_PATH}/detail-by-code/${encodeURIComponent(code)}`,
        method: "get",
      });
    },

    create(body) {
      return request<ApiResponse<T>>({
        url: `${API_PATH}/create`,
        method: "post",
        data: body,
      });
    },

    update(id, body) {
      return request<ApiResponse<T>>({
        url: `${API_PATH}/update/${id}`,
        method: "put",
        data: body,
      });
    },

    delete(ids) {
      return request<ApiResponse<null>>({
        url: `${API_PATH}/delete`,
        method: "delete",
        data: ids,
      });
    },

    restore(ids) {
      return request<ApiResponse<null>>({
        url: `${API_PATH}/restore`,
        method: "patch",
        data: ids,
      });
    },
  };
}
