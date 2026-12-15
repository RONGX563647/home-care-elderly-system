"""服务项目 —— 服务层。"""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.core.exceptions import CustomException
from app.modules.eldercare.base.service import EldercareService
from app.modules.eldercare.price_rule.model import PriceRuleModel

from .crud import ServiceItemCRUD
from .model import ServiceItemModel
from .schema import ServiceItemCreateSchema, ServiceItemOutSchema, ServiceItemUpdateSchema


class ServiceItemService(
    EldercareService[ServiceItemModel, ServiceItemCreateSchema, ServiceItemUpdateSchema, ServiceItemOutSchema]
):
    """服务项目服务。

    分页、关键字检索、编号唯一性与引用完整性校验都在 ``EldercareService``
    里完成，这里声明本表的业务码、可检索列与被引用的上游表。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=ServiceItemCRUD(auth, db),
            out_schema=ServiceItemOutSchema,
            code_field="item_id",
            search_columns=('item_name', 'item_id'),
            unique_msg="项目编号已存在",
        )

    # ── 手写业务规则以下由开发者维护，生成器只追加、不覆盖 ──

    async def before_create(self, data: ServiceItemCreateSchema) -> None:
        """创建校验：编号唯一、价格与补贴比例范围、单位与时长合理。"""
        await super().before_create(data)
        self._check_values(data.price, data.subsidy_ratio, data.duration)

    async def before_update(self, id: int, data: ServiceItemUpdateSchema, existing: ServiceItemModel) -> None:
        """更新校验：改价格或比例仍须在合法范围内；下架前不得仍有在用规则。

        项目下架后，引用它的计费规则与在途工单都会变成悬空引用。这里只拦
        「下架时仍有生效规则」——在途工单要等服务自然终了，由运营自行安排。
        """
        await super().before_update(id, data, existing)
        submitted = self.submitted(data)
        row = self.merged(existing, submitted, ("price", "subsidy_ratio", "duration", "status"))
        self._check_values(row["price"], row["subsidy_ratio"], row["duration"])

        if row["status"] == 1 and existing.status == 0:
            active = await self.db.scalar(
                select(func.count())
                .select_from(PriceRuleModel)
                .where(
                    PriceRuleModel.item_id == existing.item_id,
                    PriceRuleModel.status == 0,
                    PriceRuleModel.is_deleted.is_(False),
                )
            )
            if active:
                raise CustomException(
                    msg=f"项目 {existing.item_id} 仍有 {active} 条生效的计费规则，请先停用规则再下架"
                )

    @staticmethod
    def _check_values(price: int, subsidy_ratio, duration: int) -> None:
        if price < 0:
            raise CustomException(msg="标准价不能为负数")
        if not 0 <= float(subsidy_ratio) <= 1:
            raise CustomException(msg=f"补贴比例 {subsidy_ratio} 超出 0—1")
        if not 1 <= duration <= 480:
            raise CustomException(msg=f"标准时长 {duration} 分钟超出 1—480")
