"""住址网格 —— 服务层。"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.core.exceptions import CustomException
from app.modules.eldercare.base.service import EldercareService, Reference
from app.modules.eldercare.community.model import CommunityModel
from app.modules.eldercare.elder.model import ElderModel

from .crud import AddressCRUD
from .model import AddressModel
from .schema import AddressCreateSchema, AddressOutSchema, AddressUpdateSchema


class AddressService(
    EldercareService[AddressModel, AddressCreateSchema, AddressUpdateSchema, AddressOutSchema]
):
    """住址网格服务。

    分页、关键字检索、编号唯一性与引用完整性校验都在 ``EldercareService``
    里完成，这里声明本表的业务码、可检索列与被引用的上游表。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=AddressCRUD(auth, db),
            out_schema=AddressOutSchema,
            code_field="address_id",
            search_columns=('address_id', 'grid_code'),
            references=(
                Reference("elder_id", ElderModel, "老人"),
                Reference("community_id", CommunityModel, "社区"),
            ),
            unique_msg="地址编号已存在",
        )

    # ── 手写业务规则以下由开发者维护，生成器只追加、不覆盖 ──

    async def before_create(self, data: AddressCreateSchema) -> None:
        """创建校验：老人与社区存在、一人一址（1:1）、经纬度落在上海市域。"""
        await super().before_create(data)
        self._check_lnglat(data.lng, data.lat)
        if await self.crud.get(elder_id=data.elder_id):
            raise CustomException(msg=f"老人 {data.elder_id} 已有住址，一人一址")
        await self._check_grid(data.community_id, data.grid_code)

    async def before_update(self, id: int, data: AddressUpdateSchema, existing: AddressModel) -> None:
        """更新校验：改社区时网格编号必须属于新社区；经纬度仍在市域内。"""
        await super().before_update(id, data, existing)
        submitted = self.submitted(data)
        row = self.merged(existing, submitted, ("community_id", "grid_code", "lng", "lat"))
        self._check_lnglat(row["lng"], row["lat"])
        if "community_id" in submitted or "grid_code" in submitted:
            await self._check_grid(row["community_id"], row["grid_code"])

    @staticmethod
    def _check_lnglat(lng: float | None, lat: float | None) -> None:
        if lng is None or lat is None:
            return
        if not 120.85 <= lng <= 122.20 or not 30.68 <= lat <= 31.88:
            raise CustomException(msg=f"坐标 ({lng}, {lat}) 不在上海市域范围内")

    async def _check_grid(self, community_id: str, grid_code: str) -> None:
        """网格编号必须属于该社区 —— 否则工单会按错误的网格派给别的社区网格员。"""
        community = await self.must_get(CommunityModel, label="社区", community_id=community_id)
        if not grid_code.startswith(community.grid_code):
            raise CustomException(
                msg=f"网格编号 {grid_code} 不属于社区 {community_id}（社区网格前缀 {community.grid_code}）"
            )
