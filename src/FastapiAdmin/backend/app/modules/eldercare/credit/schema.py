"""信用评分 —— 数据契约（创建 / 更新 / 输出 / 查询）。

对应物理表 ``信用记录表``。金额字段单位一律为「分」。
"""

from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.modules.eldercare.base.schema import EldercareOutSchema, EldercareQueryBase


class CreditCreateSchema(BaseModel):
    """创建信用评分。"""

    provider_id: str = Field(..., max_length=10, description='服务商ID')
    quarter: str = Field(..., max_length=6, description='季度标识 yyyyQq')
    score: int = Field(..., description='信用分')
    order_count: int = Field(..., description='本季度完成工单数')
    complaint_count: int = Field(..., description='本季度投诉数')
    on_time_rate: Decimal = Field(..., max_digits=5, decimal_places=2, description='准时率（%）')
    deduct_reason: str | None = Field(None, max_length=255, description='扣分原因')
    rank_no: int | None = Field(None, description='区级排名')


class CreditUpdateSchema(BaseModel):
    """更新信用评分。

    全字段可选：``CRUDBase.update`` 用 ``exclude_unset=True`` 取差异，
    只有调用方显式提交的键才会被写库。显式传 ``null`` 表示清空该字段。
    """

    provider_id: str | None = Field(None, max_length=10, description='服务商ID')
    quarter: str | None = Field(None, max_length=6, description='季度标识 yyyyQq')
    score: int | None = Field(None, description='信用分')
    order_count: int | None = Field(None, description='本季度完成工单数')
    complaint_count: int | None = Field(None, description='本季度投诉数')
    on_time_rate: Decimal | None = Field(None, max_digits=5, decimal_places=2, description='准时率（%）')
    deduct_reason: str | None = Field(None, max_length=255, description='扣分原因')
    rank_no: int | None = Field(None, description='区级排名')


class CreditOutSchema(EldercareOutSchema):
    """信用评分输出。

    继承 ``EldercareOutSchema`` 获得 id 与审计字段；
    ``model_config`` 沿用基类的 ``from_attributes=True``，可直接由 ORM 对象构造。
    """

    provider_id: str = Field(..., max_length=10, description='服务商ID')
    quarter: str = Field(..., max_length=6, description='季度标识 yyyyQq')
    score: int = Field(..., description='信用分')
    order_count: int = Field(..., description='本季度完成工单数')
    complaint_count: int = Field(..., description='本季度投诉数')
    on_time_rate: Decimal = Field(..., max_digits=5, decimal_places=2, description='准时率（%）')
    deduct_reason: str | None = Field(None, max_length=255, description='扣分原因')
    rank_no: int | None = Field(None, description='区级排名')


class CreditQueryParam(EldercareQueryBase):
    """信用评分查询参数。

    字段上的 ``json_schema_extra={"q": ...}`` 由 ``search_to_dict`` 读取，
    翻译成 ``(操作符, 值)`` 元组交给 ``CRUDBase._resolve_condition``。
    """

    provider_id: str | None = Field(None, description='服务商ID', json_schema_extra={'q': 'eq'})
    quarter: str | None = Field(None, description='季度标识 yyyyQq', json_schema_extra={'q': 'eq'})
    score: int | None = Field(None, description='信用分', json_schema_extra={'q': 'eq'})
    order_count: int | None = Field(None, description='本季度完成工单数', json_schema_extra={'q': 'eq'})
    complaint_count: int | None = Field(None, description='本季度投诉数', json_schema_extra={'q': 'eq'})
    on_time_rate: Decimal | None = Field(None, description='准时率（%）')
    deduct_reason: str | None = Field(None, description='扣分原因', json_schema_extra={'q': 'eq'})
    rank_no: int | None = Field(None, description='区级排名', json_schema_extra={'q': 'eq'})
