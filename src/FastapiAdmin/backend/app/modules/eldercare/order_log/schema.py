"""工单轨迹 —— 数据契约（创建 / 更新 / 输出 / 查询）。

对应物理表 ``工单轨迹明细表（按月分区）``。金额字段单位一律为「分」。
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.modules.eldercare.base.schema import EldercareOutSchema, EldercareQueryBase


class OrderLogCreateSchema(BaseModel):
    """创建工单轨迹。"""

    order_id: str = Field(..., max_length=16, description='工单ID')
    event_time: datetime = Field(..., description='事件时间')
    event_type: int = Field(..., ge=1, le=8, description='事件类型：1=创建 / 2=派单 / 3=接单 / 4=签到 / 5=签退 / 6=完成 / 7=取消 / 8=改派')
    operator: str | None = Field(None, max_length=20, description='操作人')
    from_status: int | None = Field(None, description='变更前状态')
    to_status: int | None = Field(None, description='变更后状态')
    lng: float | None = Field(None, description='签到经度')
    lat: float | None = Field(None, description='签到纬度')
    photo_url: str | None = Field(None, max_length=255, description='现场照片地址')
    remark: str | None = Field(None, max_length=255, description='备注')


class OrderLogUpdateSchema(BaseModel):
    """更新工单轨迹。

    全字段可选：``CRUDBase.update`` 用 ``exclude_unset=True`` 取差异，
    只有调用方显式提交的键才会被写库。显式传 ``null`` 表示清空该字段。
    """

    order_id: str | None = Field(None, max_length=16, description='工单ID')
    event_time: datetime | None = Field(None, description='事件时间')
    event_type: int | None = Field(None, ge=1, le=8, description='事件类型：1=创建 / 2=派单 / 3=接单 / 4=签到 / 5=签退 / 6=完成 / 7=取消 / 8=改派')
    operator: str | None = Field(None, max_length=20, description='操作人')
    from_status: int | None = Field(None, description='变更前状态')
    to_status: int | None = Field(None, description='变更后状态')
    lng: float | None = Field(None, description='签到经度')
    lat: float | None = Field(None, description='签到纬度')
    photo_url: str | None = Field(None, max_length=255, description='现场照片地址')
    remark: str | None = Field(None, max_length=255, description='备注')


class OrderLogOutSchema(EldercareOutSchema):
    """工单轨迹输出。

    继承 ``EldercareOutSchema`` 获得 id 与审计字段；
    ``model_config`` 沿用基类的 ``from_attributes=True``，可直接由 ORM 对象构造。
    """

    order_id: str = Field(..., max_length=16, description='工单ID')
    event_time: datetime = Field(..., description='事件时间')
    event_type: int = Field(..., ge=1, le=8, description='事件类型：1=创建 / 2=派单 / 3=接单 / 4=签到 / 5=签退 / 6=完成 / 7=取消 / 8=改派')
    operator: str | None = Field(None, max_length=20, description='操作人')
    from_status: int | None = Field(None, description='变更前状态')
    to_status: int | None = Field(None, description='变更后状态')
    lng: float | None = Field(None, description='签到经度')
    lat: float | None = Field(None, description='签到纬度')
    photo_url: str | None = Field(None, max_length=255, description='现场照片地址')
    remark: str | None = Field(None, max_length=255, description='备注')


class OrderLogQueryParam(EldercareQueryBase):
    """工单轨迹查询参数。

    字段上的 ``json_schema_extra={"q": ...}`` 由 ``search_to_dict`` 读取，
    翻译成 ``(操作符, 值)`` 元组交给 ``CRUDBase._resolve_condition``。
    """

    order_id: str | None = Field(None, description='工单ID', json_schema_extra={'q': 'eq'})
    event_time: datetime | None = Field(None, description='事件时间', json_schema_extra={'q': 'between'})
    event_type: int | None = Field(None, description='事件类型', json_schema_extra={'q': 'eq'})
    operator: str | None = Field(None, description='操作人', json_schema_extra={'q': 'eq'})
    from_status: int | None = Field(None, description='变更前状态', json_schema_extra={'q': 'eq'})
    to_status: int | None = Field(None, description='变更后状态', json_schema_extra={'q': 'eq'})
    lng: float | None = Field(None, description='签到经度', json_schema_extra={'q': 'eq'})
    lat: float | None = Field(None, description='签到纬度', json_schema_extra={'q': 'eq'})
    photo_url: str | None = Field(None, description='现场照片地址', json_schema_extra={'q': 'eq'})
    remark: str | None = Field(None, description='备注', json_schema_extra={'q': 'eq'})
