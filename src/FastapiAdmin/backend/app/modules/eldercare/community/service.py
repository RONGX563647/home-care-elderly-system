"""社区网格 —— 服务层。"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.modules.eldercare.base.service import EldercareService

from .crud import CommunityCRUD
from .model import CommunityModel
from .schema import CommunityCreateSchema, CommunityOutSchema, CommunityUpdateSchema


class CommunityService(
    EldercareService[CommunityModel, CommunityCreateSchema, CommunityUpdateSchema, CommunityOutSchema]
):
    """社区网格服务。

    编号唯一性、关键字检索与分页编排都在 ``EldercareService`` 里完成，
    这里只声明本表的业务码与可检索列。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=CommunityCRUD(auth, db),
            out_schema=CommunityOutSchema,
            code_field="community_id",
            search_columns=('community_name', 'community_id', 'grid_code'),
        )

    async def before_create(self, data: CommunityCreateSchema) -> None:
        """创建前校验业务码唯一。"""
        await self.ensure_code_unique(
            getattr(data, "community_id"),
            msg="社区编号已存在",
        )

    async def before_update(self, id: int, data: CommunityUpdateSchema, existing: CommunityModel) -> None:
        """更新前校验：业务码若被修改，同样要求全局唯一。"""
        code = getattr(data, "community_id", None)
        if code is not None and code != getattr(existing, "community_id"):
            await self.ensure_code_unique(code, exclude_id=id, msg="社区编号已存在")
