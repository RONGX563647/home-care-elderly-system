"""能力评估 —— 服务层。"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.modules.eldercare.base.service import EldercareService

from .crud import AssessmentCRUD
from .model import AssessmentModel
from .schema import AssessmentCreateSchema, AssessmentOutSchema, AssessmentUpdateSchema


class AssessmentService(
    EldercareService[AssessmentModel, AssessmentCreateSchema, AssessmentUpdateSchema, AssessmentOutSchema]
):
    """能力评估服务。

    编号唯一性、关键字检索与分页编排都在 ``EldercareService`` 里完成，
    这里只声明本表的业务码与可检索列。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=AssessmentCRUD(auth, db),
            out_schema=AssessmentOutSchema,
            code_field="assess_id",
            search_columns=('assess_id', 'elder_id', 'assessor'),
        )

    async def before_create(self, data: AssessmentCreateSchema) -> None:
        """创建前校验业务码唯一。"""
        await self.ensure_code_unique(
            getattr(data, "assess_id"),
            msg="评估流水号已存在",
        )

    async def before_update(self, id: int, data: AssessmentUpdateSchema, existing: AssessmentModel) -> None:
        """更新前校验：业务码若被修改，同样要求全局唯一。"""
        code = getattr(data, "assess_id", None)
        if code is not None and code != getattr(existing, "assess_id"):
            await self.ensure_code_unique(code, exclude_id=id, msg="评估流水号已存在")
