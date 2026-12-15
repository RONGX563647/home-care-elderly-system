"""工单轨迹 —— 服务层。"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.core.exceptions import CustomException
from app.modules.eldercare.base.service import EldercareService, Reference
from app.modules.eldercare.order.model import OrderModel

from .crud import OrderLogCRUD
from .model import OrderLogModel
from .schema import OrderLogCreateSchema, OrderLogOutSchema, OrderLogUpdateSchema


class OrderLogService(
    EldercareService[OrderLogModel, OrderLogCreateSchema, OrderLogUpdateSchema, OrderLogOutSchema]
):
    """工单轨迹服务。

    分页、关键字检索、编号唯一性与引用完整性校验都在 ``EldercareService``
    里完成，这里声明本表的业务码、可检索列与被引用的上游表。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=OrderLogCRUD(auth, db),
            out_schema=OrderLogOutSchema,
            code_field="id",
            search_columns=('order_id', 'operator'),
            references=(
                Reference("order_id", OrderModel, "工单"),
            ),
        )

    # ── 手写业务规则以下由开发者维护，生成器只追加、不覆盖 ──

    #: 状态从 A 变到 B 时，轨迹里 ``event_type`` 应该是什么（与 OrderService 口径一致）
    #: 取消（→9）从 0—3 任一状态都能发生，统一记事件 7「取消」。
    EVENT_OF_TRANSITION: dict[tuple[int, int], int] = {
        (0, 1): 2, (1, 2): 3, (2, 3): 4, (3, 4): 5, (4, 5): 6,
        (0, 9): 7, (1, 9): 7, (2, 9): 7, (3, 9): 7,
    }

    async def before_create(self, data: OrderLogCreateSchema) -> None:
        """创建校验：工单存在、事件时间不早于工单创建时间、签到签退事件必须带定位。

        轨迹是「服务真实发生」的举证材料。签到没有坐标就无法证明护理员确实
        到了老人家，这条检查是 V11 的前置条件 —— 轨迹写了但没有定位，等于没写。
        """
        await super().before_create(data)
        order = await self.must_get(OrderModel, label="工单", order_id=data.order_id)

        created = self.as_aware(order.created_time)
        if self.as_aware(data.event_time) < created:
            raise CustomException(
                msg=f"事件时间 {data.event_time} 早于工单创建时间 {order.created_time}"
            )
        if data.event_type in (4, 5) and (data.lng is None or data.lat is None):
            raise CustomException(msg="签到/签退事件必须带经纬度")
        self._check_transition_event(data)

    async def before_update(self, id: int, data: OrderLogUpdateSchema, existing: OrderLogModel) -> None:
        """更新校验：签到签退事件的定位不能被清空。

        轨迹表只追加不修改，但接口暴露了 PUT：允许改备注，不允许把举证材料
        抹掉——清空签到坐标等于抹去「护理员确实到场」的唯一凭据。
        """
        await super().before_update(id, data, existing)
        row = self.merged(existing, self.submitted(data), ("event_time", "event_type", "lng", "lat"))
        if row["event_type"] in (4, 5) and (row["lng"] is None or row["lat"] is None):
            raise CustomException(msg="签到/签退事件必须带经纬度")

    @staticmethod
    def _check_transition_event(data: OrderLogCreateSchema) -> None:
        """带状态变迁的事件，其 ``event_type`` 必须与 ``(from_status, to_status)`` 匹配。"""
        if data.from_status is None or data.to_status is None:
            return
        if data.from_status == data.to_status:
            return
        expected = OrderLogService.EVENT_OF_TRANSITION.get((data.from_status, data.to_status))
        if expected is None:
            raise CustomException(
                msg=f"不存在的状态变迁 {data.from_status}→{data.to_status}"
            )
        if data.event_type != expected:
            raise CustomException(
                msg=f"状态变迁 {data.from_status}→{data.to_status} 对应事件类型应为 {expected}，实际为 {data.event_type}"
            )
