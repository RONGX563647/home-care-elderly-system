"""老人档案 —— 服务层。"""

from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.core.exceptions import CustomException
from app.modules.eldercare.base.service import EldercareService, Reference
from app.modules.eldercare.community.model import CommunityModel

from .crud import ElderCRUD
from .model import ElderModel
from .schema import ElderCreateSchema, ElderOutSchema, ElderUpdateSchema


class ElderService(
    EldercareService[ElderModel, ElderCreateSchema, ElderUpdateSchema, ElderOutSchema]
):
    """老人档案服务。

    分页、关键字检索、编号唯一性与引用完整性校验都在 ``EldercareService``
    里完成，这里声明本表的业务码、可检索列与被引用的上游表。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=ElderCRUD(auth, db),
            out_schema=ElderOutSchema,
            code_field="elder_id",
            search_columns=('name', 'elder_id', 'id_card', 'phone'),
            references=(
                Reference("community_id", CommunityModel, "社区", required=False),
            ),
            unique_msg="老人编号已存在",
        )

    # ── 手写业务规则以下由开发者维护，生成器只追加、不覆盖 ──
    async def before_create(self, data: ElderCreateSchema) -> None:
        """创建校验：编号唯一、身份证合法且唯一、社区存在。

        身份证在这里做三项检查：格式（18 位、末位校验码）、**性别与身份证第
        17 位一致**、出生日期与身份证第 7—14 位一致。前两项是入库前的廉价检查，
        后一项专治「录入时出生日期敲错」—— 这类错误在事后统计年龄结构时会
        直接放大，且无法从已有数据里发现。
        """
        await super().before_create(data)
        id_card = (data.id_card or "").strip().upper()
        if id_card != (data.id_card or ""):
            data.id_card = id_card
        self.check_id_card(id_card, gender=data.gender, birth_date=data.birth_date)
        await self._check_id_card_unique(id_card)

    async def before_update(self, id: int, data: ElderUpdateSchema, existing: ElderModel) -> None:
        """更新校验：改身份证时同样要合法且唯一；改性别/生日要与身份证自洽。"""
        await super().before_update(id, data, existing)
        submitted = self.submitted(data)
        row = self.merged(existing, submitted, ("id_card", "gender", "birth_date", "elder_id"))

        id_card = (row["id_card"] or "").strip().upper()
        if "id_card" in submitted:
            # 与性别/生日的一致性不能只在「单独改性别」时查：同一次提交里
            # 同时改身份证与性别时，两个值必须互相对得上（否则 create 能拦、
            # update 能过，等于更新路径给了个后门）。
            self.check_id_card(id_card, gender=row["gender"], birth_date=row["birth_date"])
            data.id_card = id_card
            await self._check_id_card_unique(id_card, exclude_id=id)
        elif "gender" in submitted or "birth_date" in submitted:
            self.check_id_card(id_card, gender=row["gender"], birth_date=row["birth_date"])

    # ── 身份证规则 ────────────────────────────────────────────────────

    _WEIGHTS = (7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2)
    _CHECK_CODES = "10X98765432"

    @classmethod
    def check_id_card(cls, id_card: str, *, gender: str | None = None, birth_date=None) -> None:
        """校验 18 位身份证：格式、校验码，以及可选的一致性（性别 / 出生日期）。"""
        if len(id_card) != 18 or not id_card[:17].isdigit():
            raise CustomException(msg="身份证号必须为 18 位，前 17 位为数字")
        total = sum(int(c) * w for c, w in zip(id_card[:17], cls._WEIGHTS, strict=True))
        if id_card[17] != cls._CHECK_CODES[total % 11]:
            raise CustomException(msg=f"身份证号校验位错误（应为 {cls._CHECK_CODES[total % 11]}）")

        if gender is not None and gender in ("M", "F"):
            expected = "M" if int(id_card[16]) % 2 == 1 else "F"
            if gender != expected:
                raise CustomException(msg=f"性别与身份证不符：身份证为第 17 位 {id_card[16]}，应为 {expected}")

        if birth_date is not None:
            try:
                card_birth = datetime.strptime(id_card[6:14], "%Y%m%d").date()
            except ValueError as e:
                raise CustomException(msg=f"身份证号中的出生日期 {id_card[6:14]} 不是合法日期") from e
            if card_birth != birth_date:
                raise CustomException(msg=f"出生日期与身份证不符：身份证为 {card_birth}，档案为 {birth_date}")

    async def _check_id_card_unique(self, id_card: str, exclude_id: int | None = None) -> None:
        """身份证全局唯一。走 ``crud`` 是为了自动排除软删除行。"""
        other = await self.crud.get(id_card=id_card)
        if other and other.id != exclude_id:
            raise CustomException(msg="身份证号已存在")
