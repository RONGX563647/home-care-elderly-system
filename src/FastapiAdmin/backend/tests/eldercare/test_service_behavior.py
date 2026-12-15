"""Service 层测试 —— 编号唯一性、关键字检索、分页与出参组装。

这一层最容易被写错的地方是「分页 total 与 items 口径不一致」：
先分页再过滤会让 total 偏大、页数与实际条目对不上，前端翻页直接错乱。
``EldercareService.page`` 的做法是先把关键字转成主键 ``in`` 条件，再交给
``CRUDBase.page``，因此 total 与 items 天然同源。这里用一条专门的测试钉住它。
"""

from __future__ import annotations

import pytest
from factories import make_community, make_order_graph, order_payload

from app.core.base_schema import AuthSchema
from app.core.exceptions import CustomException
from app.modules.eldercare.base.service import EldercareService
from app.modules.eldercare.community.schema import (
    CommunityCreateSchema,
    CommunityOutSchema,
    CommunityQueryParam,
    CommunityUpdateSchema,
)
from app.modules.eldercare.community.service import CommunityService
from app.modules.eldercare.elder.schema import ElderCreateSchema, ElderQueryParam
from app.modules.eldercare.elder.service import ElderService
from app.modules.eldercare.order.schema import OrderCreateSchema, OrderQueryParam, OrderUpdateSchema
from app.modules.eldercare.order.service import OrderService


def _elder_payload(*, card: str | None = None, **kw) -> ElderCreateSchema:
    """构造一条合法的老人入参（身份证校验位正确、社区存在由调用方保证）。

    ``gender`` 由身份证第 17 位派生而不是写死：服务层会校验「性别与身份证相符」，
    写死 ``"F"`` 时换一张顺序码为奇数的卡就会被这条规则拦下。
    """
    from factories import gender_of, id_card

    card = card or id_card(1)
    data = {
        "elder_id": "310101000001",
        "name": "张桂芬",
        "gender": gender_of(card),
        "birth_date": "1942-03-08",
        "id_card": card,
        "phone": "13800001111",
        "ability_level": 1,
        "subsidy_type": 2,
        "living_arrange": 2,
        "main_supporter": 0,
        "community_id": None,
        "service_status": 1,
        "archive_date": "2025-12-01",
    }
    data.update(kw)
    return ElderCreateSchema(**data)


# ── 创建与编号唯一性 ──────────────────────────────────────────────


async def test_create_returns_out_schema(db, auth: AuthSchema) -> None:
    service = CommunityService(auth, db)
    result = await service.create(data=CommunityCreateSchema(
        community_id="3101010101",
        community_name="测试社区",
        street_code="310101001",
        grid_code="G310101-0101",
        elder_count=0,
        status=0,
    ))
    assert isinstance(result, CommunityOutSchema)
    assert result.id > 0
    assert result.community_id == "3101010101"
    assert result.is_deleted is False


async def test_create_rejects_duplicate_code(db, auth: AuthSchema) -> None:
    await make_community(db, auth, community_id="3101010101")
    with pytest.raises(CustomException, match="社区编号已存在"):
        await make_community(db, auth, community_id="3101010101")


async def test_update_rejects_duplicate_code(db, auth: AuthSchema) -> None:
    service = CommunityService(auth, db)
    await make_community(db, auth, community_id="3101010101")
    await make_community(db, auth, community_id="3101010102")
    b = await service.detail_by_code("3101010102")

    with pytest.raises(CustomException, match="社区编号已存在"):
        await service.update(id=b.id, data=CommunityUpdateSchema(community_id="3101010101"))


async def test_update_to_own_code_is_allowed(db, auth: AuthSchema) -> None:
    """把编号改回自己原来的值不算冲突 —— check_write 的 existing 分支。"""
    service = CommunityService(auth, db)
    a = await service.create(data=CommunityCreateSchema(
        community_id="3101010101",
        community_name="测试社区",
        street_code="310101001",
        grid_code="G310101-0101",
        elder_count=0,
        status=0,
    ))
    updated = await service.update(
        id=a.id,
        data=CommunityUpdateSchema(community_id="3101010101", elder_count=0),
    )
    assert updated.community_id == "3101010101"
    assert updated.elder_count == 0


async def test_elder_service_unique_check(db, auth: AuthSchema) -> None:
    """不同模块的唯一性钩子都生效（不是只在 Community 上碰巧能用）。"""
    from factories import id_card

    await make_community(db, auth)
    service = ElderService(auth, db)
    await service.create(data=_elder_payload())
    duplicate = _elder_payload(
        elder_id="310101000001", card=id_card(3, birth="19420308"), name="张桂芬"
    )
    with pytest.raises(CustomException, match="老人编号已存在"):
        await service.create(data=duplicate)


# ── 查询 ──────────────────────────────────────────────────────────


async def test_detail_and_detail_by_code(db, auth: AuthSchema) -> None:
    service = CommunityService(auth, db)
    created = await service.create(data=CommunityCreateSchema(
        community_id="3101010101",
        community_name="测试社区",
        street_code="310101001",
        grid_code="G310101-0101",
        elder_count=0,
        status=0,
    ))

    by_id = await service.detail(id=created.id)
    assert by_id.community_id == created.community_id

    by_code = await service.detail_by_code("3101010101")
    assert by_code.id == created.id


async def test_detail_missing_raises_404(db, auth: AuthSchema) -> None:
    service = CommunityService(auth, db)
    with pytest.raises(CustomException) as exc:
        await service.detail(id=12345)
    assert exc.value.code == 404


async def test_detail_by_code_rejects_tables_without_code(db, auth: AuthSchema) -> None:
    """payment / visit 等表没有对外业务码，调用该接口必须明确报错而不是猜一个字段。"""
    from app.modules.eldercare.payment.service import PaymentService

    service = PaymentService(auth, db)
    with pytest.raises(CustomException, match="没有业务码"):
        await service.detail_by_code("anything")


async def test_get_list_respects_search(db, auth: AuthSchema) -> None:
    service = ElderService(auth, db)
    from factories import id_card

    await service.create(data=_elder_payload())
    await service.create(data=_elder_payload(
        elder_id="310101000002", card=id_card(2), ability_level=3
    ))

    rows = await service.get_list(search=ElderQueryParam(ability_level=3))
    assert len(rows) == 1
    assert rows[0].ability_level == 3


# ── 分页与关键字 ──────────────────────────────────────────────────


async def test_page_total_matches_items(db, auth: AuthSchema) -> None:
    service = CommunityService(auth, db)
    for i in range(7):
        await make_community(
            db, auth, community_id=f"31010101{i:02d}", community_name=f"社区{i}"
        )

    result = await service.page(page_no=1, page_size=3)
    assert result.total == 7
    assert len(result.items) == 3
    assert result.has_next is True

    result2 = await service.page(page_no=3, page_size=3)
    assert len(result2.items) == 1
    assert result2.has_next is False


async def test_page_keyword_filters_and_total_stays_consistent(db, auth: AuthSchema) -> None:
    """关键字检索的关键断言：total 只统计命中项，不能是整表行数。"""
    service = CommunityService(auth, db)
    await make_community(db, auth, community_id="3101010101", community_name="黄浦区第一社区")
    await make_community(db, auth, community_id="3101010102", community_name="黄浦区第二社区")
    await make_community(db, auth, community_id="3101010103", community_name="徐汇区第一社区")

    hit = await service.page(page_no=1, page_size=10, keyword="黄浦")
    assert hit.total == 2
    assert len(hit.items) == 2

    miss = await service.page(page_no=1, page_size=10, keyword="不存在的社区")
    assert miss.total == 0
    assert miss.items == []


async def test_page_keyword_and_search_combine(db, auth: AuthSchema) -> None:
    service = CommunityService(auth, db)
    await make_community(db, auth, community_id="3101010101", community_name="黄浦区第一社区", status=0)
    await make_community(db, auth, community_id="3101010102", community_name="黄浦区第二社区", status=1)

    result = await service.page(
        page_no=1,
        page_size=10,
        search=CommunityQueryParam(status=0),
        keyword="黄浦",
    )
    assert result.total == 1
    assert result.items[0].community_id == "3101010101"


async def test_page_excludes_deleted(db, auth: AuthSchema) -> None:
    service = CommunityService(auth, db)
    a = await service.create(data=CommunityCreateSchema(
        community_id="3101010101",
        community_name="测试社区",
        street_code="310101001",
        grid_code="G310101-0101",
        elder_count=0,
        status=0,
    ))
    await make_community(db, auth, community_id="3101010102")
    await service.delete(ids=[a.id])
    assert (await service.page(page_no=1, page_size=10)).total == 1


# ── 删除与恢复 ────────────────────────────────────────────────────


async def test_delete_and_restore(db, auth: AuthSchema) -> None:
    service = CommunityService(auth, db)
    created = await service.create(data=CommunityCreateSchema(
        community_id="3101010101",
        community_name="测试社区",
        street_code="310101001",
        grid_code="G310101-0101",
        elder_count=0,
        status=0,
    ))

    await service.delete(ids=[created.id])
    assert (await service.page(page_no=1, page_size=10)).total == 0

    await service.restore(ids=[created.id])
    assert (await service.page(page_no=1, page_size=10)).total == 1


async def test_delete_empty_ids_raises(db, auth: AuthSchema) -> None:
    service = CommunityService(auth, db)
    with pytest.raises(CustomException, match="请选择要删除的数据"):
        await service.delete(ids=[])


async def test_restore_empty_ids_raises(db, auth: AuthSchema) -> None:
    service = CommunityService(auth, db)
    with pytest.raises(CustomException, match="请选择要恢复的数据"):
        await service.restore(ids=[])


async def test_set_fields_empty_ids_raises(db, auth: AuthSchema) -> None:
    service = CommunityService(auth, db)
    with pytest.raises(CustomException, match="请选择要修改的数据"):
        await service.set_fields(ids=[], status=1)


# ── 钩子扩展点 ────────────────────────────────────────────────────


async def test_hooks_are_called_in_order(db, auth: AuthSchema) -> None:
    """子类覆写钩子即可插入业务规则，不需要改基类。"""
    calls: list[str] = []

    class HookedService(CommunityService):
        async def before_create(self, data):
            calls.append("before_create")

        async def after_create(self, obj):
            calls.append("after_create")

        async def before_update(self, id, data, existing):
            calls.append("before_update")

        async def after_update(self, obj):
            calls.append("after_update")

    service = HookedService(auth, db)
    created = await service.create(data=CommunityCreateSchema(
        community_id="3101010101",
        community_name="测试社区",
        street_code="310101001",
        grid_code="G310101-0101",
        elder_count=0,
        status=0,
    ))
    await service.update(id=created.id, data=CommunityUpdateSchema(status=1))

    assert calls == ["before_create", "after_create", "before_update", "after_update"]


async def test_base_hooks_are_noop(db, auth: AuthSchema) -> None:
    service = EldercareService(
        auth,
        db,
        crud=CommunityService(auth, db).crud,
        out_schema=CommunityOutSchema,
        code_field="community_id",
    )
    payload = CommunityCreateSchema(
        community_id="3101010101",
        community_name="测试社区",
        street_code="310101001",
        grid_code="G310101-0101",
        elder_count=0,
        status=0,
    )
    assert await service.before_create(payload) is None
    created = await service.create(data=payload)
    assert await service.before_update(created.id, CommunityUpdateSchema(), created) is None
    assert await service.after_create(created) is None
    assert await service.after_update(created) is None


# ── 工单：更复杂的字段组合 ────────────────────────────────────────


async def test_order_service_full_flow(db, auth: AuthSchema) -> None:
    """工单是本域字段最多的表（16 个业务列），跑一遍完整增改删确保没有漏映射。"""
    ids = await make_order_graph(db, auth)
    service = OrderService(auth, db)
    created = await service.create(data=OrderCreateSchema(**order_payload(**ids)))

    assert created.amount == created.subsidy_amount + created.self_amount

    updated = await service.update(
        id=created.id,
        data=OrderUpdateSchema(
            status=1, provider_id=ids["provider_id"], caregiver_id=ids["caregiver_id"]
        ),
    )
    assert updated.status == 1
    assert updated.amount == 1800, "未提交的金额字段必须保持原值"

    rows = await service.get_list(search=OrderQueryParam(status=1))
    assert len(rows) == 1

    await service.delete(ids=[created.id])
    assert (await service.page(page_no=1, page_size=10)).total == 0
