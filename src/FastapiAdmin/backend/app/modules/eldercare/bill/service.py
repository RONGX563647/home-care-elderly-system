"""账单 —— 服务层。"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.modules.eldercare.base.service import EldercareService

from .crud import BillCRUD
from .model import BillModel
from .schema import BillCreateSchema, BillOutSchema, BillUpdateSchema


class BillService(
    EldercareService[BillModel, BillCreateSchema, BillUpdateSchema, BillOutSchema]
):
    """账单服务。

    编号唯一性、关键字检索与分页编排都在 ``EldercareService`` 里完成，
    这里只声明本表的业务码与可检索列。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=BillCRUD(auth, db),
            out_schema=BillOutSchema,
            code_field="bill_id",
            search_columns=('bill_id', 'order_id', 'elder_id'),
        )

    async def before_create(self, data: BillCreateSchema) -> None:
        """创建前校验业务码唯一。"""
        await self.ensure_code_unique(
            getattr(data, "bill_id"),
            msg="账单编号已存在",
        )

    async def before_update(self, id: int, data: BillUpdateSchema, existing: BillModel) -> None:
        """更新前校验：业务码若被修改，同样要求全局唯一。"""
        code = getattr(data, "bill_id", None)
        if code is not None and code != getattr(existing, "bill_id"):
            await self.ensure_code_unique(code, exclude_id=id, msg="账单编号已存在")
