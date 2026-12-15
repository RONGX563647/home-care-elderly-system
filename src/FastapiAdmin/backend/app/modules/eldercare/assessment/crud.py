"""能力评估 —— 数据访问层。"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.modules.eldercare.base.crud import EldercareCRUD

from .model import AssessmentModel
from .schema import AssessmentCreateSchema, AssessmentUpdateSchema


class AssessmentCRUD(EldercareCRUD[AssessmentModel, AssessmentCreateSchema, AssessmentUpdateSchema]):
    """能力评估数据层。

    泛型参数让 ``page(out_schema=...)`` / ``create(data=...)`` 在静态检查期就有类型，
    运行时行为全部继承自 ``EldercareCRUD`` —— 包括本域定制的软删除语义。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(model=AssessmentModel, auth=auth, db=db)
