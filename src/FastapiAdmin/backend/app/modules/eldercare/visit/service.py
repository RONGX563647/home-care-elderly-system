"""回访记录 —— 服务层。"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.modules.eldercare.base.service import EldercareService

from .crud import VisitCRUD
from .model import VisitModel
from .schema import VisitCreateSchema, VisitOutSchema, VisitUpdateSchema


class VisitService(
    EldercareService[VisitModel, VisitCreateSchema, VisitUpdateSchema, VisitOutSchema]
):
    """回访记录服务。

    编号唯一性、关键字检索与分页编排都在 ``EldercareService`` 里完成，
    这里只声明本表的业务码与可检索列。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=VisitCRUD(auth, db),
            out_schema=VisitOutSchema,
            code_field="id",
            search_columns=('order_id', 'elder_id', 'visitor'),
        )
