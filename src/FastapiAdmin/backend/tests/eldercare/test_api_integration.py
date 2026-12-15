"""接口集成契约测试 —— ``/all``、``detail-by-code``、分页信封与统计月份边界。

与 ``test_api_http.py`` 的分工
=============================
``test_api_http.py`` 用一两个模块验证「一条完整 CRUD 链路」的信封、权限与
错误翻译；本文件补的是**横向覆盖**，盯住三类最容易静默回归、而且一回归就让
前端整页空白的地方：

1. **21 个模块的 ``/all`` 形态一致**。web 后台的通用 CRUD 基类
   （``frontend/web/src/api/module_eldercare/base.ts``）用同一个函数为所有模块
   生成请求，页面在首屏水合时逐个调用 ``all()`` 并直接把它当数组用
   （``views/ylms/shared/store.ts``）。只要某个模块返回了分页信封或别的结构，
   那个模块的列表、下拉框与关联选择器会一起空掉，而接口本身仍是 200。
2. **``detail-by-code`` 只有 12 个模块有**。哪些模块具备这个接口由路由实际注册
   情况自动发现，不在这里抄一份名单 —— 这样第 22 个模块加进来时，测试会自动
   把它纳入覆盖，而不是悄悄漏测。
3. **响应形状**：``PageResult`` 的五个键名与信封的五个字段都是前端硬编码读取的，
   多一个少一个都不行，因此用 ``set(...) == {...}`` 精确比对。

为什么 404 与 405 的区分对前端重要
==================================
- **405** 表示「路径存在，但方法不对」：axios 拦截器会提示「请求方法不允许」，
  调用方会倾向于按「接口存在、只是用错动词」去重试或上报；
- **404** 表示「这个能力根本没有」：``base.ts`` 的 ``detailByCode`` 在模块未声明
  ``codeField`` 时主动 reject，页面据此**隐藏**「按编码查看」入口。

若某个无业务码模块误把 ``detail-by-code`` 路由复制过来（生成器最典型的串味），
返回 404 才能让前端把它当「未实现」；返回 200/500 都会被当成接口可用或服务端
故障，错误提示与入口显隐就全错位了。因此这里对 9 个无业务码模块逐一断言
**404 且不是 405**。

统计接口只补 ``test_api_http.py`` 没覆盖的部分
=============================================
空库形态、月份格式校验、反向区间已有测试；这里补「**有数据时**的月份截断与
区间边界」—— 空库下任何过滤都返回 0，看不出 ``WHERE plan_time BETWEEN ...``
是否真的生效。
"""

from __future__ import annotations

import re
from datetime import datetime

import pytest
from factories import (
    make_community,
    make_order_graph,
    make_service_item,
    order_payload,
)
from fastapi.encoders import jsonable_encoder
from httpx import ASGITransport, AsyncClient

from app.config.setting import settings
from app.core.dependencies import db_getter, get_current_user
from app.modules.eldercare import ELDERCARE_ROUTERS

BASE = "/eldercare"

#: 统计模块没有 ``/all`` / ``detail-by-code``，也不是 CRUD 模块，横向覆盖时排除。
STATS_SLUG = "stats"


def _slug_of(router) -> str:
    """路由前缀 ``/service-item`` → ``service-item``。"""
    return router.prefix.strip("/")


#: 自动发现的 CRUD 模块清单。第 22 个模块注册进 ``ELDERCARE_ROUTERS`` 后自动纳入。
MODULE_SLUGS: tuple[str, ...] = tuple(
    sorted(_slug_of(router) for router in ELDERCARE_ROUTERS if _slug_of(router) != STATS_SLUG)
)

#: slug → 业务码字段名；只收录真正注册了 ``detail-by-code/{code}`` 的模块。
DETAIL_CODE_FIELDS: dict[str, str] = {}
for _router in ELDERCARE_ROUTERS:
    for _route in _router.routes:
        _match = re.search(r"/detail-by-code/\{(\w+)\}", _route.path)
        if _match:
            DETAIL_CODE_FIELDS[_slug_of(_router)] = _match.group(1)

CODE_MODULES: tuple[str, ...] = tuple(sorted(DETAIL_CODE_FIELDS))
CODELESS_MODULES: tuple[str, ...] = tuple(slug for slug in MODULE_SLUGS if slug not in DETAIL_CODE_FIELDS)

#: 信封的五个字段 —— 与 ``app.common.response.ResponseSchema`` 一一对应。
ENVELOPE_KEYS = {"code", "msg", "data", "status_code", "success"}
#: 分页结果的五个键 —— 与前端 ``PageResult`` 一一对应。
PAGE_RESULT_KEYS = {"page_no", "page_size", "total", "has_next", "items"}


# ── 夹具与断言工具（与 test_api_http.py 同款，不打服务、复用内存库） ──────


@pytest.fixture
def quiet_settings():
    """关掉操作日志与演示模式拦截，结束后原样恢复。"""
    recorded = settings.OPERATION_RECORD_METHOD
    demo = settings.DEMO_ENABLE
    settings.OPERATION_RECORD_METHOD = []
    settings.DEMO_ENABLE = False
    try:
        yield
    finally:
        settings.OPERATION_RECORD_METHOD = recorded
        settings.DEMO_ENABLE = demo


@pytest.fixture(scope="module")
def app():
    """整个文件共用一个应用实例。

    ``create_app()`` 只负责挂路由与异常处理器，与本测试无关的状态都在请求期
    才读取；``dependency_overrides`` 也是每次请求动态查表，因此按测试替换
    覆盖项即可。21 个模块 × 2 组参数化如果各自建一次应用，光是重复构造
    就会占掉本文件一半运行时间。
    """
    from app import create_app

    return create_app()


@pytest.fixture
async def client(app, db, auth, quiet_settings):
    """应用内 ASGI 客户端；认证与数据库依赖换成测试夹具。"""

    async def _override_auth():
        return auth

    async def _override_db():
        yield db

    app.dependency_overrides[get_current_user] = _override_auth
    app.dependency_overrides[db_getter] = _override_db
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            yield c
    finally:
        app.dependency_overrides.pop(get_current_user, None)
        app.dependency_overrides.pop(db_getter, None)


def _ok(resp, *, status: int = 200) -> dict:
    """校验成功信封（字段集合精确匹配）并返回整个 body。"""
    assert resp.status_code == status, resp.text
    body = resp.json()
    assert set(body) == ENVELOPE_KEYS, body
    assert body["success"] is True, body
    assert body["code"] == 0, body
    assert body["status_code"] == status, body
    assert isinstance(body["msg"], str) and body["msg"], body
    return body


def _error(resp, *, status: int) -> dict:
    """校验错误信封的 HTTP 状态码、success 与 status_code 一致。"""
    assert resp.status_code == status, resp.text
    body = resp.json()
    assert body["success"] is False, body
    assert body["status_code"] == status, body
    assert body["code"] != 0, body
    return body


async def _create_order(
    client: AsyncClient,
    *,
    order_id: str = "2026010100000001",
    plan_time: datetime = datetime(2026, 1, 2, 9, 0),
    provider_id: str | None = None,
    caregiver_id: str | None = None,
) -> dict:
    """经 HTTP 建一张工单（走完整校验与轨迹副作用），返回 data。"""
    payload = order_payload(
        order_id=order_id,
        plan_time=plan_time,
        provider_id=provider_id,
        caregiver_id=caregiver_id,
    )
    return _ok(await client.post(f"{BASE}/order/create", json=jsonable_encoder(payload)))["data"]


# ── 自动发现的合理性：发现清单不能为空，也不能把有码模块漏掉 ───────────


def test_module_discovery_is_consistent() -> None:
    """模块清单来自路由注册表；分类必须覆盖全部模块且两组互斥。

    这里**不写死 21 / 12 / 9**：第 22 个模块加进来时，该测试应继续通过，
    而不是逼着维护者回来改数字。真正需要防的是「发现逻辑失效后参数化空跑」。
    """
    assert len(MODULE_SLUGS) == len(ELDERCARE_ROUTERS) - 1, MODULE_SLUGS
    assert MODULE_SLUGS, "没有发现任何 CRUD 模块，参数化测试会空跑"
    assert set(CODE_MODULES).isdisjoint(CODELESS_MODULES)
    assert set(CODE_MODULES) | set(CODELESS_MODULES) == set(MODULE_SLUGS)


# ── /all：每个模块都必须是裸数组 ─────────────────────────────────


@pytest.mark.parametrize("slug", MODULE_SLUGS)
async def test_all_returns_plain_array(client, slug: str) -> None:
    """``/all`` 的 data 必须是数组，而不是 ``{items,total,...}`` 分页信封。

    前端把 ``all()`` 的返回值直接 ``.map()``/``.length``；一旦这里退回分页结构，
    该模块的下拉选项与水合数据会静默变成空数组（200 但页面空白）。
    """
    body = _ok(await client.get(f"{BASE}/{slug}/all"))
    assert isinstance(body["data"], list), body
    assert body["data"] == [] or isinstance(body["data"][0], dict), body


async def test_all_ignores_pagination_params(client, db, auth) -> None:
    """``/all`` 没有分页参数：即便调用方误传 page/page_size，也必须返回全部行。

    通用请求基类会把同一个 query 对象发给 ``list`` 与 ``all``；若 ``/all`` 将来
    接受了 ``page_size``，选择器里只会出现第一页的 10 条，且没有任何报错。
    """
    for seq in range(1, 4):
        await make_community(db, auth, community_id=f"310101010{seq}")
    body = _ok(await client.get(f"{BASE}/community/all", params={"page_no": 2, "page_size": 1}))
    assert len(body["data"]) == 3, body
    assert {row["community_id"] for row in body["data"]} == {
        "3101010101",
        "3101010102",
        "3101010103",
    }


async def test_all_eq_filter_narrows(client, db, auth) -> None:
    """``q: eq`` 字段（这里用业务码 community_id）必须真的进 SQL。"""
    await make_community(db, auth, community_id="3101010101", community_name="甲社区")
    await make_community(db, auth, community_id="3101010102", community_name="乙社区")
    await make_community(db, auth, community_id="3101010103", community_name="丙社区")

    body = _ok(await client.get(f"{BASE}/community/all", params={"community_id": "3101010102"}))
    assert len(body["data"]) == 1, body
    assert body["data"][0]["community_name"] == "乙社区"

    body = _ok(await client.get(f"{BASE}/community/all", params={"community_id": "3101019999"}))
    assert body["data"] == []


async def test_all_between_filter_narrows(client, db, auth) -> None:
    """数组形式的 ``created_time=[起, 止]`` 必须缩窄 ``/all`` 的结果。

    ``created_time`` / ``updated_time`` 由 ``EldercareQueryBase`` 声明成
    ``list[DateTimeStr]``，``search_to_dict`` 识别「键以 ``_time`` 结尾且值为
    二元数组」后转成 ``("between", [起, 止])``。

    这条用例验证的是 between **通路本身**是否真的翻译进了 SQL —— 端到端，
    不经过 Service 层。业务时间列（``plan_time`` 等）的同名通路见
    ``test_order_plan_time_range_narrows``。
    """
    for seq in range(1, 4):
        await make_community(db, auth, community_id=f"310101010{seq}")

    inside = _ok(
        await client.get(
            f"{BASE}/community/all",
            params={"created_time": ["2020-01-01 00:00:00", "2030-01-01 00:00:00"]},
        )
    )
    outside = _ok(
        await client.get(
            f"{BASE}/community/all",
            params={"created_time": ["2000-01-01 00:00:00", "2000-12-31 00:00:00"]},
        )
    )
    assert len(inside["data"]) == 3, inside
    assert outside["data"] == [], outside


async def test_order_plan_time_range_narrows(client, db, auth) -> None:
    """业务时间列 ``plan_time`` 的区间过滤必须真的过滤，且端点只给一个时报错。

    以前 ``plan_time`` 声明成标量 ``datetime``：一个 query string 键只能给一个
    值，``search_to_dict`` 产出 ``("between", <单个时间>)``，``_resolve_condition``
    只在值是二元组时才拼条件，于是**不报错、不过滤、返回全表** —— 调用方以为
    筛过了。现在字段是 ``list[datetime]``，并且端点数 ≠ 2 时直接 400。
    """
    await make_order_graph(db, auth)
    await _create_order(client, order_id="2026010100000001", plan_time=datetime(2026, 1, 3, 9, 0))
    await _create_order(client, order_id="2026020100000002", plan_time=datetime(2026, 2, 3, 9, 0))

    hit = _ok(
        await client.get(
            f"{BASE}/order/all",
            params={"plan_time": ["2026-01-01T00:00:00", "2026-01-31T23:59:59"]},
        )
    )
    assert [row["order_id"] for row in hit["data"]] == ["2026010100000001"], hit

    miss = _ok(
        await client.get(
            f"{BASE}/order/all",
            params={"plan_time": ["2030-01-01T00:00:00", "2030-12-31T23:59:59"]},
        )
    )
    assert miss["data"] == [], miss

    # 只给一个端点不能静默返回全表：区间需要两个端点，明确报错
    single = await client.get(f"{BASE}/order/all", params={"plan_time": "2026-01-01T00:00:00"})
    assert single.status_code == 400, single.text
    assert "两个值" in single.json()["msg"]


async def test_order_all_eq_filter_uses_business_code(client, db, auth) -> None:
    """换一张业务表再验一次 ``q: eq``：过滤列来自各模块自己的 QueryParam。"""
    await make_order_graph(db, auth)
    await _create_order(client, order_id="2026010100000001")
    await _create_order(client, order_id="2026010300000002", plan_time=datetime(2026, 1, 3, 9, 0))

    body = _ok(await client.get(f"{BASE}/order/all", params={"order_id": "2026010300000002"}))
    assert len(body["data"]) == 1, body
    assert body["data"][0]["order_id"] == "2026010300000002"


# ── 分页信封：每个模块的键集合必须精确 ───────────────────────────


@pytest.mark.parametrize("slug", MODULE_SLUGS)
async def test_list_page_result_keys_are_exact(client, slug: str) -> None:
    """``/list`` 的 data 必须恰好是 PageResult 的五个键。

    前端读取 ``data.items`` / ``data.total`` / ``data.has_next``；键名漂移
    （例如后端改成 ``list`` / ``count``）不会报错，只会让表格永远显示空。
    """
    data = _ok(await client.get(f"{BASE}/{slug}/list"))["data"]
    assert set(data) == PAGE_RESULT_KEYS, data
    assert isinstance(data["items"], list), data
    assert data["page_no"] == 1, data
    assert data["page_size"] == 10, data
    assert isinstance(data["total"], int), data
    assert isinstance(data["has_next"], bool), data


# ── detail-by-code：有业务码的模块 ───────────────────────────────


@pytest.mark.parametrize(
    ("slug", "code_field", "code"),
    [
        ("community", "community_id", "3101010101"),
        ("service-item", "item_id", "SI000001"),
        ("order", "order_id", "2026010100000001"),
    ],
)
async def test_detail_by_code_agrees_with_detail(client, db, auth, slug: str, code_field: str, code: str) -> None:
    """按业务码取到的行必须与按主键取到的行完全一致。

    三个样本覆盖三种路径参数命名（``community_id`` / ``item_id`` / ``order_id``），
    证明路由占位符与 Service 的 ``code_field`` 没有接错。
    """
    assert DETAIL_CODE_FIELDS[slug] == code_field

    if slug == "community":
        await make_community(db, auth, community_id=code)
    elif slug == "service-item":
        await make_service_item(db, auth, item_id=code)
    else:
        await make_order_graph(db, auth)
        await _create_order(client, order_id=code)

    by_code = _ok(await client.get(f"{BASE}/{slug}/detail-by-code/{code}"))["data"]
    assert by_code[code_field] == code, by_code
    by_id = _ok(await client.get(f"{BASE}/{slug}/detail/{by_code['id']}"))["data"]
    assert by_code == by_id


# ── detail-by-code：无业务码的模块必须是 404，且不是 405 ──────────


@pytest.mark.parametrize("slug", CODELESS_MODULES)
async def test_detail_by_code_absent_on_codeless_modules(client, slug: str) -> None:
    """无业务码模块的 ``detail-by-code`` 路径必须返回 404。

    为什么强调 404 而不是「只要不是 200 就行」：
    - 405 会告诉前端「路径在、方法不对」，触发与方法错误相关的提示与重试；
    - 500 会被当成服务端故障，触发告警；
    - 404 才表示「该模块不提供按编码查看」，前端据此隐藏入口
      （``base.ts`` 在未声明 ``codeField`` 时主动 reject）。
    """
    resp = await client.get(f"{BASE}/{slug}/detail-by-code/ANYCODE")
    assert resp.status_code != 405, f"{slug} 存在 detail-by-code 路径但方法不对，说明路由被误注册"
    body = _error(resp, status=404)
    assert isinstance(body["msg"], str) and body["msg"], body


# ── 统计：有数据时的月份截断与区间边界 ───────────────────────────


async def test_stats_settle_month_filter_with_rows(client, db, auth) -> None:
    """有结算行时，``/settle`` 必须按 ``month`` 截断，且合计与行一致。

    空库下任何月份都返回 0，无法证明 ``plan_time`` 的月份条件真的进了 SQL；
    这里在 1 月与 2 月各放一张已派单工单，再分别查两个月。
    """
    graph = await make_order_graph(db, auth)
    await _create_order(
        client,
        order_id="2026011500000001",
        plan_time=datetime(2026, 1, 15, 10, 0),
        provider_id=graph["provider_id"],
        caregiver_id=graph["caregiver_id"],
    )
    await _create_order(
        client,
        order_id="2026021500000001",
        plan_time=datetime(2026, 2, 15, 10, 0),
        provider_id=graph["provider_id"],
        caregiver_id=graph["caregiver_id"],
    )

    jan = _ok(await client.get(f"{BASE}/stats/settle", params={"month": "2026-01"}))["data"]
    assert jan["month"] == "2026-01"
    assert jan["totals"] == {"orders": 1, "amount": 1800, "subsidy": 1080, "self": 720}, jan
    assert len(jan["rows"]) == 1, jan
    assert jan["rows"][0]["provider_id"] == graph["provider_id"]
    assert jan["rows"][0]["orders"] == 1
    # 没有账单 → 全部已付或尚未出账，按设计文档口径为「已对账」
    assert jan["rows"][0]["status"] == "已对账"

    feb = _ok(await client.get(f"{BASE}/stats/settle", params={"month": "2026-02"}))["data"]
    assert feb["totals"] == {"orders": 1, "amount": 1800, "subsidy": 1080, "self": 720}, feb

    mar = _ok(await client.get(f"{BASE}/stats/settle", params={"month": "2026-03"}))["data"]
    assert mar["totals"] == {"orders": 0, "amount": 0, "subsidy": 0, "self": 0}, mar
    assert mar["rows"] == []


async def test_stats_reconcile_month_filter_with_rows(client, db, auth) -> None:
    """有数据时 ``/reconcile`` 的四项勾稽要按月份统计参与行数。

    空库下 ``total`` 全是 0，无法区分「条件写错」与「本来就没数据」；
    这里用 1 月 / 2 月各一张工单，验证 ``order_amount`` 的 ``total`` 按月变化。
    """
    await make_order_graph(db, auth)
    await _create_order(client, order_id="2026011500000001", plan_time=datetime(2026, 1, 15, 10, 0))
    await _create_order(client, order_id="2026021500000001", plan_time=datetime(2026, 2, 15, 10, 0))

    for month, expected in (("2026-01", 1), ("2026-02", 1), ("2026-03", 0)):
        data = _ok(await client.get(f"{BASE}/stats/reconcile", params={"month": month}))["data"]
        assert data["month"] == month
        assert [c["key"] for c in data["checks"]] == [
            "order_amount",
            "bill_vs_order",
            "payment_vs_bill",
            "subsidy_vs_order",
        ], data
        order_check = data["checks"][0]
        assert order_check["total"] == expected, data
        assert order_check["failed"] == 0 and order_check["ok"] is True, data
        assert data["discrepancies"] == [], data


async def test_stats_report_month_buckets_and_end_inclusive(client, db, auth) -> None:
    """``/report`` 的月度分桶与「截止日含当天」边界。

    - 跨两个月的区间必须产生两个 ``months`` 桶，各自只计本月的工单；
    - ``start=end=某天`` 时该天 00:00—23:59（本地）的工单都要计入 ——
      若截止边界用 ``< end`` 而不是 ``< end+1天``，单日查询会少一整天的数据。
    """
    await make_order_graph(db, auth)
    await _create_order(client, order_id="2026011500000001", plan_time=datetime(2026, 1, 15, 10, 0))
    await _create_order(client, order_id="2026021500000001", plan_time=datetime(2026, 2, 15, 10, 0))

    span = _ok(
        await client.get(f"{BASE}/stats/report", params={"start": "2026-01-01", "end": "2026-02-28"})
    )["data"]
    assert span["start"] == "2026-01-01" and span["end"] == "2026-02-28"
    assert span["order"]["total"] == 2, span
    assert [(m["month"], m["orders"]) for m in span["months"]] == [("2026-01", 1), ("2026-02", 1)], span

    one_day = _ok(
        await client.get(f"{BASE}/stats/report", params={"start": "2026-02-15", "end": "2026-02-15"})
    )["data"]
    assert one_day["order"]["total"] == 1, one_day
    assert [(m["month"], m["orders"]) for m in one_day["months"]] == [("2026-02", 1)], one_day
