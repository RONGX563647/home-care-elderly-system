"""信用评分 —— 服务层。"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.modules.eldercare.base.service import EldercareService

from .crud import CreditCRUD
from .model import CreditModel
from .schema import CreditCreateSchema, CreditOutSchema, CreditUpdateSchema


class CreditService(
    EldercareService[CreditModel, CreditCreateSchema, CreditUpdateSchema, CreditOutSchema]
):
    """信用评分服务。

    编号唯一性、关键字检索与分页编排都在 ``EldercareService`` 里完成，
    这里只声明本表的业务码与可检索列。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=CreditCRUD(auth, db),
            out_schema=CreditOutSchema,
            code_field="id",
            search_columns=('provider_id', 'quarter'),
        )
