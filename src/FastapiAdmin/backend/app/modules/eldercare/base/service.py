"""居家养老业务域 —— 服务层公共基类。

统一 CRUD 编排
==============
21 张业务表的服务层若各自重复「查重 → 创建 → 回查 → 组装出参」，
既容易在不同模块间漂移，也让每张表都自带一份几乎相同的样板代码。
``EldercareService`` 把这套编排收敛到一处，子类通常只需要：

.. code-block:: python

    class ElderService(EldercareService[ElderModel, ElderCreateSchema, ElderUpdateSchema, ElderOutSchema]):
        def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
            super().__init__(
                auth, db,
                crud=ElderCRUD(auth, db),
                out_schema=ElderOutSchema,
                code_field="elder_id",
                search_columns=("name", "elder_id", "phone"),
            )
        # 需要业务规则时再覆写 before_create / before_update

可覆写钩子
==========
- ``before_create(data)``：写库前校验/补全（默认空实现）
- ``before_update(id, data, existing)``：更新前校验（默认空实现）
- ``after_create(obj)`` / ``after_update(obj)``：副作用（默认空实现）

统一返回 ``OutSchema``，控制器不接触 ORM 对象，避免异步序列化触发
``MissingGreenlet``。
"""

from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema, PageResultSchema
from app.core.exceptions import CustomException
from app.utils.common_util import search_to_dict

from .crud import EldercareCRUD


class EldercareService[ModelType, CreateSchemaType, UpdateSchemaType, OutSchemaType]:
    """业务服务基类。

    参数:
    - auth: 认证上下文
    - db: 请求级异步会话（事务由 HTTP 层的 db_getter 统一提交）
    - crud: 具体模型的 CRUD 实例
    - out_schema: 输出模型
    - code_field: 业务码字段名（如 ``elder_id``）；为 None 表示该表没有对外业务码
    - search_columns: 关键字模糊检索覆盖的列名
    """

    def __init__(
        self,
        auth: AuthSchema,
        db: AsyncSession,
        *,
        crud: EldercareCRUD,
        out_schema: type[OutSchemaType],
        code_field: str | None = "id",
        search_columns: tuple[str, ...] = (),
    ) -> None:
        self.auth = auth
        self.db = db
        self.crud = crud
        self.out_schema = out_schema
        self.code_field = code_field
        self.search_columns = search_columns

    # ── 查询 ──────────────────────────────────────────────────────────

    async def detail(self, id: int) -> OutSchemaType:
        obj = await self.crud.get_or_404(id=id)
        return self.out_schema.model_validate(obj)

    async def detail_by_code(self, code: str) -> OutSchemaType:
        if not self.code_field or self.code_field == "id":
            raise CustomException(msg="该资源没有业务码")
        obj = await self.crud.get_or_404(**{self.code_field: code})
        return self.out_schema.model_validate(obj)

    async def get_list(
        self,
        search: Any = None,
        order_by: list[dict[str, str]] | None = None,
    ) -> list[OutSchemaType]:
        rows = await self.crud.get_list(
            search=search_to_dict(search),
            order_by=order_by or [{"id": "desc"}],
        )
        return [self.out_schema.model_validate(row) for row in rows]

    async def page(
        self,
        page_no: int,
        page_size: int,
        search: Any = None,
        order_by: list[dict[str, str]] | None = None,
        keyword: str | None = None,
    ) -> PageResultSchema[OutSchemaType]:
        """分页查询。

        ``keyword`` 走跨列 OR 模糊匹配：先在本表上求命中主键集合，再以
        ``("in", [...])`` 条件交给 ``CRUDBase.page``。这样 COUNT 与数据查询共用
        同一套条件，total 不会因为「先分页后过滤」而失真。
        """
        params = search_to_dict(search) or {}
        if keyword and self.search_columns:
            params["id"] = ("in", sorted(await self._keyword_ids(keyword)))
        return await self.crud.page(
            offset=(page_no - 1) * page_size,
            limit=page_size,
            order_by=order_by or [{"id": "desc"}],
            search=params,
            out_schema=self.out_schema,
        )

    async def _keyword_ids(self, keyword: str) -> set[int]:
        """按 ``search_columns`` 做 OR 模糊匹配，返回命中的主键集合。"""
        columns = [
            getattr(self.crud.model, name)
            for name in self.search_columns
            if hasattr(self.crud.model, name)
        ]
        if not columns:
            return set()
        stmt = select(self.crud.model.id).where(or_(*[col.like(f"%{keyword}%") for col in columns]))
        if hasattr(self.crud.model, "is_deleted"):
            stmt = stmt.where(self.crud.model.is_deleted.is_(False))
        return set((await self.db.scalars(stmt)).all())

    # ── 写入 ──────────────────────────────────────────────────────────

    async def create(self, data: CreateSchemaType) -> OutSchemaType:
        await self.before_create(data)
        obj = await self.crud.create(data=data)
        await self.after_create(obj)
        return self.out_schema.model_validate(obj)

    async def update(self, id: int, data: UpdateSchemaType) -> OutSchemaType:
        existing = await self.crud.get_or_404(id=id, msg="更新失败，该数据不存在")
        await self.before_update(id, data, existing)
        obj = await self.crud.update(id=id, data=data)
        await self.after_update(obj)
        return self.out_schema.model_validate(obj)

    async def delete(self, ids: list[int]) -> None:
        if not ids:
            raise CustomException(msg="请选择要删除的数据")
        await self.crud.delete(ids=ids)

    async def restore(self, ids: list[int]) -> None:
        if not ids:
            raise CustomException(msg="请选择要恢复的数据")
        for id in ids:
            await self.crud.restore(id=id)

    async def set_fields(self, ids: list[int], **values) -> None:
        if not ids:
            raise CustomException(msg="请选择要修改的数据")
        await self.crud.set(ids=ids, **values)

    # ── 业务钩子 ──────────────────────────────────────────────────────

    async def before_create(self, data: CreateSchemaType) -> None:  # noqa: B027
        """写库前校验/补全。默认不做任何事，由子类覆写。"""

    async def before_update(self, id: int, data: UpdateSchemaType, existing: ModelType) -> None:  # noqa: B027
        """更新前校验。默认不做任何事，由子类覆写。"""

    async def after_create(self, obj: ModelType) -> None:  # noqa: B027
        """创建后的副作用（发通知、写轨迹等）。默认空实现。"""

    async def after_update(self, obj: ModelType) -> None:  # noqa: B027
        """更新后的副作用。默认空实现。"""

    # ── 业务码唯一性 ──────────────────────────────────────────────────

    async def ensure_code_unique(self, code: str, exclude_id: int | None = None, msg: str | None = None) -> None:
        """业务码重复时抛业务异常。"""
        if not self.code_field or self.code_field == "id":
            return
        if await self.crud.exists_code(self.code_field, code, exclude_id=exclude_id):
            raise CustomException(msg=msg or f"编号 {code} 已存在")
