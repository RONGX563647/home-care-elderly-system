"""回访记录 —— 数据契约（创建 / 更新 / 输出 / 查询）。

对应物理表 ``回访记录表``。金额字段单位一律为「分」。
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.modules.eldercare.base.schema import EldercareOutSchema, EldercareQueryBase


class VisitCreateSchema(BaseModel):
    """创建回访记录。"""

    order_id: str = Field(..., max_length=16, description='工单ID')
    elder_id: str = Field(..., max_length=12, description='老人ID')
    visit_type: int = Field(..., ge=1, le=3, description='类型：1=服务回访 / 2=投诉回访 / 3=例行关怀')
    visit_time: datetime = Field(..., description='回访时间')
    visitor: str | None = Field(None, max_length=20, description='回访人')
    satisfaction: int | None = Field(None, description='满意度 1—5')
    visit_result: str | None = Field(None, max_length=255, description='回访记录')


class VisitUpdateSchema(BaseModel):
    """更新回访记录。

    全字段可选：``CRUDBase.update`` 用 ``exclude_unset=True`` 取差异，
    只有调用方显式提交的键才会被写库。显式传 ``null`` 表示清空该字段。
    """

    order_id: str | None = Field(None, max_length=16, description='工单ID')
    elder_id: str | None = Field(None, max_length=12, description='老人ID')
    visit_type: int | None = Field(None, ge=1, le=3, description='类型：1=服务回访 / 2=投诉回访 / 3=例行关怀')
    visit_time: datetime | None = Field(None, description='回访时间')
    visitor: str | None = Field(None, max_length=20, description='回访人')
    satisfaction: int | None = Field(None, description='满意度 1—5')
    visit_result: str | None = Field(None, max_length=255, description='回访记录')


class VisitOutSchema(EldercareOutSchema):
    """回访记录输出。

    继承 ``EldercareOutSchema`` 获得 id 与审计字段；
    ``model_config`` 沿用基类的 ``from_attributes=True``，可直接由 ORM 对象构造。
    """

    order_id: str = Field(..., max_length=16, description='工单ID')
    elder_id: str = Field(..., max_length=12, description='老人ID')
    visit_type: int = Field(..., ge=1, le=3, description='类型：1=服务回访 / 2=投诉回访 / 3=例行关怀')
    visit_time: datetime = Field(..., description='回访时间')
    visitor: str | None = Field(None, max_length=20, description='回访人')
    satisfaction: int | None = Field(None, description='满意度 1—5')
    visit_result: str | None = Field(None, max_length=255, description='回访记录')


class VisitQueryParam(EldercareQueryBase):
    """回访记录查询参数。

    字段上的 ``json_schema_extra={"q": ...}`` 由 ``search_to_dict`` 读取，
    翻译成 ``(操作符, 值)`` 元组交给 ``CRUDBase._resolve_condition``。
    """

    order_id: str | None = Field(None, description='工单ID', json_schema_extra={'q': 'eq'})
    elder_id: str | None = Field(None, description='老人ID', json_schema_extra={'q': 'eq'})
    visit_type: int | None = Field(None, description='类型', json_schema_extra={'q': 'eq'})
    visit_time: datetime | None = Field(None, description='回访时间', json_schema_extra={'q': 'between'})
    visitor: str | None = Field(None, description='回访人', json_schema_extra={'q': 'eq'})
    satisfaction: int | None = Field(None, description='满意度 1—5', json_schema_extra={'q': 'eq'})
    visit_result: str | None = Field(None, description='回访记录', json_schema_extra={'q': 'eq'})
