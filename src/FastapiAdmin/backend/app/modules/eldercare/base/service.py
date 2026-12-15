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
                references=(Reference("community_id", CommunityModel, "社区", required=False),),
            )
        # 需要业务规则时再覆写 before_create / before_update

可覆写钩子
==========
- ``before_create(data)``：写库前校验/补全（默认空实现）
- ``before_update(id, data, existing)``：更新前校验（默认空实现）
- ``after_create(obj)`` / ``after_update(obj)``：副作用（默认空实现）

统一返回 ``OutSchema``，控制器不接触 ORM 对象，避免异步序列化触发
``MissingGreenlet``。

引用完整性为什么在服务层
========================
业务表的 ORM 侧没有声明 ``ForeignKey``（理由见 ``base/__init__.py``），
而 ``sql/01_schema.sql`` 里的外键只在 MySQL 上生效：单测跑在 SQLite 内存库，
从建表脚本里拿不到任何引用约束；分区表 ``t_order_log`` / ``t_device_event``
在 MySQL 上也建不了外键。因此「引用必须存在」这条规则只能写在服务层，
各模块在 ``__init__`` 里声明 ``references``，基类在创建 / 更新时统一校验。
这比让 MySQL 抛 ``IntegrityError`` 好在两点：错误信息能带上字段与业务码，
且同一套规则在两档测试库里行为一致。

金额勾稽为什么不只在库层
========================
``ck_order_amount`` / ``ck_bill_amt`` 是库层兜底，检查的是**结果**。服务层
还要检查**过程**：更新工单总额却没同步补贴/自费时，即便改后的三列仍然相加
相等，也可能已经与计费规则脱节。``check_amount`` 只做「三列自洽」这一件事，
跨表勾稽（账单 vs 工单、支付 vs 账单、补贴 vs 工单）各自在模块里实现。
"""

from datetime import UTC, datetime
from typing import Any, NamedTuple

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema, PageResultSchema
from app.core.exceptions import CustomException
from app.utils.common_util import search_to_dict

from .crud import EldercareCRUD


class Reference(NamedTuple):
    """跨表引用声明：本表某列指向另一张业务表。

    - ``field``：本表列名，同时作为被引用表的查询条件（``t_elder.elder_id`` 等）
    - ``model``：被引用表的 ORM 类
    - ``label``：错误信息里的中文名（「老人」「工单」「服务商」……）
    - ``required``：该列是否必须有值；可选引用（如待派工单的 ``provider_id``）
      允许为空，但一旦有值就必须能找到对应行
    """

    field: str
    model: type
    label: str
    required: bool = True


class EldercareService[ModelType, CreateSchemaType, UpdateSchemaType, OutSchemaType]:
    """业务服务基类。

    参数:
    - auth: 认证上下文
    - db: 请求级异步会话（事务由 HTTP 层的 db_getter 统一提交）
    - crud: 具体模型的 CRUD 实例
    - out_schema: 输出模型
    - code_field: 业务码字段名（如 ``elder_id``）；为 None 表示该表没有对外业务码
    - search_columns: 关键字模糊检索覆盖的列名
    - references: 跨表引用声明，创建/更新时自动校验
    - unique_msg: 业务码重复时的提示语（各表措辞不同，避免在基类里拼字符串）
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
        references: tuple[Reference, ...] = (),
        unique_msg: str | None = None,
    ) -> None:
        self.auth = auth
        self.db = db
        self.crud = crud
        self.out_schema = out_schema
        self.code_field = code_field
        self.search_columns = search_columns
        self.references = references
        self.unique_msg = unique_msg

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
        await self.check_write(data)
        obj = await self.crud.create(data=data)
        await self.after_create(obj)
        return self.out_schema.model_validate(obj)

    async def update(self, id: int, data: UpdateSchemaType) -> OutSchemaType:
        existing = await self.crud.get_or_404(id=id, msg="更新失败，该数据不存在")
        await self.before_update(id, data, existing)
        await self.check_write(data, existing=existing)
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

    # ── 通用写入校验 ──────────────────────────────────────────────────

    async def check_write(self, data: Any, *, existing: Any | None = None) -> None:
        """每次写库都会跑的通用校验：业务码唯一 + 被引用行存在。

        刻意**不**放在 ``before_create`` / ``before_update`` 里：那四个钩子是给
        子类覆写的，一旦覆写又忘了 ``await super()``，编号查重与引用校验就会
        静默失效 —— 而这类漏检要等到库层抛 ``IntegrityError`` 才会暴露，错误
        信息还只有一行约束名。放在 ``create`` / ``update`` 的编排里，子类无论
        怎么覆写钩子都绕不过去，钩子就可以只管自己的业务规则。
        """
        values = self.submitted(data)
        code = values.get(self.code_field) if self.code_field and self.code_field != "id" else None
        if code is not None and (existing is None or code != getattr(existing, self.code_field)):
            await self.ensure_code_unique(
                code,
                exclude_id=None if existing is None else existing.id,
                msg=self.unique_msg or f"{self.code_field} {code} 已存在",
            )
        await self._check_references(values)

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

    # ── 引用完整性 ────────────────────────────────────────────────────

    async def must_get(self, model: type, *, label: str, **kwargs) -> Any:
        """按条件取一条被引用的业务行，取不到抛业务异常。

        直接用 ``select`` 而不是 ``CRUDBase.get``：``get`` 会叠加数据权限过滤，
        而「被引用的行是否存在」是客观事实，不该因调用者角色不同而不同。
        软删除的行视同不存在 —— 已停用/已删除的服务商不应还能被派单。
        """
        conditions = [getattr(model, k) == v for k, v in kwargs.items()]
        if hasattr(model, "is_deleted"):
            conditions.append(model.is_deleted.is_(False))
        obj = await self.db.scalar(select(model).where(*conditions))
        if obj is None:
            desc = "、".join(f"{k}={v}" for k, v in kwargs.items())
            raise CustomException(msg=f"{label}不存在（{desc}）")
        return obj

    async def _check_references(self, values: dict[str, Any]) -> None:
        """按 ``references`` 声明校验被引用行是否存在。

        ``values`` 传本次真正要写入的字段：创建时传完整入参，更新时只传
        调用方提交的键 —— 没动过的外键不必重复查库。
        """
        for ref in self.references:
            if ref.field not in values:
                continue
            value = values[ref.field]
            if value in (None, ""):
                if ref.required:
                    raise CustomException(msg=f"{ref.label}不能为空")
                continue
            await self.must_get(ref.model, label=ref.label, **{ref.field: value})

    # ── 入参整理 ──────────────────────────────────────────────────────

    @staticmethod
    def submitted(data: Any) -> dict[str, Any]:
        """调用方本次真正提交的字段；显式传 ``null`` 也算提交（用于清空）。"""
        return data.model_dump(exclude_unset=True)

    @staticmethod
    def as_aware(value: datetime) -> datetime:
        """统一成带时区的时间再比较。

        ``DateTime(timezone=True)`` 在 MySQL 上会往返时区，在 SQLite 上按 naive
        存储；库里取出的值和入参里的值时区属性不一致时，直接比较会抛
        ``can't compare offset-naive and offset-aware datetimes``。
        naive 一律按 UTC 解释 —— 与 ``EldercareBase.created_time`` 的默认值一致。
        """
        return value if value.tzinfo is not None else value.replace(tzinfo=UTC)

    @staticmethod
    def merged(existing: Any, submitted: dict[str, Any], fields: tuple[str, ...]) -> dict[str, Any]:
        """以库中现有值为底、用本次提交覆盖，得到「写入之后这一行会是什么样」。

        部分更新（PATCH 语义）下，单看某个字段的值无法判断是否合法 ——
        比如只提交 ``status=3``，是否需要 ``start_time`` 取决于库里的旧值。
        """
        return {f: submitted.get(f, getattr(existing, f, None)) for f in fields}

    @staticmethod
    def check_amount(total: int | None, *parts: int | None, label: str = "金额") -> None:
        """金额勾稽：``total`` 必须等于各项之和，且全部非负。

        对应库层的 ``ck_order_amount`` / ``ck_bill_amt``。放在服务层是为了
        在写库前就报错，并给出「哪三项对不上」而不是一句 ``IntegrityError``。
        """
        values = [v for v in (total, *parts) if v is not None]
        if any(v < 0 for v in values):
            raise CustomException(msg=f"{label}不能为负数")
        if total is not None and None not in parts and total != sum(parts):
            raise CustomException(
                msg=f"{label}不勾稽：{total} ≠ " + " + ".join(str(p) for p in parts)
            )
