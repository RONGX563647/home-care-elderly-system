"""回访记录 —— 服务层。"""

from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.core.exceptions import CustomException
from app.modules.eldercare.base.service import EldercareService, Reference
from app.modules.eldercare.elder.model import ElderModel
from app.modules.eldercare.order.model import OrderModel

from .crud import VisitCRUD
from .model import VisitModel
from .schema import VisitCreateSchema, VisitOutSchema, VisitUpdateSchema


class VisitService(
    EldercareService[VisitModel, VisitCreateSchema, VisitUpdateSchema, VisitOutSchema]
):
    """回访记录服务。

    分页、关键字检索、编号唯一性与引用完整性校验都在 ``EldercareService``
    里完成，这里声明本表的业务码、可检索列与被引用的上游表。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=VisitCRUD(auth, db),
            out_schema=VisitOutSchema,
            code_field="id",
            search_columns=('order_id', 'elder_id', 'visitor'),
            references=(
                Reference("order_id", OrderModel, "工单"),
                Reference("elder_id", ElderModel, "老人"),
            ),
        )

    # ── 手写业务规则以下由开发者维护，生成器只追加、不覆盖 ──

    async def before_create(self, data: VisitCreateSchema) -> None:
        """创建校验：工单与老人匹配、回访时间不早于工单计划时间、满意度在 1—5。

        回访是「服务真实发生」的旁证之一，时间早于计划时间说明数据填反了。
        """
        await super().before_create(data)
        self._check_satisfaction(data.satisfaction)
        await self._check_order(data.order_id, data.elder_id, data.visit_time)

    async def before_update(self, id: int, data: VisitUpdateSchema, existing: VisitModel) -> None:
        """更新校验：改工单/时间/满意度时同样要自洽。"""
        await super().before_update(id, data, existing)
        submitted = self.submitted(data)
        row = self.merged(existing, submitted, ("order_id", "elder_id", "visit_time", "satisfaction"))
        self._check_satisfaction(row["satisfaction"])
        if "order_id" in submitted or "elder_id" in submitted or "visit_time" in submitted:
            await self._check_order(row["order_id"], row["elder_id"], row["visit_time"])

    @staticmethod
    def _check_satisfaction(satisfaction: int | None) -> None:
        """满意度允许为空：多次回访未接通时强行填默认值会拉偏均值。"""
        if satisfaction is not None and not 1 <= satisfaction <= 5:
            raise CustomException(msg=f"满意度 {satisfaction} 超出 1—5")

    async def _check_order(self, order_id: str, elder_id: str, visit_time: datetime) -> None:
        order = await self.must_get(OrderModel, label="工单", order_id=order_id)
        if order.elder_id != elder_id:
            raise CustomException(msg=f"回访老人 {elder_id} 与工单老人 {order.elder_id} 不一致")
        # 两边的时区属性不一定一致（MySQL 往返带时区，SQLite 存 naive）：统一后再比，
        # 否则同一段入参在 SQLite 上直接 500。
        if self.as_aware(visit_time) < self.as_aware(order.plan_time):
            raise CustomException(msg=f"回访时间 {visit_time} 早于工单计划时间 {order.plan_time}")
