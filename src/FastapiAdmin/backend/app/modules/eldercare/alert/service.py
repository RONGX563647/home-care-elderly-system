"""预警记录 —— 服务层。"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.modules.eldercare.base.service import EldercareService

from .crud import AlertCRUD
from .model import AlertModel
from .schema import AlertCreateSchema, AlertOutSchema, AlertUpdateSchema


class AlertService(
    EldercareService[AlertModel, AlertCreateSchema, AlertUpdateSchema, AlertOutSchema]
):
    """预警记录服务。

    编号唯一性、关键字检索与分页编排都在 ``EldercareService`` 里完成，
    这里只声明本表的业务码与可检索列。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=AlertCRUD(auth, db),
            out_schema=AlertOutSchema,
            code_field="alert_id",
            search_columns=('alert_id', 'elder_id', 'handler'),
        )

    async def before_create(self, data: AlertCreateSchema) -> None:
        """创建前校验业务码唯一。"""
        await self.ensure_code_unique(
            getattr(data, "alert_id"),
            msg="预警编号已存在",
        )

    async def before_update(self, id: int, data: AlertUpdateSchema, existing: AlertModel) -> None:
        """更新前校验：业务码若被修改，同样要求全局唯一。"""
        code = getattr(data, "alert_id", None)
        if code is not None and code != getattr(existing, "alert_id"):
            await self.ensure_code_unique(code, exclude_id=id, msg="预警编号已存在")
