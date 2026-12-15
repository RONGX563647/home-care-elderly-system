"""家属联系人 —— 服务层。"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.core.exceptions import CustomException
from app.modules.eldercare.base.service import EldercareService, Reference
from app.modules.eldercare.elder.model import ElderModel

from .crud import FamilyCRUD
from .model import FamilyModel
from .schema import FamilyCreateSchema, FamilyOutSchema, FamilyUpdateSchema


class FamilyService(
    EldercareService[FamilyModel, FamilyCreateSchema, FamilyUpdateSchema, FamilyOutSchema]
):
    """家属联系人服务。

    分页、关键字检索、编号唯一性与引用完整性校验都在 ``EldercareService``
    里完成，这里声明本表的业务码、可检索列与被引用的上游表。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=FamilyCRUD(auth, db),
            out_schema=FamilyOutSchema,
            code_field="id",
            search_columns=('name', 'phone'),
            references=(
                Reference("elder_id", ElderModel, "老人"),
            ),
        )

    # ── 手写业务规则以下由开发者维护，生成器只追加、不覆盖 ──

    async def before_create(self, data: FamilyCreateSchema) -> None:
        """创建校验：老人存在、联系电话格式、监护人唯一、紧急联系人至少一人。

        监护人只能有一位 —— 法律意义上的监护权不共享；出现两位监护人时，
        危急情况下系统无法决定该通知谁。紧急联系人则可以有多位。
        """
        await super().before_create(data)
        self._check_phone(data.phone)
        await self._check_single_guardian(data.elder_id, data.is_guardian)

    async def before_update(self, id: int, data: FamilyUpdateSchema, existing: FamilyModel) -> None:
        """更新校验：改电话要合法；把家属设为监护人时同样要求唯一。"""
        await super().before_update(id, data, existing)
        submitted = self.submitted(data)
        row = self.merged(existing, submitted, ("elder_id", "phone", "is_guardian"))
        self._check_phone(row["phone"])
        if row["is_guardian"] == 1:
            # 家属可以被改挂到另一位老人名下：监护人唯一性必须按**改之后**的老人
            # 判，否则「把 B 老人的家属改挂到 A」会造出两个监护人。
            await self._check_single_guardian(row["elder_id"], 1, exclude_id=id)

    @staticmethod
    def _check_phone(phone: str) -> None:
        if not (phone.isdigit() and len(phone) in (7, 8, 11, 12)):
            raise CustomException(msg=f"联系电话 {phone} 格式不正确")

    async def _check_single_guardian(self, elder_id: str, is_guardian: int, exclude_id: int | None = None) -> None:
        if is_guardian != 1:
            return
        other = await self.crud.get(elder_id=elder_id, is_guardian=1)
        if other and other.id != exclude_id:
            raise CustomException(msg=f"老人 {elder_id} 已有监护人（{other.name}），请先取消原监护人")
