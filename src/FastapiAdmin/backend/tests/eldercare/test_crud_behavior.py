"""CRUD 层行为测试 —— 重点验证「软删除语义被正确改写」这件事。

为什么这些测试值得写
====================
``EldercareCRUD`` 存在的唯一理由，是修正框架 ``CRUDBase`` 对软删除的判定：
框架要求 ``is_deleted`` + ``deleted_time`` + ``deleted_id`` 三列齐全，而本域
刻意不含 ``deleted_id``。如果这条改写被谁删掉或写错，后果是**业务数据被物理
删除**——线上无法恢复，本地测试也不会报错，因为 SQL 本身是合法的。
所以这里直接断言「删除后行还在、只是被标记」，这是唯一能提前发现该问题的位置。
"""

from __future__ import annotations

import pytest
from sqlalchemy import func, select, update

from app.core.base_schema import AuthSchema
from app.core.exceptions import CustomException
from app.modules.eldercare.base.crud import EldercareCRUD
from app.modules.eldercare.community.crud import CommunityCRUD
from app.modules.eldercare.community.model import CommunityModel
from app.modules.eldercare.community.schema import CommunityCreateSchema, CommunityUpdateSchema
from app.modules.eldercare.order.model import OrderModel


def _community(community_id: str = "3101010101", **overrides) -> CommunityCreateSchema:
    payload = {
        "community_id": community_id,
        "community_name": "黄浦区测试社区",
        "street_code": "310101001",
        "grid_code": "G310101-0101",
        "elder_count": 0,
        "status": 0,
    }
    payload.update(overrides)
    return CommunityCreateSchema(**payload)


async def test_create_returns_persisted_row(db, auth: AuthSchema) -> None:
    crud = CommunityCRUD(auth, db)
    obj = await crud.create(data=_community())

    assert obj.id > 0
    assert obj.community_id == "3101010101"
    assert obj.is_deleted is False
    assert obj.created_time is not None
    assert await crud.count() == 1


async def test_get_by_code_and_exists_code(db, auth: AuthSchema) -> None:
    crud = CommunityCRUD(auth, db)
    obj = await crud.create(data=_community())

    found = await crud.get_by_code("community_id", "3101010101")
    assert found is not None and found.id == obj.id

    # exclude_id 让「更新自己」不被误判为重复
    assert await crud.exists_code("community_id", "3101010101") is True
    assert await crud.exists_code("community_id", "3101010101", exclude_id=obj.id) is False
    assert await crud.exists_code("community_id", "不存在") is False


async def test_update_only_touches_submitted_fields(db, auth: AuthSchema) -> None:
    """Update 模型全可选 + exclude_unset —— 只改一个字段不动其余。"""
    crud = CommunityCRUD(auth, db)
    obj = await crud.create(data=_community())

    updated = await crud.update(id=obj.id, data=CommunityUpdateSchema(elder_count=42))
    assert updated.elder_count == 42
    assert updated.community_name == "黄浦区测试社区", "未提交的字段必须保持原值"
    assert updated.community_id == "3101010101"


async def test_update_missing_row_raises(db, auth: AuthSchema) -> None:
    crud = CommunityCRUD(auth, db)
    with pytest.raises(CustomException, match="更新对象不存在"):
        await crud.update(id=99999, data=CommunityUpdateSchema(elder_count=1))


async def test_delete_is_soft_not_physical(db, auth: AuthSchema) -> None:
    """核心回归：删除后物理行仍在，仅 is_deleted 置位。

    这条断言若失败，说明有人在 SQLite/MySQL 上真的把数据删掉了 ——
    审计追溯要求不允许这种行为。
    """
    crud = CommunityCRUD(auth, db)
    obj = await crud.create(data=_community())
    obj_id = obj.id

    await crud.delete(ids=[obj_id])

    # 物理行还在
    raw = await db.scalar(select(func.count()).select_from(CommunityModel).where(CommunityModel.id == obj_id))
    assert raw == 1

    # 但业务查询看不见了
    assert await crud.get(id=obj_id) is None
    assert await crud.count() == 0

    # include_deleted 能查到，且标记正确
    deleted = await crud.get(id=obj_id, include_deleted=True)
    assert deleted is not None
    assert deleted.is_deleted is True
    assert deleted.deleted_time is not None


async def test_delete_without_deleted_id_column_does_not_error(db, auth: AuthSchema) -> None:
    """框架版本会往不存在的 deleted_id 写值而抛错，本域改写后必须静默成功。"""
    assert not hasattr(CommunityModel, "deleted_id")
    crud = CommunityCRUD(auth, db)
    obj = await crud.create(data=_community())
    await crud.delete(ids=[obj.id])  # 不抛异常即可
    assert await crud.count() == 0


async def test_delete_is_idempotent(db, auth: AuthSchema) -> None:
    """重复删除不应报错，也不应刷新 deleted_time。"""
    crud = CommunityCRUD(auth, db)
    obj = await crud.create(data=_community())
    await crud.delete(ids=[obj.id])
    first = (await crud.get(id=obj.id, include_deleted=True)).deleted_time
    await crud.delete(ids=[obj.id])
    second = (await crud.get(id=obj.id, include_deleted=True)).deleted_time
    assert first == second


async def test_restore_brings_row_back(db, auth: AuthSchema) -> None:
    crud = CommunityCRUD(auth, db)
    obj = await crud.create(data=_community())
    await crud.delete(ids=[obj.id])
    assert await crud.count() == 0

    restored = await crud.restore(id=obj.id)
    assert restored.is_deleted is False
    assert restored.deleted_time is None
    assert await crud.count() == 1


async def test_restore_missing_row_raises(db, auth: AuthSchema) -> None:
    crud = CommunityCRUD(auth, db)
    with pytest.raises(CustomException, match="恢复失败"):
        await crud.restore(id=99999)


async def test_set_updates_many_and_skips_deleted(db, auth: AuthSchema) -> None:
    crud = CommunityCRUD(auth, db)
    a = await crud.create(data=_community("3101010101"))
    b = await crud.create(data=_community("3101010102"))
    await crud.delete(ids=[b.id])

    await crud.set(ids=[a.id, b.id], status=1)

    assert (await crud.get(id=a.id)).status == 1
    # 已删除的那条默认不被批量修改
    assert (await crud.get(id=b.id, include_deleted=True)).status == 0


async def test_page_returns_total_and_items(db, auth: AuthSchema) -> None:
    crud = CommunityCRUD(auth, db)
    for i in range(5):
        await crud.create(data=_community(f"31010101{i:02d}"))

    result = await crud.page(offset=0, limit=2, order_by=[{"id": "asc"}])
    assert result.total == 5
    assert len(result.items) == 2
    assert result.has_next is True

    last = await crud.page(offset=4, limit=2, order_by=[{"id": "asc"}])
    assert len(last.items) == 1
    assert last.has_next is False


async def test_page_excludes_deleted_from_total(db, auth: AuthSchema) -> None:
    crud = CommunityCRUD(auth, db)
    a = await crud.create(data=_community("3101010101"))
    await crud.create(data=_community("3101010102"))
    await crud.delete(ids=[a.id])
    assert (await crud.page(offset=0, limit=10, order_by=[{"id": "asc"}])).total == 1


async def test_conditions_in_and_like(db, auth: AuthSchema) -> None:
    """search_to_dict 生成的元组条件能正确翻译成 SQL。"""
    crud = CommunityCRUD(auth, db)
    await crud.create(data=_community("3101010101", community_name="黄浦区第一社区"))
    await crud.create(data=_community("3101010102", community_name="徐汇区第二社区"))

    by_in = await crud.get_list(search={"community_id": ("in", ["3101010101"])})
    assert len(by_in) == 1

    by_like = await crud.get_list(search={"community_name": ("like", "徐汇")})
    assert len(by_like) == 1

    # 空集合查询必须恒假，而不是退化成"不过滤"
    empty = await crud.get_list(search={"community_id": ("in", [])})
    assert empty == []


async def test_conditions_none_and_not_none(db, auth: AuthSchema) -> None:
    crud = CommunityCRUD(auth, db)
    await crud.create(data=_community("3101010101", lng=121.48))
    await crud.create(data=_community("3101010102", lng=None))

    has_lng = await crud.get_list(search={"lng": ("not None", None)})
    no_lng = await crud.get_list(search={"lng": ("None", None)})
    assert len(has_lng) == 1
    assert len(no_lng) == 1


async def test_soft_delete_flag_is_real_column_type(db, auth: AuthSchema) -> None:
    """is_deleted 在库里是布尔语义，`update(is_deleted=False)` 能把它翻回来。"""
    crud = CommunityCRUD(auth, db)
    obj = await crud.create(data=_community())
    await crud.delete(ids=[obj.id])

    await db.execute(
        update(CommunityModel).where(CommunityModel.id == obj.id).values(is_deleted=False, deleted_time=None)
    )
    await db.flush()
    assert await crud.count() == 1


async def test_supports_soft_delete_property() -> None:
    """两条判定：有 is_deleted + deleted_time → True；缺任一列 → False。"""
    from types import SimpleNamespace

    crud = EldercareCRUD.__new__(EldercareCRUD)
    crud.model = CommunityModel
    assert crud._supports_soft_delete is True

    crud.model = OrderModel
    assert crud._supports_soft_delete is True

    crud.model = SimpleNamespace(__tablename__="no_soft_delete")
    assert crud._supports_soft_delete is False
