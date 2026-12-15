"""服务商 —— 服务层。"""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.core.exceptions import CustomException
from app.modules.eldercare.base.service import EldercareService
from app.modules.eldercare.caregiver.model import CaregiverModel

from .crud import ProviderCRUD
from .model import ProviderModel
from .schema import ProviderCreateSchema, ProviderOutSchema, ProviderUpdateSchema


class ProviderService(
    EldercareService[ProviderModel, ProviderCreateSchema, ProviderUpdateSchema, ProviderOutSchema]
):
    """服务商服务。

    分页、关键字检索、编号唯一性与引用完整性校验都在 ``EldercareService``
    里完成，这里声明本表的业务码、可检索列与被引用的上游表。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=ProviderCRUD(auth, db),
            out_schema=ProviderOutSchema,
            code_field="provider_id",
            search_columns=('provider_name', 'provider_id', 'license_no'),
            unique_msg="服务商编号已存在",
        )

    # ── 手写业务规则以下由开发者维护，生成器只追加、不覆盖 ──

    async def before_create(self, data: ProviderCreateSchema) -> None:
        """创建校验：编号与资质编号唯一、评级与信用分范围。"""
        await super().before_create(data)
        self._check_values(data.rating, data.credit_score)
        if await self.db.scalar(select(ProviderModel).where(ProviderModel.license_no == data.license_no)):
            raise CustomException(msg=f"资质编号 {data.license_no} 已被占用")

    async def before_update(self, id: int, data: ProviderUpdateSchema, existing: ProviderModel) -> None:
        """更新校验：评级/信用分范围、资质编号唯一、退出前服务商名下不得有在岗护理员。"""
        await super().before_update(id, data, existing)
        submitted = self.submitted(data)
        row = self.merged(existing, submitted, ("rating", "credit_score", "license_no", "status"))

        self._check_values(row["rating"], row["credit_score"])
        if "license_no" in submitted and row["license_no"] != existing.license_no:
            dup = await self.db.scalar(
                select(ProviderModel).where(ProviderModel.license_no == row["license_no"])
            )
            if dup and dup.id != id:
                raise CustomException(msg=f"资质编号 {row['license_no']} 已被占用")
        if row["status"] == 2 and existing.status != 2:
            active = await self.db.scalar(
                select(func.count())
                .select_from(CaregiverModel)
                .where(
                    CaregiverModel.provider_id == existing.provider_id,
                    CaregiverModel.work_status != 3,
                    CaregiverModel.is_deleted.is_(False),
                )
            )
            if active:
                raise CustomException(
                    msg=f"服务商 {existing.provider_id} 仍有 {active} 名在岗护理员，请先办理离职再退出"
                )

    @staticmethod
    def _check_values(rating, credit_score: int) -> None:
        if not 0 <= float(rating) <= 5:
            raise CustomException(msg=f"评级 {rating} 超出 0—5")
        if not 0 <= credit_score <= 100:
            raise CustomException(msg=f"信用分 {credit_score} 超出 0—100")
