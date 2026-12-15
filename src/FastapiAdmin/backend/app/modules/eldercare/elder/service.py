"""老人档案 —— 服务层。"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.modules.eldercare.base.service import EldercareService

from .crud import ElderCRUD
from .model import ElderModel
from .schema import ElderCreateSchema, ElderOutSchema, ElderUpdateSchema


class ElderService(
    EldercareService[ElderModel, ElderCreateSchema, ElderUpdateSchema, ElderOutSchema]
):
    """老人档案服务。

    编号唯一性、关键字检索与分页编排都在 ``EldercareService`` 里完成，
    这里只声明本表的业务码与可检索列。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=ElderCRUD(auth, db),
            out_schema=ElderOutSchema,
            code_field="elder_id",
            search_columns=('name', 'elder_id', 'id_card', 'phone'),
        )

    async def before_create(self, data: ElderCreateSchema) -> None:
        """创建前校验业务码唯一。"""
        await self.ensure_code_unique(
            getattr(data, "elder_id"),
            msg="老人编号已存在",
        )

    async def before_update(self, id: int, data: ElderUpdateSchema, existing: ElderModel) -> None:
        """更新前校验：业务码若被修改，同样要求全局唯一。"""
        code = getattr(data, "elder_id", None)
        if code is not None and code != getattr(existing, "elder_id"):
            await self.ensure_code_unique(code, exclude_id=id, msg="老人编号已存在")
