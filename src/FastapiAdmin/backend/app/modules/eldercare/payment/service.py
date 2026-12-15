"""支付流水 —— 服务层。"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.modules.eldercare.base.service import EldercareService

from .crud import PaymentCRUD
from .model import PaymentModel
from .schema import PaymentCreateSchema, PaymentOutSchema, PaymentUpdateSchema


class PaymentService(
    EldercareService[PaymentModel, PaymentCreateSchema, PaymentUpdateSchema, PaymentOutSchema]
):
    """支付流水服务。

    编号唯一性、关键字检索与分页编排都在 ``EldercareService`` 里完成，
    这里只声明本表的业务码与可检索列。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=PaymentCRUD(auth, db),
            out_schema=PaymentOutSchema,
            code_field="id",
            search_columns=('bill_id', 'trade_no'),
        )
