"""信用评分 —— 服务层。"""

import re

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.core.exceptions import CustomException
from app.modules.eldercare.base.service import EldercareService, Reference
from app.modules.eldercare.provider.model import ProviderModel

from .crud import CreditCRUD
from .model import CreditModel
from .schema import CreditCreateSchema, CreditOutSchema, CreditUpdateSchema


class CreditService(
    EldercareService[CreditModel, CreditCreateSchema, CreditUpdateSchema, CreditOutSchema]
):
    """信用评分服务。

    分页、关键字检索、编号唯一性与引用完整性校验都在 ``EldercareService``
    里完成，这里声明本表的业务码、可检索列与被引用的上游表。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=CreditCRUD(auth, db),
            out_schema=CreditOutSchema,
            code_field="id",
            search_columns=('provider_id', 'quarter'),
            references=(
                Reference("provider_id", ProviderModel, "服务商"),
            ),
        )

    # ── 手写业务规则以下由开发者维护，生成器只追加、不覆盖 ──

    #: 季度标识格式：yyyyQ1—Q4
    QUARTER_RE = re.compile(r"^\d{4}Q[1-4]$")

    async def before_create(self, data: CreditCreateSchema) -> None:
        """创建校验：季度格式、分数与准时率范围、「服务商 + 季度」唯一。"""
        await super().before_create(data)
        self._check_values(data.quarter, data.score, data.on_time_rate)
        if await self.crud.get(provider_id=data.provider_id, quarter=data.quarter):
            raise CustomException(msg=f"服务商 {data.provider_id} 的 {data.quarter} 信用记录已存在")

    async def before_update(self, id: int, data: CreditUpdateSchema, existing: CreditModel) -> None:
        """更新校验：分数与准时率范围；改服务商或季度时「服务商 + 季度」仍须唯一。"""
        await super().before_update(id, data, existing)
        submitted = self.submitted(data)
        row = self.merged(existing, submitted, ("provider_id", "quarter", "score", "on_time_rate"))

        self._check_values(row["quarter"], row["score"], row["on_time_rate"])
        # 唯一键是 (服务商, 季度)：只改其中一项同样会产生重复季度，因此两项任一
        # 变动都要按**改之后**的组合重查（曾只查现有服务商、只认季度变化）。
        if "provider_id" in submitted or "quarter" in submitted:
            dup = await self.crud.get(provider_id=row["provider_id"], quarter=row["quarter"])
            if dup and dup.id != id:
                raise CustomException(msg=f"服务商 {row['provider_id']} 的 {row['quarter']} 信用记录已存在")

    @classmethod
    def _check_values(cls, quarter: str, score: int, on_time_rate) -> None:
        if not cls.QUARTER_RE.match(quarter):
            raise CustomException(msg=f"季度标识 {quarter} 不合规，应为 yyyyQ1—Q4")
        if not 0 <= score <= 100:
            raise CustomException(msg=f"信用分 {score} 超出 0—100")
        if not 0 <= float(on_time_rate) <= 100:
            raise CustomException(msg=f"准时率 {on_time_rate} 超出 0—100")
