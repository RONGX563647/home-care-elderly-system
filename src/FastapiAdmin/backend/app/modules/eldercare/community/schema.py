"""社区网格 —— 数据契约（创建 / 更新 / 输出 / 查询）。

对应物理表 ``社区网格表``。金额字段单位一律为「分」。
"""

from pydantic import BaseModel, ConfigDict, Field

from app.modules.eldercare.base.schema import EldercareOutSchema, EldercareQueryBase


class CommunityCreateSchema(BaseModel):
    """创建社区网格。"""

    community_id: str = Field(..., max_length=12, description='社区ID')
    community_name: str = Field(..., max_length=64, description='社区名称')
    street_code: str = Field(..., max_length=9, description='所属街道行政区划码')
    grid_code: str = Field(..., max_length=16, description='网格编号')
    lng: float | None = Field(None, description='中心点经度')
    lat: float | None = Field(None, description='中心点纬度')
    elder_count: int = Field(..., description='在册老人数（冗余统计）')
    status: int = Field(..., ge=0, le=1, description='状态：0=启用 / 1=停用')


class CommunityUpdateSchema(BaseModel):
    """更新社区网格。

    全字段可选：``CRUDBase.update`` 用 ``exclude_unset=True`` 取差异，
    只有调用方显式提交的键才会被写库。显式传 ``null`` 表示清空该字段。
    """

    community_id: str | None = Field(None, max_length=12, description='社区ID')
    community_name: str | None = Field(None, max_length=64, description='社区名称')
    street_code: str | None = Field(None, max_length=9, description='所属街道行政区划码')
    grid_code: str | None = Field(None, max_length=16, description='网格编号')
    lng: float | None = Field(None, description='中心点经度')
    lat: float | None = Field(None, description='中心点纬度')
    elder_count: int | None = Field(None, description='在册老人数（冗余统计）')
    status: int | None = Field(None, ge=0, le=1, description='状态：0=启用 / 1=停用')


class CommunityOutSchema(EldercareOutSchema):
    """社区网格输出。

    继承 ``EldercareOutSchema`` 获得 id 与审计字段；
    ``model_config`` 沿用基类的 ``from_attributes=True``，可直接由 ORM 对象构造。
    """

    community_id: str = Field(..., max_length=12, description='社区ID')
    community_name: str = Field(..., max_length=64, description='社区名称')
    street_code: str = Field(..., max_length=9, description='所属街道行政区划码')
    grid_code: str = Field(..., max_length=16, description='网格编号')
    lng: float | None = Field(None, description='中心点经度')
    lat: float | None = Field(None, description='中心点纬度')
    elder_count: int = Field(..., description='在册老人数（冗余统计）')
    status: int = Field(..., ge=0, le=1, description='状态：0=启用 / 1=停用')


class CommunityQueryParam(EldercareQueryBase):
    """社区网格查询参数。

    字段上的 ``json_schema_extra={"q": ...}`` 由 ``search_to_dict`` 读取，
    翻译成 ``(操作符, 值)`` 元组交给 ``CRUDBase._resolve_condition``。
    """

    community_id: str | None = Field(None, description='社区ID', json_schema_extra={'q': 'eq'})
    community_name: str | None = Field(None, description='社区名称', json_schema_extra={'q': 'eq'})
    street_code: str | None = Field(None, description='所属街道行政区划码', json_schema_extra={'q': 'eq'})
    grid_code: str | None = Field(None, description='网格编号', json_schema_extra={'q': 'eq'})
    lng: float | None = Field(None, description='中心点经度', json_schema_extra={'q': 'eq'})
    lat: float | None = Field(None, description='中心点纬度', json_schema_extra={'q': 'eq'})
    elder_count: int | None = Field(None, description='在册老人数（冗余统计）', json_schema_extra={'q': 'eq'})
    status: int | None = Field(None, description='状态', json_schema_extra={'q': 'eq'})
