"""计费规则 —— 服务层。"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.modules.eldercare.base.service import EldercareService

from .crud import PriceRuleCRUD
from .model import PriceRuleModel
from .schema import PriceRuleCreateSchema, PriceRuleOutSchema, PriceRuleUpdateSchema


class PriceRuleService(
    EldercareService[PriceRuleModel, PriceRuleCreateSchema, PriceRuleUpdateSchema, PriceRuleOutSchema]
):
    """计费规则服务。

    编号唯一性、关键字检索与分页编排都在 ``EldercareService`` 里完成，
    这里只声明本表的业务码与可检索列。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=PriceRuleCRUD(auth, db),
            out_schema=PriceRuleOutSchema,
            code_field="id",
            search_columns=('rule_version', 'item_id'),
        )
