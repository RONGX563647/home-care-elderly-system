"""投诉工单 —— 服务层。"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.core.exceptions import CustomException
from app.modules.eldercare.base.service import EldercareService, Reference
from app.modules.eldercare.elder.model import ElderModel
from app.modules.eldercare.order.model import OrderModel

from .crud import ComplaintCRUD
from .model import ComplaintModel
from .schema import ComplaintCreateSchema, ComplaintOutSchema, ComplaintUpdateSchema


class ComplaintService(
    EldercareService[ComplaintModel, ComplaintCreateSchema, ComplaintUpdateSchema, ComplaintOutSchema]
):
    """投诉工单服务。

    分页、关键字检索、编号唯一性与引用完整性校验都在 ``EldercareService``
    里完成，这里声明本表的业务码、可检索列与被引用的上游表。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=ComplaintCRUD(auth, db),
            out_schema=ComplaintOutSchema,
            code_field="complaint_id",
            search_columns=('complaint_id', 'elder_id', 'content', 'handler'),
            references=(
                Reference("elder_id", ElderModel, "老人"),
                Reference("order_id", OrderModel, "工单", required=False),
            ),
            unique_msg="投诉编号已存在",
        )

    # ── 手写业务规则以下由开发者维护，生成器只追加、不覆盖 ──

    #: 状态机：0 待受理 → 1 处理中 → 2 已办结 / 3 已回退
    TRANSITIONS: dict[int, set[int]] = {0: {1, 3}, 1: {2, 3}, 2: set(), 3: {1}}

    async def before_create(self, data: ComplaintCreateSchema) -> None:
        """创建校验：编号唯一、关联工单确属该老人、初始状态只能是待受理。"""
        await super().before_create(data)
        if data.status != 0:
            raise CustomException(msg=f"新建投诉只能为待受理(0)，实际为 {data.status}")
        if data.handler or data.handle_result or data.handle_time:
            raise CustomException(msg="新建投诉不应带处理人与处理结果")
        await self._check_order_owner(data.order_id, data.elder_id)

    async def before_update(self, id: int, data: ComplaintUpdateSchema, existing: ComplaintModel) -> None:
        """更新校验：状态按状态机流转，办结必须有处理结论与处理时间。"""
        await super().before_update(id, data, existing)
        submitted = self.submitted(data)
        row = self.merged(
            existing, submitted, ("status", "handler", "handle_result", "handle_time", "order_id", "elder_id")
        )

        if row["status"] != existing.status:
            allowed = self.TRANSITIONS.get(existing.status, set())
            if row["status"] not in allowed:
                raise CustomException(
                    msg=f"投诉状态不能从 {existing.status} 直接变为 {row['status']}（允许：{sorted(allowed) or '终态'}）"
                )

        if row["status"] == 2:
            if not row["handle_result"]:
                raise CustomException(msg="已办结的投诉必须填写处理结果")
            if row["handle_time"] is None:
                raise CustomException(msg="已办结的投诉必须填写处理时间")

        if "order_id" in submitted or "elder_id" in submitted:
            await self._check_order_owner(row["order_id"], row["elder_id"])

    async def _check_order_owner(self, order_id: str | None, elder_id: str) -> None:
        """投诉指向的工单必须属于同一位老人，否则投诉对象错位。"""
        if not order_id:
            return
        order = await self.must_get(OrderModel, label="工单", order_id=order_id)
        if order.elder_id != elder_id:
            raise CustomException(msg=f"投诉老人 {elder_id} 与工单老人 {order.elder_id} 不一致")
