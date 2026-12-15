"""投诉工单 —— 服务层。"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.modules.eldercare.base.service import EldercareService

from .crud import ComplaintCRUD
from .model import ComplaintModel
from .schema import ComplaintCreateSchema, ComplaintOutSchema, ComplaintUpdateSchema


class ComplaintService(
    EldercareService[ComplaintModel, ComplaintCreateSchema, ComplaintUpdateSchema, ComplaintOutSchema]
):
    """投诉工单服务。

    编号唯一性、关键字检索与分页编排都在 ``EldercareService`` 里完成，
    这里只声明本表的业务码与可检索列。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=ComplaintCRUD(auth, db),
            out_schema=ComplaintOutSchema,
            code_field="complaint_id",
            search_columns=('complaint_id', 'elder_id', 'content', 'handler'),
        )

    async def before_create(self, data: ComplaintCreateSchema) -> None:
        """创建前校验业务码唯一。"""
        await self.ensure_code_unique(
            getattr(data, "complaint_id"),
            msg="投诉编号已存在",
        )

    async def before_update(self, id: int, data: ComplaintUpdateSchema, existing: ComplaintModel) -> None:
        """更新前校验：业务码若被修改，同样要求全局唯一。"""
        code = getattr(data, "complaint_id", None)
        if code is not None and code != getattr(existing, "complaint_id"):
            await self.ensure_code_unique(code, exclude_id=id, msg="投诉编号已存在")
