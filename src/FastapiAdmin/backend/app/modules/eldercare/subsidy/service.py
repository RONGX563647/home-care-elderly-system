"""补贴台账 —— 服务层。"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.modules.eldercare.base.service import EldercareService

from .crud import SubsidyCRUD
from .model import SubsidyModel
from .schema import SubsidyCreateSchema, SubsidyOutSchema, SubsidyUpdateSchema


class SubsidyService(
    EldercareService[SubsidyModel, SubsidyCreateSchema, SubsidyUpdateSchema, SubsidyOutSchema]
):
    """补贴台账服务。

    编号唯一性、关键字检索与分页编排都在 ``EldercareService`` 里完成，
    这里只声明本表的业务码与可检索列。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=SubsidyCRUD(auth, db),
            out_schema=SubsidyOutSchema,
            code_field="id",
            search_columns=('elder_id', 'order_id', 'auditor'),
        )
