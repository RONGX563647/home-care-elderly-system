"""能力评估 —— 服务层。"""

from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.core.exceptions import CustomException
from app.modules.eldercare.base.service import EldercareService, Reference
from app.modules.eldercare.elder.model import ElderModel

from .crud import AssessmentCRUD
from .model import AssessmentModel
from .schema import AssessmentCreateSchema, AssessmentOutSchema, AssessmentUpdateSchema


class AssessmentService(
    EldercareService[AssessmentModel, AssessmentCreateSchema, AssessmentUpdateSchema, AssessmentOutSchema]
):
    """能力评估服务。

    分页、关键字检索、编号唯一性与引用完整性校验都在 ``EldercareService``
    里完成，这里声明本表的业务码、可检索列与被引用的上游表。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=AssessmentCRUD(auth, db),
            out_schema=AssessmentOutSchema,
            code_field="assess_id",
            search_columns=('assess_id', 'elder_id', 'assessor'),
            references=(
                Reference("elder_id", ElderModel, "老人"),
            ),
            unique_msg="评估流水号已存在",
        )

    # ── 手写业务规则以下由开发者维护，生成器只追加、不覆盖 ──

    #: ADL 分数 → 能力等级的分档，与 ``sql/gen_test_data.py`` 的生成口径一致：
    #: <30 重度(3) / <50 中度(2) / <70 轻度(1) / 其余自理(0)
    BANDS: tuple[tuple[int, int], ...] = ((30, 3), (50, 2), (70, 1))
    LEVEL_NAMES = {0: "自理", 1: "轻度失能", 2: "中度失能", 3: "重度失能"}

    async def before_create(self, data: AssessmentCreateSchema) -> None:
        """创建校验：编号唯一、等级与量表分匹配、复评日期晚于评估日。

        等级必须能由分数复算出来 —— 模型注释里写了「保留原始分以便复算」，
        如果服务层不校验，这条设计就是一句空话：上游只改等级不改分数时，
        报表按等级统计、复核按分数复查，两边永远对不上。
        """
        await super().before_create(data)
        self._check_scores(data.adl_score, data.iadl_score, data.level)
        self._check_dates(data.assess_date, data.next_date)

    async def before_update(self, id: int, data: AssessmentUpdateSchema, existing: AssessmentModel) -> None:
        """更新校验：分数或等级任一动，就重新校验两者的匹配关系。"""
        await super().before_update(id, data, existing)
        submitted = self.submitted(data)
        row = self.merged(existing, submitted, ("adl_score", "iadl_score", "level", "assess_date", "next_date"))
        self._check_scores(row["adl_score"], row["iadl_score"], row["level"])
        self._check_dates(row["assess_date"], row["next_date"])

    async def after_update(self, obj: AssessmentModel) -> None:
        """评估「已确认」时把等级回写到老人档案。

        这是本域唯一一处主动跨表写：老人的 ``ability_level`` 决定服务包与补贴
        等级，评估结论不落地，老人档案就会一直停在旧等级。只在
        ``status == 3 已确认`` 时同步 —— 草稿、待复核、公示中、作废的评估
        都还没有行政效力，不能改档案。

        但「已确认」不等于「最新」：修正一份早年的评估（哪怕只改备注）也会走到
        这里，若无条件回写，老人等级会被旧结论覆盖回去。因此只在**本次评估
        仍是该老人最新的已确认评估**时才同步。
        """
        if obj.status != 3:
            return
        if await self._has_newer_confirmed(obj):
            return
        elder = await self.db.scalar(
            select(ElderModel).where(ElderModel.elder_id == obj.elder_id, ElderModel.is_deleted.is_(False))
        )
        if elder is not None and elder.ability_level != obj.level:
            elder.ability_level = obj.level
            await self.db.flush()

    async def after_create(self, obj: AssessmentModel) -> None:
        """直接以「已确认」状态创建的评估同样要回写档案（同样要让位给更新的评估）。"""
        await self.after_update(obj)

    async def _has_newer_confirmed(self, obj: AssessmentModel) -> bool:
        """该老人是否存在比 ``obj`` 更新的已确认评估。

        同日多份评估按主键定先后（后建的为准），否则「同一天复核两次」时
        会拿第一次的结论覆盖第二次。
        """
        stmt = select(AssessmentModel.id).where(
            AssessmentModel.elder_id == obj.elder_id,
            AssessmentModel.status == 3,
            AssessmentModel.is_deleted.is_(False),
            AssessmentModel.id != obj.id,
        )
        newer = await self.db.scalar(
            stmt.where(
                (AssessmentModel.assess_date > obj.assess_date)
                | ((AssessmentModel.assess_date == obj.assess_date) & (AssessmentModel.id > obj.id))
            )
        )
        return newer is not None

    # ── 规则 ──────────────────────────────────────────────────────────

    @classmethod
    def expected_level(cls, adl_score: int) -> int:
        for upper, level in cls.BANDS:
            if adl_score < upper:
                return level
        return 0

    @classmethod
    def _check_scores(cls, adl_score: int, iadl_score: int, level: int) -> None:
        for name, score in (("ADL", adl_score), ("IADL", iadl_score)):
            if not 0 <= score <= 100:
                raise CustomException(msg=f"{name} 分数 {score} 超出 0—100")
        expected = cls.expected_level(adl_score)
        if level != expected:
            raise CustomException(
                msg=f"评定等级 {level}({cls.LEVEL_NAMES.get(level, '?')}) 与 ADL 分数 {adl_score}"
                f" 不符，应为 {expected}({cls.LEVEL_NAMES[expected]})"
            )

    @staticmethod
    def _check_dates(assess_date: date, next_date: date | None) -> None:
        if next_date is not None and next_date <= assess_date:
            raise CustomException(msg=f"复评到期日 {next_date} 必须晚于评估日期 {assess_date}")
