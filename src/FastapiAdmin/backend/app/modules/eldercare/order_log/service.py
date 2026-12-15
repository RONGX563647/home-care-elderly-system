"""工单轨迹 —— 服务层。"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.modules.eldercare.base.service import EldercareService

from .crud import OrderLogCRUD
from .model import OrderLogModel
from .schema import OrderLogCreateSchema, OrderLogOutSchema, OrderLogUpdateSchema


class OrderLogService(
    EldercareService[OrderLogModel, OrderLogCreateSchema, OrderLogUpdateSchema, OrderLogOutSchema]
):
    """工单轨迹服务。

    编号唯一性、关键字检索与分页编排都在 ``EldercareService`` 里完成，
    这里只声明本表的业务码与可检索列。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=OrderLogCRUD(auth, db),
            out_schema=OrderLogOutSchema,
            code_field="id",
            search_columns=('order_id', 'operator'),
        )
