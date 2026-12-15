"""设备事件 —— 服务层。"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.modules.eldercare.base.service import EldercareService

from .crud import DeviceEventCRUD
from .model import DeviceEventModel
from .schema import DeviceEventCreateSchema, DeviceEventOutSchema, DeviceEventUpdateSchema


class DeviceEventService(
    EldercareService[DeviceEventModel, DeviceEventCreateSchema, DeviceEventUpdateSchema, DeviceEventOutSchema]
):
    """设备事件服务。

    编号唯一性、关键字检索与分页编排都在 ``EldercareService`` 里完成，
    这里只声明本表的业务码与可检索列。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=DeviceEventCRUD(auth, db),
            out_schema=DeviceEventOutSchema,
            code_field="id",
            search_columns=('device_id',),
        )
