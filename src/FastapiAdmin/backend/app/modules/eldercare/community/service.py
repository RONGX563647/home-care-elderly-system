"""社区网格 —— 服务层。"""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.core.exceptions import CustomException
from app.modules.eldercare.base.service import EldercareService
from app.modules.eldercare.elder.model import ElderModel

from .crud import CommunityCRUD
from .model import CommunityModel
from .schema import CommunityCreateSchema, CommunityOutSchema, CommunityUpdateSchema


class CommunityService(
    EldercareService[CommunityModel, CommunityCreateSchema, CommunityUpdateSchema, CommunityOutSchema]
):
    """社区网格服务。

    分页、关键字检索、编号唯一性与引用完整性校验都在 ``EldercareService``
    里完成，这里声明本表的业务码、可检索列与被引用的上游表。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=CommunityCRUD(auth, db),
            out_schema=CommunityOutSchema,
            code_field="community_id",
            search_columns=('community_name', 'community_id', 'grid_code'),
            unique_msg="社区编号已存在",
        )

    # ── 手写业务规则以下由开发者维护，生成器只追加、不覆盖 ──

    async def before_create(self, data: CommunityCreateSchema) -> None:
        """创建校验：编号唯一、行政区划码与网格编号格式、经纬度落在上海范围。

        新建社区的 ``elder_count`` 只能是 0：老人档案必须挂在已存在的社区下，
        创建那一刻不可能已经有人，直接写个非零值就是在给看板埋假数。统计值
        由 ``recount_elders`` 在老人落档后回写，与更新路径同一口径。
        """
        await super().before_create(data)
        self._check_codes(data.street_code, data.grid_code)
        self._check_lnglat(data.lng, data.lat)
        if data.elder_count < 0:
            raise CustomException(msg="在册老人数不能为负数")
        if data.elder_count != 0:
            raise CustomException(
                msg=f"新建社区的在册老人数应为 0，实际为 {data.elder_count}；"
                f"档案落库后请调用 recount_elders 统计"
            )

    async def before_update(self, id: int, data: CommunityUpdateSchema, existing: CommunityModel) -> None:
        """更新校验：``elder_count`` 若被提交，必须与 ``t_elder`` 实际行数一致。

        这个字段是冗余统计（设计文档 §4.2），由 V38 反向对账。拦住与真实数据
        不符的写入，比事后对账便宜得多：社区看板的老人数一旦与档案对不上，
        网格员的排班与补贴测算全部连带失真。
        """
        await super().before_update(id, data, existing)
        submitted = self.submitted(data)
        if "elder_count" in submitted:
            actual = await self.recount_elders(existing.community_id)
            if submitted["elder_count"] != actual:
                raise CustomException(
                    msg=f"在册老人数 {submitted['elder_count']} 与档案实际 {actual} 不符；"
                    f"请调用 recount_elders 重新统计"
                )
        self._check_codes(
            submitted.get("street_code", existing.street_code),
            submitted.get("grid_code", existing.grid_code),
        )
        self._check_lnglat(
            submitted.get("lng", existing.lng),
            submitted.get("lat", existing.lat),
        )

    async def recount_elders(self, community_id: str) -> int:
        """按 ``t_elder`` 实际行数重算在册老人数（不含软删除）。"""
        return await self.db.scalar(
            select(func.count())
            .select_from(ElderModel)
            .where(ElderModel.community_id == community_id, ElderModel.is_deleted.is_(False))
        ) or 0

    @staticmethod
    def _check_codes(street_code: str, grid_code: str) -> None:
        if not (len(street_code) == 9 and street_code.isdigit()):
            raise CustomException(msg=f"街道行政区划码 {street_code} 应为 9 位数字")
        if not grid_code:
            raise CustomException(msg="网格编号不能为空")

    @staticmethod
    def _check_lnglat(lng: float | None, lat: float | None) -> None:
        """上海市域大致范围：经度 120.85—122.20，纬度 30.68—31.88。"""
        if lng is None or lat is None:
            return
        if not 120.85 <= lng <= 122.20:
            raise CustomException(msg=f"经度 {lng} 不在上海市域范围内")
        if not 30.68 <= lat <= 31.88:
            raise CustomException(msg=f"纬度 {lat} 不在上海市域范围内")
