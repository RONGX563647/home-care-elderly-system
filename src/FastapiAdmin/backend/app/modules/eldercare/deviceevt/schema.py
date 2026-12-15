"""设备事件 —— 数据契约（创建 / 更新 / 输出 / 查询）。

对应物理表 ``设备事件表（按月分区）``。金额字段单位一律为「分」。
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.modules.eldercare.base.schema import EldercareOutSchema, EldercareQueryBase


class DeviceEventCreateSchema(BaseModel):
    """创建设备事件。"""

    device_id: str = Field(..., max_length=12, description='设备ID')
    event_time: datetime = Field(..., description='事件时间')
    event_type: int = Field(..., ge=1, le=6, description='事件类型：1=心跳 / 2=SOS / 3=跌倒 / 4=离线 / 5=低电 / 6=开门')
    payload: dict | None = Field(None, description='原始报文')


class DeviceEventUpdateSchema(BaseModel):
    """更新设备事件。

    全字段可选：``CRUDBase.update`` 用 ``exclude_unset=True`` 取差异，
    只有调用方显式提交的键才会被写库。显式传 ``null`` 表示清空该字段。
    """

    device_id: str | None = Field(None, max_length=12, description='设备ID')
    event_time: datetime | None = Field(None, description='事件时间')
    event_type: int | None = Field(None, ge=1, le=6, description='事件类型：1=心跳 / 2=SOS / 3=跌倒 / 4=离线 / 5=低电 / 6=开门')
    payload: dict | None = Field(None, description='原始报文')


class DeviceEventOutSchema(EldercareOutSchema):
    """设备事件输出。

    继承 ``EldercareOutSchema`` 获得 id 与审计字段；
    ``model_config`` 沿用基类的 ``from_attributes=True``，可直接由 ORM 对象构造。
    """

    device_id: str = Field(..., max_length=12, description='设备ID')
    event_time: datetime = Field(..., description='事件时间')
    event_type: int = Field(..., ge=1, le=6, description='事件类型：1=心跳 / 2=SOS / 3=跌倒 / 4=离线 / 5=低电 / 6=开门')
    payload: dict | None = Field(None, description='原始报文')


class DeviceEventQueryParam(EldercareQueryBase):
    """设备事件查询参数。

    字段上的 ``json_schema_extra={"q": ...}`` 由 ``search_to_dict`` 读取，
    翻译成 ``(操作符, 值)`` 元组交给 ``CRUDBase._resolve_condition``。
    """

    device_id: str | None = Field(None, description='设备ID', json_schema_extra={'q': 'eq'})
    event_time: datetime | None = Field(None, description='事件时间', json_schema_extra={'q': 'between'})
    event_type: int | None = Field(None, description='事件类型', json_schema_extra={'q': 'eq'})
    payload: dict | None = Field(None, description='原始报文')
