"""投诉工单 —— 数据契约（创建 / 更新 / 输出 / 查询）。

对应物理表 ``投诉表``。金额字段单位一律为「分」。
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.modules.eldercare.base.schema import EldercareOutSchema, EldercareQueryBase


class ComplaintCreateSchema(BaseModel):
    """创建投诉工单。"""

    complaint_id: str = Field(..., max_length=16, description='投诉ID')
    order_id: str | None = Field(None, max_length=16, description='关联工单ID')
    elder_id: str = Field(..., max_length=12, description='老人ID')
    complaint_type: int = Field(..., ge=1, le=5, description='类型：1=服务态度 / 2=服务质量 / 3=超时 / 4=收费 / 5=其他')
    content: str = Field(..., max_length=500, description='投诉内容')
    channel: int = Field(..., ge=1, le=4, description='渠道：1=电话 / 2=小程序 / 3=来访 / 4=12345')
    status: int = Field(..., ge=0, le=3, description='状态：0=待受理 / 1=处理中 / 2=已办结 / 3=已回退')
    handler: str | None = Field(None, max_length=20, description='处理人')
    handle_result: str | None = Field(None, max_length=500, description='处理结果')
    handle_time: datetime | None = Field(None, description='处理时间')


class ComplaintUpdateSchema(BaseModel):
    """更新投诉工单。

    全字段可选：``CRUDBase.update`` 用 ``exclude_unset=True`` 取差异，
    只有调用方显式提交的键才会被写库。显式传 ``null`` 表示清空该字段。
    """

    complaint_id: str | None = Field(None, max_length=16, description='投诉ID')
    order_id: str | None = Field(None, max_length=16, description='关联工单ID')
    elder_id: str | None = Field(None, max_length=12, description='老人ID')
    complaint_type: int | None = Field(None, ge=1, le=5, description='类型：1=服务态度 / 2=服务质量 / 3=超时 / 4=收费 / 5=其他')
    content: str | None = Field(None, max_length=500, description='投诉内容')
    channel: int | None = Field(None, ge=1, le=4, description='渠道：1=电话 / 2=小程序 / 3=来访 / 4=12345')
    status: int | None = Field(None, ge=0, le=3, description='状态：0=待受理 / 1=处理中 / 2=已办结 / 3=已回退')
    handler: str | None = Field(None, max_length=20, description='处理人')
    handle_result: str | None = Field(None, max_length=500, description='处理结果')
    handle_time: datetime | None = Field(None, description='处理时间')


class ComplaintOutSchema(EldercareOutSchema):
    """投诉工单输出。

    继承 ``EldercareOutSchema`` 获得 id 与审计字段；
    ``model_config`` 沿用基类的 ``from_attributes=True``，可直接由 ORM 对象构造。
    """

    complaint_id: str = Field(..., max_length=16, description='投诉ID')
    order_id: str | None = Field(None, max_length=16, description='关联工单ID')
    elder_id: str = Field(..., max_length=12, description='老人ID')
    complaint_type: int = Field(..., ge=1, le=5, description='类型：1=服务态度 / 2=服务质量 / 3=超时 / 4=收费 / 5=其他')
    content: str = Field(..., max_length=500, description='投诉内容')
    channel: int = Field(..., ge=1, le=4, description='渠道：1=电话 / 2=小程序 / 3=来访 / 4=12345')
    status: int = Field(..., ge=0, le=3, description='状态：0=待受理 / 1=处理中 / 2=已办结 / 3=已回退')
    handler: str | None = Field(None, max_length=20, description='处理人')
    handle_result: str | None = Field(None, max_length=500, description='处理结果')
    handle_time: datetime | None = Field(None, description='处理时间')


class ComplaintQueryParam(EldercareQueryBase):
    """投诉工单查询参数。

    字段上的 ``json_schema_extra={"q": ...}`` 由 ``search_to_dict`` 读取，
    翻译成 ``(操作符, 值)`` 元组交给 ``CRUDBase._resolve_condition``。
    """

    complaint_id: str | None = Field(None, description='投诉ID', json_schema_extra={'q': 'eq'})
    order_id: str | None = Field(None, description='关联工单ID', json_schema_extra={'q': 'eq'})
    elder_id: str | None = Field(None, description='老人ID', json_schema_extra={'q': 'eq'})
    complaint_type: int | None = Field(None, description='类型', json_schema_extra={'q': 'eq'})
    content: str | None = Field(None, description='投诉内容', json_schema_extra={'q': 'eq'})
    channel: int | None = Field(None, description='渠道', json_schema_extra={'q': 'eq'})
    status: int | None = Field(None, description='状态', json_schema_extra={'q': 'eq'})
    handler: str | None = Field(None, description='处理人', json_schema_extra={'q': 'eq'})
    handle_result: str | None = Field(None, description='处理结果', json_schema_extra={'q': 'eq'})
    handle_time: datetime | None = Field(None, description='处理时间', json_schema_extra={'q': 'between'})
