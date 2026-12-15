"""预警记录 —— 数据契约（创建 / 更新 / 输出 / 查询）。

对应物理表 ``预警记录表``。金额字段单位一律为「分」。
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.modules.eldercare.base.schema import EldercareOutSchema, EldercareQueryBase


class AlertCreateSchema(BaseModel):
    """创建预警记录。"""

    alert_id: str = Field(..., max_length=16, description='预警ID')
    elder_id: str = Field(..., max_length=12, description='老人ID')
    device_id: str | None = Field(None, max_length=12, description='设备ID')
    alert_type: int = Field(..., ge=1, le=4, description='类型：1=SOS / 2=跌倒 / 3=体征异常 / 4=设备离线')
    alert_level: int = Field(..., ge=1, le=4, description='等级：1=一般 / 2=较重 / 3=紧急 / 4=危急')
    trigger_time: datetime = Field(..., description='触发时间')
    resp_time: datetime | None = Field(None, description='响应时间')
    handler: str | None = Field(None, max_length=20, description='响应人')
    result: str | None = Field(None, max_length=100, description='处置结果')
    status: int = Field(..., ge=0, le=3, description='状态：0=待响应 / 1=已响应 / 2=已处置 / 3=误报')


class AlertUpdateSchema(BaseModel):
    """更新预警记录。

    全字段可选：``CRUDBase.update`` 用 ``exclude_unset=True`` 取差异，
    只有调用方显式提交的键才会被写库。显式传 ``null`` 表示清空该字段。
    """

    alert_id: str | None = Field(None, max_length=16, description='预警ID')
    elder_id: str | None = Field(None, max_length=12, description='老人ID')
    device_id: str | None = Field(None, max_length=12, description='设备ID')
    alert_type: int | None = Field(None, ge=1, le=4, description='类型：1=SOS / 2=跌倒 / 3=体征异常 / 4=设备离线')
    alert_level: int | None = Field(None, ge=1, le=4, description='等级：1=一般 / 2=较重 / 3=紧急 / 4=危急')
    trigger_time: datetime | None = Field(None, description='触发时间')
    resp_time: datetime | None = Field(None, description='响应时间')
    handler: str | None = Field(None, max_length=20, description='响应人')
    result: str | None = Field(None, max_length=100, description='处置结果')
    status: int | None = Field(None, ge=0, le=3, description='状态：0=待响应 / 1=已响应 / 2=已处置 / 3=误报')


class AlertOutSchema(EldercareOutSchema):
    """预警记录输出。

    继承 ``EldercareOutSchema`` 获得 id 与审计字段；
    ``model_config`` 沿用基类的 ``from_attributes=True``，可直接由 ORM 对象构造。
    """

    alert_id: str = Field(..., max_length=16, description='预警ID')
    elder_id: str = Field(..., max_length=12, description='老人ID')
    device_id: str | None = Field(None, max_length=12, description='设备ID')
    alert_type: int = Field(..., ge=1, le=4, description='类型：1=SOS / 2=跌倒 / 3=体征异常 / 4=设备离线')
    alert_level: int = Field(..., ge=1, le=4, description='等级：1=一般 / 2=较重 / 3=紧急 / 4=危急')
    trigger_time: datetime = Field(..., description='触发时间')
    resp_time: datetime | None = Field(None, description='响应时间')
    handler: str | None = Field(None, max_length=20, description='响应人')
    result: str | None = Field(None, max_length=100, description='处置结果')
    status: int = Field(..., ge=0, le=3, description='状态：0=待响应 / 1=已响应 / 2=已处置 / 3=误报')


class AlertQueryParam(EldercareQueryBase):
    """预警记录查询参数。

    字段上的 ``json_schema_extra={"q": ...}`` 由 ``search_to_dict`` 读取，
    翻译成 ``(操作符, 值)`` 元组交给 ``CRUDBase._resolve_condition``。
    """

    alert_id: str | None = Field(None, description='预警ID', json_schema_extra={'q': 'eq'})
    elder_id: str | None = Field(None, description='老人ID', json_schema_extra={'q': 'eq'})
    device_id: str | None = Field(None, description='设备ID', json_schema_extra={'q': 'eq'})
    alert_type: int | None = Field(None, description='类型', json_schema_extra={'q': 'eq'})
    alert_level: int | None = Field(None, description='等级', json_schema_extra={'q': 'eq'})
    trigger_time: datetime | None = Field(None, description='触发时间', json_schema_extra={'q': 'between'})
    resp_time: datetime | None = Field(None, description='响应时间', json_schema_extra={'q': 'between'})
    handler: str | None = Field(None, description='响应人', json_schema_extra={'q': 'eq'})
    result: str | None = Field(None, description='处置结果', json_schema_extra={'q': 'eq'})
    status: int | None = Field(None, description='状态', json_schema_extra={'q': 'eq'})
