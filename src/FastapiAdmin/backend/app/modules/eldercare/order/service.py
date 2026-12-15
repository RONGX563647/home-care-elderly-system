"""服务工单 —— 服务层。"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.modules.eldercare.base.service import EldercareService

from .crud import OrderCRUD
from .model import OrderModel
from .schema import OrderCreateSchema, OrderOutSchema, OrderUpdateSchema


class OrderService(
    EldercareService[OrderModel, OrderCreateSchema, OrderUpdateSchema, OrderOutSchema]
):
    """服务工单服务。

    编号唯一性、关键字检索与分页编排都在 ``EldercareService`` 里完成，
    这里只声明本表的业务码与可检索列。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=OrderCRUD(auth, db),
            out_schema=OrderOutSchema,
            code_field="order_id",
            search_columns=('order_id', 'elder_id', 'creator'),
        )

    async def before_create(self, data: OrderCreateSchema) -> None:
        """创建前校验业务码唯一。"""
        await self.ensure_code_unique(
            getattr(data, "order_id"),
            msg="工单编号已存在",
        )

    async def before_update(self, id: int, data: OrderUpdateSchema, existing: OrderModel) -> None:
        """更新前校验：业务码若被修改，同样要求全局唯一。"""
        code = getattr(data, "order_id", None)
        if code is not None and code != getattr(existing, "order_id"):
            await self.ensure_code_unique(code, exclude_id=id, msg="工单编号已存在")
