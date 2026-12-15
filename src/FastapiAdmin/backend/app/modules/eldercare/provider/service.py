"""服务商 —— 服务层。"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.modules.eldercare.base.service import EldercareService

from .crud import ProviderCRUD
from .model import ProviderModel
from .schema import ProviderCreateSchema, ProviderOutSchema, ProviderUpdateSchema


class ProviderService(
    EldercareService[ProviderModel, ProviderCreateSchema, ProviderUpdateSchema, ProviderOutSchema]
):
    """服务商服务。

    编号唯一性、关键字检索与分页编排都在 ``EldercareService`` 里完成，
    这里只声明本表的业务码与可检索列。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=ProviderCRUD(auth, db),
            out_schema=ProviderOutSchema,
            code_field="provider_id",
            search_columns=('provider_name', 'provider_id', 'license_no'),
        )

    async def before_create(self, data: ProviderCreateSchema) -> None:
        """创建前校验业务码唯一。"""
        await self.ensure_code_unique(
            getattr(data, "provider_id"),
            msg="服务商编号已存在",
        )

    async def before_update(self, id: int, data: ProviderUpdateSchema, existing: ProviderModel) -> None:
        """更新前校验：业务码若被修改，同样要求全局唯一。"""
        code = getattr(data, "provider_id", None)
        if code is not None and code != getattr(existing, "provider_id"):
            await self.ensure_code_unique(code, exclude_id=id, msg="服务商编号已存在")
