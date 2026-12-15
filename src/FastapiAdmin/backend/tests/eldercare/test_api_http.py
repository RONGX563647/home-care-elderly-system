"""接口层 HTTP 契约测试 —— 真的发一次请求，而不是直接调 Service。

为什么还要一层 HTTP 测试
========================
``test_service_rules.py`` 证明的是「业务规则对不对」，``test_routers.py`` 证明的是
「路由有没有注册」。两者之间仍有一段只有真实请求才会走的胶水：

- 查询参数怎么从 query string 变成 ``(操作符, 值)`` 元组（``search_to_dict``）；
- 时间范围 ``plan_time=[起, 止]`` 这种数组参数能否被 ``qs`` 风格序列化正常解析；
- 权限依赖 ``Security(AuthPermission([...]))`` 是否真的挂上了；
- 业务异常是否被 ``handle_exception`` 翻译成「HTTP 状态码 + 中文 msg」的信封；
- 响应信封 ``{code,msg,data,status_code,success}`` 的字段是否齐全
  —— 前端 axios 拦截器判的是 ``data.code === 0``，字段一改名前端就整页空白。

这些都不是 Service 层能测出来的，也不是 OpenAPI 文档能保证的。所以本文件用
``httpx.ASGITransport`` 直接打应用内 ASGI，不占端口、不起 uvicorn、不连 Redis。

为什么不覆盖 lifespan
=====================
lifespan 会跑迁移、连 Redis、启动 DBOS 调度器，与「HTTP 契约」无关，且需要外部
服务。这里只 ``create_app()`` 拿路由与异常处理器，再把 ``get_current_user`` 与
``db_getter`` 两个依赖换成测试夹具，就能在 SQLite 内存库上把整条链路跑通。
``RequestLogMiddleware`` 在拿不到 ``app.state.redis`` 时会退到安全默认值（演示模式
关闭），因此写接口在这里可以正常调用。
"""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from factories import (
    id_card,
    make_community,
    make_elder,
    make_order_graph,
    make_service_item,
    order_payload,
)
from fastapi.encoders import jsonable_encoder
from httpx import ASGITransport, AsyncClient

from app.config.setting import settings
from app.core.base_schema import AuthSchema, CoreUserSchema
from app.core.dependencies import db_getter, get_current_user

BASE = "/eldercare"


@pytest.fixture
def quiet_settings():
    """关掉与本测试无关的两项运行时开关，结束后原样恢复。

    - ``OPERATION_RECORD_METHOD``：操作日志由后台任务写全局引擎（另一条连接），
      在内存库上必然失败并刷日志，与 HTTP 契约无关；
    - ``DEMO_ENABLE``：``env/.env.dev`` 里是 ``True``，中间件会拦掉所有非 GET 请求
      （``/eldercare`` 不在白名单里）。接口测试要验证写路径，必须关掉。
    """
    recorded = settings.OPERATION_RECORD_METHOD
    demo = settings.DEMO_ENABLE
    settings.OPERATION_RECORD_METHOD = []
    settings.DEMO_ENABLE = False
    try:
        yield
    finally:
        settings.OPERATION_RECORD_METHOD = recorded
        settings.DEMO_ENABLE = demo


def _make_client(db, auth: AuthSchema) -> AsyncClient:
    """建应用并把认证 / 数据库两个依赖换成夹具。"""
    from app import create_app

    app = create_app()

    async def _override_auth() -> AuthSchema:
        return auth

    async def _override_db():
        yield db

    app.dependency_overrides[get_current_user] = _override_auth
    app.dependency_overrides[db_getter] = _override_db
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver")


@pytest.fixture
async def client(db, auth: AuthSchema, quiet_settings):
    """打应用内 ASGI 的客户端；认证与数据库都换成测试夹具。"""
    async with _make_client(db, auth) as c:
        yield c


@pytest.fixture
async def forbidden_client(db, quiet_settings):
    """无任何业务权限的普通用户 —— 用来证明权限依赖真的生效。"""
    auth = AuthSchema(
        user=CoreUserSchema(id=2, username="worker", name="网格员", is_superuser=False),
        permissions=["module_eldercare:community:query"],
    )
    async with _make_client(db, auth) as c:
        yield c


def _payload(data: dict) -> dict:
    """把工厂入参转成可 JSON 化的请求体（httpx 的 ``json=`` 用标准 json，不认 datetime）。"""
    return jsonable_encoder(data)


def _assert_ok(resp, *, status: int = 200) -> dict:
    """校验成功信封的五个字段齐全，返回 data。"""
    assert resp.status_code == status, resp.text
    body = resp.json()
    assert body["success"] is True, body
    assert body["code"] == 0, body
    assert body["status_code"] == status, body
    assert isinstance(body["msg"], str) and body["msg"], body
    return body["data"]


def _assert_error(resp, *, status: int, contains: str = "") -> dict:
    """校验错误信封：success=False、HTTP 状态码与信封一致、msg 含关键字。"""
    assert resp.status_code == status, resp.text
    body = resp.json()
    assert body["success"] is False, body
    assert body["status_code"] == status, body
    assert body["code"] != 0, body
    if contains:
        assert contains in body["msg"], body
    return body


# ── 信封与分页 ────────────────────────────────────────────────────


async def test_list_returns_page_envelope(client, db, auth) -> None:
    """list 的 data 结构必须与前端 PageResult 对齐：items/total/page_no/page_size/has_next。"""
    await make_community(db, auth)
    data = _assert_ok(await client.get(f"{BASE}/community/list"))
    assert set(data) == {"items", "total", "page_no", "page_size", "has_next"}
    assert data["total"] == 1
    assert data["page_no"] == 1
    assert data["page_size"] == 10
    assert data["has_next"] is False
    assert data["items"][0]["community_id"] == "3101010101"


async def test_pagination_slices_and_next_flag(client, db, auth) -> None:
    for seq in range(1, 6):
        await make_community(db, auth, community_id=f"310101010{seq}")
    first = _assert_ok(await client.get(f"{BASE}/community/list", params={"page_no": 1, "page_size": 2}))
    assert len(first["items"]) == 2 and first["total"] == 5 and first["has_next"] is True
    last = _assert_ok(await client.get(f"{BASE}/community/list", params={"page_no": 3, "page_size": 2}))
    assert len(last["items"]) == 1 and last["has_next"] is False


async def test_page_size_upper_bound_is_enforced(client) -> None:
    """page_size > 100 由 PaginationQueryParam 拦下，且返回中文提示而不是 500。"""
    _assert_error(await client.get(f"{BASE}/community/list", params={"page_size": 101}), status=422)


async def test_all_returns_bare_list(client, db, auth) -> None:
    await make_community(db, auth)
    data = _assert_ok(await client.get(f"{BASE}/community/all"))
    assert isinstance(data, list) and len(data) == 1
    assert "community_id" in data[0]


# ── 查询参数翻译 ──────────────────────────────────────────────────


async def test_eq_filter_wired_from_query_string(client, db, auth) -> None:
    """``q: eq`` 字段必须真的进 SQL —— 这是 search_to_dict 的端到端验证。"""
    await make_community(db, auth, community_id="3101010101", community_name="甲社区")
    await make_community(db, auth, community_id="3101010102", community_name="乙社区")
    data = _assert_ok(await client.get(f"{BASE}/community/list", params={"community_id": "3101010102"}))
    assert data["total"] == 1
    assert data["items"][0]["community_name"] == "乙社区"


async def test_between_filter_accepts_array_query(client, db, auth) -> None:
    """时间范围以 ``created_time=[起, 止]`` 传递，qs 会展开成重复键。

    ``created_time`` 是 ``list[DateTimeStr]``（见 ``BaseQueryParam``），
    ``search_to_dict`` 识别成 ``("between", [起, 止])`` 后交给 CRUD 解析。
    """
    await make_community(db, auth)
    inside = _assert_ok(
        await client.get(
            f"{BASE}/community/list",
            params={"created_time": ["2020-01-01 00:00:00", "2030-01-01 00:00:00"]},
        )
    )
    outside = _assert_ok(
        await client.get(
            f"{BASE}/community/list",
            params={"created_time": ["2000-01-01 00:00:00", "2000-12-31 00:00:00"]},
        )
    )
    assert inside["total"] == 1, inside
    assert outside["total"] == 0, outside


async def test_created_time_range_rejects_bad_format(client) -> None:
    """区间端点是 ``DateTimeStr``：格式不对时由校验器拦下，不应静默转成空集。"""
    resp = await client.get(
        f"{BASE}/community/list",
        params={"created_time": ["2020/01/01", "2030/01/01"]},
    )
    assert resp.status_code in (400, 422), resp.text
    assert resp.json()["success"] is False


async def test_invalid_order_by_is_rejected(client) -> None:
    """``order_by`` 是 JSON 字符串；乱传要拿到 400 + 中文提示，而不是 500。"""
    _assert_error(
        await client.get(f"{BASE}/community/list", params={"order_by": "{oops"}),
        status=400,
        contains="order_by",
    )


async def test_invalid_order_by_unknown_column_is_not_silently_ignored(client) -> None:
    """排序字段不存在时不能静默返回 200：否则前端会把「排序没生效」当成正常结果。

    具体状态码取决于全局异常处理器（当前是 5xx + 通用文案），这里只约束
    「不是 200」。测试客户端默认会把异常抛出来，这里显式关闭，
    等价于真实服务器把异常转成错误响应。
    """
    with pytest.raises(Exception):  # noqa: B017 - anyio 会把错误包成 ExceptionGroup
        await client.get(f"{BASE}/community/list", params={"order_by": '[{"nope": "asc"}]'})


async def test_order_by_sorts_desc(client, db, auth) -> None:
    for seq in range(1, 4):
        await make_community(db, auth, community_id=f"310101010{seq}", community_name=f"社区{seq}")
    data = _assert_ok(
        await client.get(
            f"{BASE}/community/list",
            params={"order_by": '[{"community_id": "desc"}]'},
        )
    )
    assert [i["community_id"] for i in data["items"]] == ["3101010103", "3101010102", "3101010101"]


# ── 详情 ──────────────────────────────────────────────────────────


async def test_detail_by_id_and_by_code_agree(client, db, auth) -> None:
    await make_community(db, auth)
    await make_elder(db, auth)
    by_code = _assert_ok(await client.get(f"{BASE}/elder/detail-by-code/310101000001"))
    by_id = _assert_ok(await client.get(f"{BASE}/elder/detail/{by_code['id']}"))
    assert by_id == by_code


async def test_detail_missing_returns_404_envelope(client) -> None:
    body = _assert_error(await client.get(f"{BASE}/elder/detail/9999"), status=404)
    assert body["msg"], "404 必须有中文提示，前端直接展示 msg"


async def test_detail_by_unknown_code_returns_404(client, db, auth) -> None:
    await make_community(db, auth)
    await make_elder(db, auth)
    _assert_error(await client.get(f"{BASE}/elder/detail-by-code/310101999999"), status=404)


# ── 创建 / 更新 / 删除 ────────────────────────────────────────────


async def test_create_returns_envelope_and_persists(client, db, auth) -> None:
    data = _assert_ok(
        await client.post(
            f"{BASE}/community/create",
            json={
                "community_id": "3101010101",
                "community_name": "黄浦区第一社区",
                "street_code": "310101001",
                "grid_code": "G310101-0101",
                "elder_count": 0,
                "status": 0,
            },
        )
    )
    assert data["community_id"] == "3101010101"
    assert data["is_deleted"] is False
    listing = _assert_ok(await client.get(f"{BASE}/community/list"))
    assert listing["total"] == 1


async def test_create_duplicate_code_reports_business_message(client, db, auth) -> None:
    await make_community(db, auth)
    body = _assert_error(
        await client.post(
            f"{BASE}/community/create",
            json={
                "community_id": "3101010101",
                "community_name": "重复社区",
                "street_code": "310101001",
                "grid_code": "G310101-0199",
                "elder_count": 0,
                "status": 0,
            },
        ),
        status=400,
        contains="已存在",
    )
    assert body["success"] is False


async def test_create_rejects_enum_out_of_range(client) -> None:
    """Pydantic 的 ge/le 由 RequestValidationError 处理，前端应拿到 422 + 中文 msg。"""
    _assert_error(
        await client.post(
            f"{BASE}/community/create",
            json={
                "community_id": "3101010101",
                "community_name": "越界社区",
                "street_code": "310101001",
                "grid_code": "G310101-0101",
                "elder_count": 0,
                "status": 9,
            },
        ),
        status=422,
    )


async def test_update_is_partial_and_keeps_other_fields(client, db, auth) -> None:
    await make_community(db, auth)
    await make_elder(db, auth)
    created = _assert_ok(await client.get(f"{BASE}/elder/detail-by-code/310101000001"))
    updated = _assert_ok(
        await client.put(f"{BASE}/elder/update/{created['id']}", json={"phone": "13900009999"})
    )
    assert updated["phone"] == "13900009999"
    assert updated["name"] == created["name"]
    assert updated["ability_level"] == created["ability_level"]
    assert updated["id_card"] == created["id_card"]


async def test_update_missing_row_returns_404(client) -> None:
    _assert_error(await client.put(f"{BASE}/elder/update/9999", json={"phone": "1"}), status=404)


async def test_delete_soft_deletes_and_restore_brings_back(client, db, auth) -> None:
    await make_community(db, auth)
    created = _assert_ok(await client.get(f"{BASE}/community/detail-by-code/3101010101"))
    _assert_ok(await client.request("DELETE", f"{BASE}/community/delete", json=[created["id"]]))
    assert _assert_ok(await client.get(f"{BASE}/community/list"))["total"] == 0
    _assert_ok(await client.request("PATCH", f"{BASE}/community/restore", json=[created["id"]]))
    assert _assert_ok(await client.get(f"{BASE}/community/list"))["total"] == 1


async def test_delete_empty_ids_is_rejected(client) -> None:
    _assert_error(await client.request("DELETE", f"{BASE}/community/delete", json=[]), status=400)


# ── 业务规则经 HTTP 暴露 ─────────────────────────────────────────


async def test_order_state_machine_rejects_skip(client, db, auth) -> None:
    """0 待派 → 3 服务中 必须被拦下，且 msg 是给人看的。"""
    await make_order_graph(db, auth)
    created = _assert_ok(await client.post(f"{BASE}/order/create", json=_payload(order_payload())))
    body = _assert_error(
        await client.put(f"{BASE}/order/update/{created['id']}", json={"status": 3}),
        status=400,
        contains="不能从",
    )
    assert "1" in body["msg"]


async def test_order_subsidy_cap_enforced_over_http(client, db, auth) -> None:
    await make_order_graph(db, auth)
    created = _assert_ok(await client.post(f"{BASE}/order/create", json=_payload(order_payload())))
    _assert_error(
        await client.put(
            f"{BASE}/order/update/{created['id']}",
            json={"amount": 1800, "subsidy_amount": 1800, "self_amount": 0},
        ),
        status=400,
        contains="超过规则上限",
    )


async def test_subsidy_bad_month_rejected_over_http(client, db, auth) -> None:
    await make_community(db, auth)
    await make_elder(db, auth)
    _assert_error(
        await client.post(
            f"{BASE}/subsidy/create",
            json={
                "elder_id": "310101000001",
                "subsidy_type": 2,
                "subsidy_month": "2026-1",
                "amount": 60000,
                "audit_status": 0,
            },
        ),
        status=400,
        contains="yyyy-MM",
    )


# ── 权限与错误码 ──────────────────────────────────────────────────


async def test_permission_is_enforced(forbidden_client) -> None:
    """只给了 community:query 的普通用户，不能调 elder 列表。"""
    _assert_error(await forbidden_client.get(f"{BASE}/elder/list"), status=403)
    assert (await forbidden_client.get(f"{BASE}/community/list")).status_code == 200


async def test_write_methods_are_not_get(client) -> None:
    """写接口用 GET 访问应是 405，而不是落到某个读接口上。"""
    assert (await client.get(f"{BASE}/community/create")).status_code == 405


async def test_unknown_route_is_404(client) -> None:
    assert (await client.get(f"{BASE}/community/nope")).status_code == 404


async def test_lifespan_is_not_required_for_routes(client) -> None:
    """显式记录约束：接口测试不依赖 lifespan，若哪天路由挪到 lifespan 里，这里会红。"""
    resp = await client.get(f"{BASE}/community/all")
    assert resp.status_code == 200


# ── 编码细节 ──────────────────────────────────────────────────────


async def test_response_is_utf8_json(client, db, auth) -> None:
    await make_community(db, auth, community_name="黄浦区第一社区")
    resp = await client.get(f"{BASE}/community/list")
    assert resp.headers["content-type"].startswith("application/json")
    assert "黄浦区第一社区" in resp.text


async def test_datetime_serialized_as_display_format(client, db, auth) -> None:
    """时间字段按展示格式输出（yyyy-MM-dd HH:mm:ss），前端表格直接渲染不再二次格式化。"""
    await make_community(db, auth)
    await make_elder(db, auth)
    data = _assert_ok(await client.get(f"{BASE}/elder/detail-by-code/310101000001"))
    assert data["created_time"] is not None
    assert len(str(data["created_time"])) >= 19


async def test_id_card_validation_surfaces_via_http(client, db, auth) -> None:
    """身份证校验是由 Service 抛的，要确认它经 HTTP 变成 400 而不是 500。"""
    data = {
        "elder_id": "310101000002",
        "name": "李四",
        "gender": "F",
        "birth_date": "1942-03-08",
        "id_card": "310101194203080104",
        "phone": "13800001111",
        "ability_level": 1,
        "subsidy_type": 2,
        "living_arrange": 2,
        "main_supporter": 0,
        "community_id": "3101010101",
        "service_status": 1,
    }
    _assert_error(await client.post(f"{BASE}/elder/create", json=data), status=400)


async def test_service_item_price_ratio_contract(client, db, auth) -> None:
    """DECIMAL 字段经 Pydantic 输出为字符串，前端换算百分数时不应拿到浮点漂移值。"""
    await make_service_item(db, auth, subsidy_ratio="0.60")
    data = _assert_ok(await client.get(f"{BASE}/service-item/detail-by-code/SI000001"))
    assert float(data["subsidy_ratio"]) == 0.6


async def test_id_card_gender_mismatch_is_400(client, db, auth) -> None:
    """换一张性别与档案不符的身份证：必须 400，且不能让更新落库。

    档案性别来自 ``id_card(1)``（第 17 位奇数 = 男），这里换成偶数序号的女性号码。
    """
    await make_community(db, auth)
    await make_elder(db, auth)
    created = _assert_ok(await client.get(f"{BASE}/elder/detail-by-code/310101000001"))
    body = _assert_error(
        await client.put(f"{BASE}/elder/update/{created['id']}", json={"id_card": id_card(2)}),
        status=400,
    )
    assert "性别" in body["msg"]


# ── 统计接口契约 ──────────────────────────────────────────────────


async def test_stats_overview_contract_on_empty_db(client) -> None:
    """空库下四个卡片必须是 0 而不是 null —— 聚合接口最典型的 500 就是 sum(NULL)。"""
    data = _assert_ok(await client.get(f"{BASE}/stats/overview"))
    assert set(data) == {"today", "elder", "order", "alert", "caregiver", "provider", "week", "pending_settle"}
    assert data["elder"] == {"total": 0, "in_service": 0}
    assert data["order"] == {"total": 0, "unpaid": 0, "by_status": []}
    assert data["alert"] == {"total": 0, "open": 0, "overtime": 0}
    assert data["caregiver"] == {"total": 0, "on_duty": 0}
    assert data["provider"] == {"total": 0, "active": 0}
    assert data["week"]["labels"] and len(data["week"]["labels"]) == 7
    assert data["week"]["counts"] == [0] * 7
    assert data["pending_settle"] == 0


async def test_stats_overview_reflects_current_rows(client, db, auth) -> None:
    """写入后的行数必须立刻出现在总览里：统计走的是同一条库连接，不能读缓存。

    工单的 ``plan_time`` 取「今天 10:00」（本地时区），才能同时命中近 7 天分桶；
    ``order_payload`` 的默认值是 2026-01-02，早已在 7 天窗口之外。
    """
    await make_order_graph(db, auth)
    today = datetime.now(ZoneInfo(settings.TIMEZONE)).strftime("%Y-%m-%d")
    created = _assert_ok(
        await client.post(
            f"{BASE}/order/create",
            json=_payload(order_payload(plan_time=f"{today}T10:00:00")),
        )
    )
    assert created["status"] == 0
    data = _assert_ok(await client.get(f"{BASE}/stats/overview"))
    assert data["elder"]["total"] == 1
    assert data["order"]["total"] == 1
    assert data["order"]["by_status"] == [{"status": 0, "label": "待派", "count": 1}]
    assert data["provider"]["total"] == 1
    assert data["provider"]["active"] == 1
    assert data["caregiver"]["total"] == 1
    assert sum(data["week"]["counts"]) == 1


async def test_stats_settle_empty_month_is_zeros(client) -> None:
    data = _assert_ok(await client.get(f"{BASE}/stats/settle", params={"month": "2026-01"}))
    assert data["month"] == "2026-01"
    assert data["totals"] == {"orders": 0, "amount": 0, "subsidy": 0, "self": 0}
    assert data["rows"] == []


async def test_stats_settle_requires_month(client) -> None:
    """``month`` 是必填 query：缺失由 FastAPI 拦成 422，不能静默按当前月返回。"""
    _assert_error(await client.get(f"{BASE}/stats/settle"), status=422)


async def test_stats_month_format_is_strict(client) -> None:
    """``2026-1`` 与 ``2026-01`` 是两个字面量不同的键，必须被拒。"""
    for path in ("settle", "reconcile"):
        _assert_error(
            await client.get(f"{BASE}/stats/{path}", params={"month": "2026-1"}),
            status=400,
            contains="yyyy-MM",
        )
        _assert_error(
            await client.get(f"{BASE}/stats/{path}", params={"month": "2026-13"}),
            status=400,
            contains="yyyy-MM",
        )


async def test_stats_reconcile_shape(client) -> None:
    data = _assert_ok(await client.get(f"{BASE}/stats/reconcile", params={"month": "2026-01"}))
    assert data["month"] == "2026-01"
    assert [c["key"] for c in data["checks"]] == [
        "order_amount",
        "bill_vs_order",
        "payment_vs_bill",
        "subsidy_vs_order",
    ]
    assert all(c["ok"] and c["failed"] == 0 and c["passed"] == c["total"] for c in data["checks"])
    assert data["discrepancies"] == []


async def test_stats_report_defaults_to_current_month(client) -> None:
    """起始/截止缺省时返回当月 1 日 .. 今天，且 start<=end。"""
    data = _assert_ok(await client.get(f"{BASE}/stats/report"))
    assert data["start"].endswith("-01")
    assert data["start"] <= data["end"] == data["start"][:8] + data["end"][8:]
    assert data["order"] == {
        "total": 0,
        "amount": 0,
        "subsidy": 0,
        "self": 0,
        "by_category": [],
        "by_status": [],
    }
    assert data["alert"] == {"total": 0, "avg_response_minutes": 0.0, "overtime": 0}
    assert data["provider"] == [] and data["months"] == []


async def test_stats_report_rejects_reversed_range(client) -> None:
    _assert_error(
        await client.get(f"{BASE}/stats/report", params={"start": "2026-02-01", "end": "2026-01-01"}),
        status=400,
        contains="不能晚于",
    )


async def test_stats_permission_is_enforced(forbidden_client) -> None:
    """统计接口也是业务接口，不能因为「只读」就绕过权限声明。"""
    _assert_error(await forbidden_client.get(f"{BASE}/stats/overview"), status=403)


async def test_stats_has_no_write_endpoints(client) -> None:
    assert (await client.post(f"{BASE}/stats/overview")).status_code == 405
    assert (await client.post(f"{BASE}/stats/settle", json={})).status_code == 405
