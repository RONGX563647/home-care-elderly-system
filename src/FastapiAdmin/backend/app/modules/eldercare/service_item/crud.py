"""服务项目 —— 数据访问层。"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.modules.eldercare.base.crud import EldercareCRUD

from .model import ServiceItemModel
from .schema import ServiceItemCreateSchema, ServiceItemUpdateSchema


class ServiceItemCRUD(EldercareCRUD[ServiceItemModel, ServiceItemCreateSchema, ServiceItemUpdateSchema]):
    """服务项目数据层。

    泛型参数让 ``page(out_schema=...)`` / ``create(data=...)`` 在静态检查期就有类型，
    运行时行为全部继承自 ``EldercareCRUD`` —— 包括本域定制的软删除语义。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(model=ServiceItemModel, auth=auth, db=db)
