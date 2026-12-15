"""服务项目 —— 服务层。"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.modules.eldercare.base.service import EldercareService

from .crud import ServiceItemCRUD
from .model import ServiceItemModel
from .schema import ServiceItemCreateSchema, ServiceItemOutSchema, ServiceItemUpdateSchema


class ServiceItemService(
    EldercareService[ServiceItemModel, ServiceItemCreateSchema, ServiceItemUpdateSchema, ServiceItemOutSchema]
):
    """服务项目服务。

    编号唯一性、关键字检索与分页编排都在 ``EldercareService`` 里完成，
    这里只声明本表的业务码与可检索列。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=ServiceItemCRUD(auth, db),
            out_schema=ServiceItemOutSchema,
            code_field="item_id",
            search_columns=('item_name', 'item_id'),
        )

    async def before_create(self, data: ServiceItemCreateSchema) -> None:
        """创建前校验业务码唯一。"""
        await self.ensure_code_unique(
            getattr(data, "item_id"),
            msg="项目编号已存在",
        )

    async def before_update(self, id: int, data: ServiceItemUpdateSchema, existing: ServiceItemModel) -> None:
        """更新前校验：业务码若被修改，同样要求全局唯一。"""
        code = getattr(data, "item_id", None)
        if code is not None and code != getattr(existing, "item_id"):
            await self.ensure_code_unique(code, exclude_id=id, msg="项目编号已存在")
