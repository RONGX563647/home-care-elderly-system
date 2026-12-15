"""监管检查 —— 数据契约（创建 / 更新 / 输出 / 查询）。

对应物理表 ``监管检查记录表``。金额字段单位一律为「分」。
"""

from datetime import date

from pydantic import BaseModel, ConfigDict, Field

from app.modules.eldercare.base.schema import EldercareOutSchema, EldercareQueryBase


class SupervisionCreateSchema(BaseModel):
    """创建监管检查。"""

    provider_id: str = Field(..., max_length=10, description='服务商ID')
    check_type: int = Field(..., ge=1, le=4, description='检查类型：1=例行检查 / 2=专项检查 / 3=投诉核查 / 4=飞行检查')
    check_date: date = Field(..., description='检查日期')
    inspector: str = Field(..., max_length=20, description='检查人')
    result: int = Field(..., ge=0, le=2, description='结论：0=合格 / 1=基本合格 / 2=不合格')
    issue_desc: str | None = Field(None, max_length=500, description='问题描述')
    rectify_date: date | None = Field(None, description='整改期限')
    status: int = Field(..., ge=0, le=2, description='状态：0=待整改 / 1=整改中 / 2=已闭环')


class SupervisionUpdateSchema(BaseModel):
    """更新监管检查。

    全字段可选：``CRUDBase.update`` 用 ``exclude_unset=True`` 取差异，
    只有调用方显式提交的键才会被写库。显式传 ``null`` 表示清空该字段。
    """

    provider_id: str | None = Field(None, max_length=10, description='服务商ID')
    check_type: int | None = Field(None, ge=1, le=4, description='检查类型：1=例行检查 / 2=专项检查 / 3=投诉核查 / 4=飞行检查')
    check_date: date | None = Field(None, description='检查日期')
    inspector: str | None = Field(None, max_length=20, description='检查人')
    result: int | None = Field(None, ge=0, le=2, description='结论：0=合格 / 1=基本合格 / 2=不合格')
    issue_desc: str | None = Field(None, max_length=500, description='问题描述')
    rectify_date: date | None = Field(None, description='整改期限')
    status: int | None = Field(None, ge=0, le=2, description='状态：0=待整改 / 1=整改中 / 2=已闭环')


class SupervisionOutSchema(EldercareOutSchema):
    """监管检查输出。

    继承 ``EldercareOutSchema`` 获得 id 与审计字段；
    ``model_config`` 沿用基类的 ``from_attributes=True``，可直接由 ORM 对象构造。
    """

    provider_id: str = Field(..., max_length=10, description='服务商ID')
    check_type: int = Field(..., ge=1, le=4, description='检查类型：1=例行检查 / 2=专项检查 / 3=投诉核查 / 4=飞行检查')
    check_date: date = Field(..., description='检查日期')
    inspector: str = Field(..., max_length=20, description='检查人')
    result: int = Field(..., ge=0, le=2, description='结论：0=合格 / 1=基本合格 / 2=不合格')
    issue_desc: str | None = Field(None, max_length=500, description='问题描述')
    rectify_date: date | None = Field(None, description='整改期限')
    status: int = Field(..., ge=0, le=2, description='状态：0=待整改 / 1=整改中 / 2=已闭环')


class SupervisionQueryParam(EldercareQueryBase):
    """监管检查查询参数。

    字段上的 ``json_schema_extra={"q": ...}`` 由 ``search_to_dict`` 读取，
    翻译成 ``(操作符, 值)`` 元组交给 ``CRUDBase._resolve_condition``。
    """

    provider_id: str | None = Field(None, description='服务商ID', json_schema_extra={'q': 'eq'})
    check_type: int | None = Field(None, description='检查类型', json_schema_extra={'q': 'eq'})
    check_date: date | None = Field(None, description='检查日期', json_schema_extra={'q': 'eq'})
    inspector: str | None = Field(None, description='检查人', json_schema_extra={'q': 'eq'})
    result: int | None = Field(None, description='结论', json_schema_extra={'q': 'eq'})
    issue_desc: str | None = Field(None, description='问题描述', json_schema_extra={'q': 'eq'})
    rectify_date: date | None = Field(None, description='整改期限', json_schema_extra={'q': 'eq'})
    status: int | None = Field(None, description='状态', json_schema_extra={'q': 'eq'})
