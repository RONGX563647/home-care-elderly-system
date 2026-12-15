"""计费规则 —— 服务层。"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.core.exceptions import CustomException
from app.modules.eldercare.base.service import EldercareService, Reference
from app.modules.eldercare.service_item.model import ServiceItemModel

from .crud import PriceRuleCRUD
from .model import PriceRuleModel
from .schema import PriceRuleCreateSchema, PriceRuleOutSchema, PriceRuleUpdateSchema


class PriceRuleService(
    EldercareService[PriceRuleModel, PriceRuleCreateSchema, PriceRuleUpdateSchema, PriceRuleOutSchema]
):
    """计费规则服务。

    分页、关键字检索、编号唯一性与引用完整性校验都在 ``EldercareService``
    里完成，这里声明本表的业务码、可检索列与被引用的上游表。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=PriceRuleCRUD(auth, db),
            out_schema=PriceRuleOutSchema,
            code_field="id",
            search_columns=('rule_version', 'item_id'),
            references=(
                Reference("item_id", ServiceItemModel, "服务项目"),
            ),
        )

    # ── 手写业务规则以下由开发者维护，生成器只追加、不覆盖 ──

    async def before_create(self, data: PriceRuleCreateSchema) -> None:
        """创建校验：三列业务主键唯一、生效区间合法、比例与价格单调。

        计费规则是工单金额的唯一依据（``rule_version`` 指向这里），同一版本下
        「项目 + 补贴类型」必须唯一，否则复算时不知道该用哪一行。
        """
        await super().before_create(data)
        self._check_dates(data.effective_date, data.expire_date)
        self._check_values(data.price, data.subsidy_ratio)
        await self._check_item_listed(data.item_id)
        if await self.crud.get(
            rule_version=data.rule_version, item_id=data.item_id, subsidy_type=data.subsidy_type
        ):
            raise CustomException(
                msg=f"规则 {data.rule_version} 下项目 {data.item_id} + 补贴类型 {data.subsidy_type} 已存在"
            )

    async def before_update(self, id: int, data: PriceRuleUpdateSchema, existing: PriceRuleModel) -> None:
        """更新校验：改版本/项目/补贴类型时三列仍须唯一；改日期仍须自洽。"""
        await super().before_update(id, data, existing)
        submitted = self.submitted(data)
        row = self.merged(
            existing, submitted, ("rule_version", "item_id", "subsidy_type", "price", "subsidy_ratio", "effective_date", "expire_date")
        )
        self._check_dates(row["effective_date"], row["expire_date"])
        self._check_values(row["price"], row["subsidy_ratio"])
        if "item_id" in submitted:
            await self._check_item_listed(row["item_id"])

        key_cols = ("rule_version", "item_id", "subsidy_type")
        if any(k in submitted for k in key_cols):
            dup = await self.crud.get(**{k: row[k] for k in key_cols})
            if dup and dup.id != id:
                raise CustomException(
                    msg=f"规则 {row['rule_version']} 下项目 {row['item_id']} + 补贴类型 {row['subsidy_type']} 已存在"
                )

    async def _check_item_listed(self, item_id: str) -> None:
        """已下架的服务项目不能再定新价 —— 与「下架前先停规则」是同一条锁的两面。

        ``ServiceItemService`` 只拦「下架时仍有生效规则」，反方向（项目已下架、
        却新建或改挂一条生效规则）不管，于是可以绕过下架检查：先把规则停用、
        把项目下架，再新建一条生效规则，项目就带着在用规则「复活」了。
        """
        item = await self.must_get(ServiceItemModel, label="服务项目", item_id=item_id)
        if item.status == 1:
            raise CustomException(msg=f"服务项目 {item_id} 已下架，不能为其配置计费规则")

    @staticmethod
    def _check_dates(effective_date, expire_date) -> None:
        if expire_date is not None and expire_date < effective_date:
            raise CustomException(msg=f"失效日期 {expire_date} 不能早于生效日期 {effective_date}")

    @staticmethod
    def _check_values(price: int, subsidy_ratio) -> None:
        if price < 0:
            raise CustomException(msg="价格不能为负数")
        if not 0 <= float(subsidy_ratio) <= 1:
            raise CustomException(msg=f"补贴比例 {subsidy_ratio} 超出 0—1")
