"""服务人员 —— 服务层。"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.modules.eldercare.base.service import EldercareService

from .crud import CaregiverCRUD
from .model import CaregiverModel
from .schema import CaregiverCreateSchema, CaregiverOutSchema, CaregiverUpdateSchema


class CaregiverService(
    EldercareService[CaregiverModel, CaregiverCreateSchema, CaregiverUpdateSchema, CaregiverOutSchema]
):
    """服务人员服务。

    编号唯一性、关键字检索与分页编排都在 ``EldercareService`` 里完成，
    这里只声明本表的业务码与可检索列。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=CaregiverCRUD(auth, db),
            out_schema=CaregiverOutSchema,
            code_field="caregiver_id",
            search_columns=('name', 'caregiver_id', 'phone'),
        )

    async def before_create(self, data: CaregiverCreateSchema) -> None:
        """创建前校验业务码唯一。"""
        await self.ensure_code_unique(
            getattr(data, "caregiver_id"),
            msg="护理员编号已存在",
        )

    async def before_update(self, id: int, data: CaregiverUpdateSchema, existing: CaregiverModel) -> None:
        """更新前校验：业务码若被修改，同样要求全局唯一。"""
        code = getattr(data, "caregiver_id", None)
        if code is not None and code != getattr(existing, "caregiver_id"):
            await self.ensure_code_unique(code, exclude_id=id, msg="护理员编号已存在")
