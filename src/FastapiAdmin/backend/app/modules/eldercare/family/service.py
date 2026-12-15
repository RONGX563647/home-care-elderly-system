"""家属联系人 —— 服务层。"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.modules.eldercare.base.service import EldercareService

from .crud import FamilyCRUD
from .model import FamilyModel
from .schema import FamilyCreateSchema, FamilyOutSchema, FamilyUpdateSchema


class FamilyService(
    EldercareService[FamilyModel, FamilyCreateSchema, FamilyUpdateSchema, FamilyOutSchema]
):
    """家属联系人服务。

    编号唯一性、关键字检索与分页编排都在 ``EldercareService`` 里完成，
    这里只声明本表的业务码与可检索列。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=FamilyCRUD(auth, db),
            out_schema=FamilyOutSchema,
            code_field="id",
            search_columns=('name', 'phone'),
        )
