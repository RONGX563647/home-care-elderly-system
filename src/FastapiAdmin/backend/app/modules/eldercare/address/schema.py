"""住址网格 —— 数据契约（创建 / 更新 / 输出 / 查询）。

对应物理表 ``住址与空间网格表``。金额字段单位一律为「分」。
"""

from pydantic import BaseModel, ConfigDict, Field

from app.modules.eldercare.base.schema import EldercareOutSchema, EldercareQueryBase


class AddressCreateSchema(BaseModel):
    """创建住址网格。"""

    address_id: str = Field(..., max_length=14, description='地址ID')
    elder_id: str = Field(..., max_length=12, description='老人ID（1:1）')
    community_id: str = Field(..., max_length=12, description='社区ID')
    grid_code: str = Field(..., max_length=16, description='网格编号')
    building: str | None = Field(None, max_length=32, description='楼栋')
    unit_no: str | None = Field(None, max_length=16, description='单元')
    room_no: str | None = Field(None, max_length=16, description='门牌号')
    lng: float | None = Field(None, description='经度')
    lat: float | None = Field(None, description='纬度')


class AddressUpdateSchema(BaseModel):
    """更新住址网格。

    全字段可选：``CRUDBase.update`` 用 ``exclude_unset=True`` 取差异，
    只有调用方显式提交的键才会被写库。显式传 ``null`` 表示清空该字段。
    """

    address_id: str | None = Field(None, max_length=14, description='地址ID')
    elder_id: str | None = Field(None, max_length=12, description='老人ID（1:1）')
    community_id: str | None = Field(None, max_length=12, description='社区ID')
    grid_code: str | None = Field(None, max_length=16, description='网格编号')
    building: str | None = Field(None, max_length=32, description='楼栋')
    unit_no: str | None = Field(None, max_length=16, description='单元')
    room_no: str | None = Field(None, max_length=16, description='门牌号')
    lng: float | None = Field(None, description='经度')
    lat: float | None = Field(None, description='纬度')


class AddressOutSchema(EldercareOutSchema):
    """住址网格输出。

    继承 ``EldercareOutSchema`` 获得 id 与审计字段；
    ``model_config`` 沿用基类的 ``from_attributes=True``，可直接由 ORM 对象构造。
    """

    address_id: str = Field(..., max_length=14, description='地址ID')
    elder_id: str = Field(..., max_length=12, description='老人ID（1:1）')
    community_id: str = Field(..., max_length=12, description='社区ID')
    grid_code: str = Field(..., max_length=16, description='网格编号')
    building: str | None = Field(None, max_length=32, description='楼栋')
    unit_no: str | None = Field(None, max_length=16, description='单元')
    room_no: str | None = Field(None, max_length=16, description='门牌号')
    lng: float | None = Field(None, description='经度')
    lat: float | None = Field(None, description='纬度')


class AddressQueryParam(EldercareQueryBase):
    """住址网格查询参数。

    字段上的 ``json_schema_extra={"q": ...}`` 由 ``search_to_dict`` 读取，
    翻译成 ``(操作符, 值)`` 元组交给 ``CRUDBase._resolve_condition``。
    """

    address_id: str | None = Field(None, description='地址ID', json_schema_extra={'q': 'eq'})
    elder_id: str | None = Field(None, description='老人ID（1:1）', json_schema_extra={'q': 'eq'})
    community_id: str | None = Field(None, description='社区ID', json_schema_extra={'q': 'eq'})
    grid_code: str | None = Field(None, description='网格编号', json_schema_extra={'q': 'eq'})
    building: str | None = Field(None, description='楼栋', json_schema_extra={'q': 'eq'})
    unit_no: str | None = Field(None, description='单元', json_schema_extra={'q': 'eq'})
    room_no: str | None = Field(None, description='门牌号', json_schema_extra={'q': 'eq'})
    lng: float | None = Field(None, description='经度', json_schema_extra={'q': 'eq'})
    lat: float | None = Field(None, description='纬度', json_schema_extra={'q': 'eq'})
