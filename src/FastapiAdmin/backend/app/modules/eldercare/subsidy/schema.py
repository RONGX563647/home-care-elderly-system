"""补贴台账 —— 数据契约（创建 / 更新 / 输出 / 查询）。

对应物理表 ``补贴台账表``。金额字段单位一律为「分」。
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.modules.eldercare.base.schema import EldercareOutSchema, EldercareQueryBase


class SubsidyCreateSchema(BaseModel):
    """创建补贴台账。"""

    elder_id: str = Field(..., max_length=12, description='老人ID')
    order_id: str | None = Field(None, max_length=16, description='关联工单ID')
    subsidy_type: int = Field(..., ge=1, le=3, description='补贴类型：1=高龄 / 2=失能护理 / 3=政府购买服务')
    subsidy_month: str = Field(..., max_length=7, description='补贴月份 yyyy-MM')
    amount: int = Field(..., description='补贴金额（分）')
    audit_status: int = Field(..., ge=0, le=2, description='审核状态：0=待审 / 1=通过 / 2=驳回')
    auditor: str | None = Field(None, max_length=20, description='审核人')
    audit_time: datetime | None = Field(None, description='审核时间')


class SubsidyUpdateSchema(BaseModel):
    """更新补贴台账。

    全字段可选：``CRUDBase.update`` 用 ``exclude_unset=True`` 取差异，
    只有调用方显式提交的键才会被写库。显式传 ``null`` 表示清空该字段。
    """

    elder_id: str | None = Field(None, max_length=12, description='老人ID')
    order_id: str | None = Field(None, max_length=16, description='关联工单ID')
    subsidy_type: int | None = Field(None, ge=1, le=3, description='补贴类型：1=高龄 / 2=失能护理 / 3=政府购买服务')
    subsidy_month: str | None = Field(None, max_length=7, description='补贴月份 yyyy-MM')
    amount: int | None = Field(None, description='补贴金额（分）')
    audit_status: int | None = Field(None, ge=0, le=2, description='审核状态：0=待审 / 1=通过 / 2=驳回')
    auditor: str | None = Field(None, max_length=20, description='审核人')
    audit_time: datetime | None = Field(None, description='审核时间')


class SubsidyOutSchema(EldercareOutSchema):
    """补贴台账输出。

    继承 ``EldercareOutSchema`` 获得 id 与审计字段；
    ``model_config`` 沿用基类的 ``from_attributes=True``，可直接由 ORM 对象构造。
    """

    elder_id: str = Field(..., max_length=12, description='老人ID')
    order_id: str | None = Field(None, max_length=16, description='关联工单ID')
    subsidy_type: int = Field(..., ge=1, le=3, description='补贴类型：1=高龄 / 2=失能护理 / 3=政府购买服务')
    subsidy_month: str = Field(..., max_length=7, description='补贴月份 yyyy-MM')
    amount: int = Field(..., description='补贴金额（分）')
    audit_status: int = Field(..., ge=0, le=2, description='审核状态：0=待审 / 1=通过 / 2=驳回')
    auditor: str | None = Field(None, max_length=20, description='审核人')
    audit_time: datetime | None = Field(None, description='审核时间')


class SubsidyQueryParam(EldercareQueryBase):
    """补贴台账查询参数。

    字段上的 ``json_schema_extra={"q": ...}`` 由 ``search_to_dict`` 读取，
    翻译成 ``(操作符, 值)`` 元组交给 ``CRUDBase._resolve_condition``。
    """

    elder_id: str | None = Field(None, description='老人ID', json_schema_extra={'q': 'eq'})
    order_id: str | None = Field(None, description='关联工单ID', json_schema_extra={'q': 'eq'})
    subsidy_type: int | None = Field(None, description='补贴类型', json_schema_extra={'q': 'eq'})
    subsidy_month: str | None = Field(None, description='补贴月份 yyyy-MM', json_schema_extra={'q': 'eq'})
    amount: int | None = Field(None, description='补贴金额（分）', json_schema_extra={'q': 'eq'})
    audit_status: int | None = Field(None, description='审核状态', json_schema_extra={'q': 'eq'})
    auditor: str | None = Field(None, description='审核人', json_schema_extra={'q': 'eq'})
    audit_time: datetime | None = Field(None, description='审核时间', json_schema_extra={'q': 'between'})
