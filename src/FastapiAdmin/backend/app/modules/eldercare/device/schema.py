"""智能设备 —— 数据契约（创建 / 更新 / 输出 / 查询）。

对应物理表 ``智能设备台账表``。金额字段单位一律为「分」。
"""

from datetime import date
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.modules.eldercare.base.schema import EldercareOutSchema, EldercareQueryBase


class DeviceCreateSchema(BaseModel):
    """创建智能设备。"""

    device_id: str = Field(..., max_length=12, description='设备ID')
    elder_id: str | None = Field(None, max_length=12, description='绑定老人ID')
    device_type: int = Field(..., ge=1, le=5, description='设备类型：1=SOS按钮 / 2=手环 / 3=门磁 / 4=烟感 / 5=红外')
    device_sn: str = Field(..., max_length=40, description='设备序列号')
    vendor: str | None = Field(None, max_length=64, description='厂商')
    install_date: date | None = Field(None, description='安装日期')
    online_status: int = Field(..., ge=0, le=1, description='在线状态：0=离线 / 1=在线')
    last_online: datetime | None = Field(None, description='最后在线时间')
    battery: int | None = Field(None, description='电量百分比')
    status: int = Field(..., ge=0, le=2, description='状态：0=正常 / 1=停用 / 2=报废')


class DeviceUpdateSchema(BaseModel):
    """更新智能设备。

    全字段可选：``CRUDBase.update`` 用 ``exclude_unset=True`` 取差异，
    只有调用方显式提交的键才会被写库。显式传 ``null`` 表示清空该字段。
    """

    device_id: str | None = Field(None, max_length=12, description='设备ID')
    elder_id: str | None = Field(None, max_length=12, description='绑定老人ID')
    device_type: int | None = Field(None, ge=1, le=5, description='设备类型：1=SOS按钮 / 2=手环 / 3=门磁 / 4=烟感 / 5=红外')
    device_sn: str | None = Field(None, max_length=40, description='设备序列号')
    vendor: str | None = Field(None, max_length=64, description='厂商')
    install_date: date | None = Field(None, description='安装日期')
    online_status: int | None = Field(None, ge=0, le=1, description='在线状态：0=离线 / 1=在线')
    last_online: datetime | None = Field(None, description='最后在线时间')
    battery: int | None = Field(None, description='电量百分比')
    status: int | None = Field(None, ge=0, le=2, description='状态：0=正常 / 1=停用 / 2=报废')


class DeviceOutSchema(EldercareOutSchema):
    """智能设备输出。

    继承 ``EldercareOutSchema`` 获得 id 与审计字段；
    ``model_config`` 沿用基类的 ``from_attributes=True``，可直接由 ORM 对象构造。
    """

    device_id: str = Field(..., max_length=12, description='设备ID')
    elder_id: str | None = Field(None, max_length=12, description='绑定老人ID')
    device_type: int = Field(..., ge=1, le=5, description='设备类型：1=SOS按钮 / 2=手环 / 3=门磁 / 4=烟感 / 5=红外')
    device_sn: str = Field(..., max_length=40, description='设备序列号')
    vendor: str | None = Field(None, max_length=64, description='厂商')
    install_date: date | None = Field(None, description='安装日期')
    online_status: int = Field(..., ge=0, le=1, description='在线状态：0=离线 / 1=在线')
    last_online: datetime | None = Field(None, description='最后在线时间')
    battery: int | None = Field(None, description='电量百分比')
    status: int = Field(..., ge=0, le=2, description='状态：0=正常 / 1=停用 / 2=报废')


class DeviceQueryParam(EldercareQueryBase):
    """智能设备查询参数。

    字段上的 ``json_schema_extra={"q": ...}`` 由 ``search_to_dict`` 读取，
    翻译成 ``(操作符, 值)`` 元组交给 ``CRUDBase._resolve_condition``。
    """

    device_id: str | None = Field(None, description='设备ID', json_schema_extra={'q': 'eq'})
    elder_id: str | None = Field(None, description='绑定老人ID', json_schema_extra={'q': 'eq'})
    device_type: int | None = Field(None, description='设备类型', json_schema_extra={'q': 'eq'})
    device_sn: str | None = Field(None, description='设备序列号', json_schema_extra={'q': 'eq'})
    vendor: str | None = Field(None, description='厂商', json_schema_extra={'q': 'eq'})
    install_date: date | None = Field(None, description='安装日期', json_schema_extra={'q': 'eq'})
    online_status: int | None = Field(None, description='在线状态', json_schema_extra={'q': 'eq'})
    last_online: datetime | None = Field(None, description='最后在线时间', json_schema_extra={'q': 'between'})
    battery: int | None = Field(None, description='电量百分比', json_schema_extra={'q': 'eq'})
    status: int | None = Field(None, description='状态', json_schema_extra={'q': 'eq'})
