"""监管检查 —— 服务层。"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.modules.eldercare.base.service import EldercareService

from .crud import SupervisionCRUD
from .model import SupervisionModel
from .schema import SupervisionCreateSchema, SupervisionOutSchema, SupervisionUpdateSchema


class SupervisionService(
    EldercareService[SupervisionModel, SupervisionCreateSchema, SupervisionUpdateSchema, SupervisionOutSchema]
):
    """监管检查服务。

    编号唯一性、关键字检索与分页编排都在 ``EldercareService`` 里完成，
    这里只声明本表的业务码与可检索列。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=SupervisionCRUD(auth, db),
            out_schema=SupervisionOutSchema,
            code_field="id",
            search_columns=('provider_id', 'inspector'),
        )
