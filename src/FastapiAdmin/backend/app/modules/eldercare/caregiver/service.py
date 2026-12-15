"""服务人员 —— 服务层。"""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.core.exceptions import CustomException
from app.modules.eldercare.base.service import EldercareService, Reference
from app.modules.eldercare.order.model import OrderModel
from app.modules.eldercare.provider.model import ProviderModel

from .crud import CaregiverCRUD
from .model import CaregiverModel
from .schema import CaregiverCreateSchema, CaregiverOutSchema, CaregiverUpdateSchema


class CaregiverService(
    EldercareService[CaregiverModel, CaregiverCreateSchema, CaregiverUpdateSchema, CaregiverOutSchema]
):
    """服务人员服务。

    分页、关键字检索、编号唯一性与引用完整性校验都在 ``EldercareService``
    里完成，这里声明本表的业务码、可检索列与被引用的上游表。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=CaregiverCRUD(auth, db),
            out_schema=CaregiverOutSchema,
            code_field="caregiver_id",
            search_columns=('name', 'caregiver_id', 'phone'),
            references=(
                Reference("provider_id", ProviderModel, "服务商"),
            ),
            unique_msg="护理员编号已存在",
        )

    # ── 手写业务规则以下由开发者维护，生成器只追加、不覆盖 ──

    async def before_create(self, data: CaregiverCreateSchema) -> None:
        """创建校验：编号唯一、所属服务商在营、证书等级与技能标签自洽。

        护理员只能挂在「在营」的服务商下 —— 服务商已暂停/退出时新录入的
        护理员没有可派的单，数据一进来就是死数据。
        """
        await super().before_create(data)
        await self._check_provider_active(data.provider_id)
        self._check_gender_and_phone(data.gender, data.phone)

    async def before_update(self, id: int, data: CaregiverUpdateSchema, existing: CaregiverModel) -> None:
        """更新校验：换服务商时新东家必须能在营；离职时不得仍处于服务中。"""
        await super().before_update(id, data, existing)
        submitted = self.submitted(data)
        row = self.merged(existing, submitted, ("provider_id", "work_status", "gender", "phone"))

        if "provider_id" in submitted and row["provider_id"] != existing.provider_id:
            await self._check_provider_active(row["provider_id"])
            if await self._has_active_orders(existing.caregiver_id):
                raise CustomException(msg="该护理员仍有未完成工单，不能变更所属服务商")
        if row["work_status"] == 3 and await self._has_active_orders(existing.caregiver_id):
            raise CustomException(msg="该护理员仍有未完成工单，不能置为离职")
        self._check_gender_and_phone(row["gender"], row["phone"])

    async def _check_provider_active(self, provider_id: str) -> None:
        provider = await self.must_get(ProviderModel, label="服务商", provider_id=provider_id)
        if provider.status != 0:
            raise CustomException(msg=f"服务商 {provider_id} 当前状态为 {provider.status}，不能新增或转入护理员")

    async def _has_active_orders(self, caregiver_id: str) -> bool:
        """是否还有派给该护理员、尚未终了的工单（1 已派 / 2 已接 / 3 服务中）。"""
        count = await self.db.scalar(
            select(func.count())
            .select_from(OrderModel)
            .where(
                OrderModel.caregiver_id == caregiver_id,
                OrderModel.status.in_((1, 2, 3)),
                OrderModel.is_deleted.is_(False),
            )
        )
        return bool(count)

    @staticmethod
    def _check_gender_and_phone(gender: str, phone: str) -> None:
        if gender not in ("M", "F"):
            raise CustomException(msg=f"性别 {gender} 只能为 M 或 F")
        if not (phone.isdigit() and len(phone) == 11):
            raise CustomException(msg=f"手机号 {phone} 格式不正确")
