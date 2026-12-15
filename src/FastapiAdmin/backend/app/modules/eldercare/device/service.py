"""智能设备 —— 服务层。"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.modules.eldercare.base.service import EldercareService

from .crud import DeviceCRUD
from .model import DeviceModel
from .schema import DeviceCreateSchema, DeviceOutSchema, DeviceUpdateSchema


class DeviceService(
    EldercareService[DeviceModel, DeviceCreateSchema, DeviceUpdateSchema, DeviceOutSchema]
):
    """智能设备服务。

    编号唯一性、关键字检索与分页编排都在 ``EldercareService`` 里完成，
    这里只声明本表的业务码与可检索列。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=DeviceCRUD(auth, db),
            out_schema=DeviceOutSchema,
            code_field="device_id",
            search_columns=('device_id', 'device_sn', 'elder_id'),
        )

    async def before_create(self, data: DeviceCreateSchema) -> None:
        """创建前校验业务码唯一。"""
        await self.ensure_code_unique(
            getattr(data, "device_id"),
            msg="设备编号已存在",
        )

    async def before_update(self, id: int, data: DeviceUpdateSchema, existing: DeviceModel) -> None:
        """更新前校验：业务码若被修改，同样要求全局唯一。"""
        code = getattr(data, "device_id", None)
        if code is not None and code != getattr(existing, "device_id"):
            await self.ensure_code_unique(code, exclude_id=id, msg="设备编号已存在")
