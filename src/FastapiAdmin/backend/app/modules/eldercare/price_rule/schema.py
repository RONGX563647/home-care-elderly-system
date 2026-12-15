"""计费规则 —— 数据契约（创建 / 更新 / 输出 / 查询）。

对应物理表 ``计费规则表（版本化）``。金额字段单位一律为「分」。
"""

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.modules.eldercare.base.schema import EldercareOutSchema, EldercareQueryBase


class PriceRuleCreateSchema(BaseModel):
    """创建计费规则。"""

    rule_version: str = Field(..., max_length=12, description='规则版本号')
    item_id: str = Field(..., max_length=8, description='服务项目ID')
    subsidy_type: int = Field(..., ge=0, le=3, description='适用补贴类型：0=无 / 1=高龄 / 2=失能护理 / 3=政府购买服务')
    price: int = Field(..., description='价格（分）')
    subsidy_ratio: Decimal = Field(..., max_digits=4, decimal_places=2, description='补贴比例')
    effective_date: date = Field(..., description='生效日期')
    expire_date: date | None = Field(None, description='失效日期')
    status: int = Field(..., ge=0, le=1, description='状态：0=生效 / 1=停用')


class PriceRuleUpdateSchema(BaseModel):
    """更新计费规则。

    全字段可选：``CRUDBase.update`` 用 ``exclude_unset=True`` 取差异，
    只有调用方显式提交的键才会被写库。显式传 ``null`` 表示清空该字段。
    """

    rule_version: str | None = Field(None, max_length=12, description='规则版本号')
    item_id: str | None = Field(None, max_length=8, description='服务项目ID')
    subsidy_type: int | None = Field(None, ge=0, le=3, description='适用补贴类型：0=无 / 1=高龄 / 2=失能护理 / 3=政府购买服务')
    price: int | None = Field(None, description='价格（分）')
    subsidy_ratio: Decimal | None = Field(None, max_digits=4, decimal_places=2, description='补贴比例')
    effective_date: date | None = Field(None, description='生效日期')
    expire_date: date | None = Field(None, description='失效日期')
    status: int | None = Field(None, ge=0, le=1, description='状态：0=生效 / 1=停用')


class PriceRuleOutSchema(EldercareOutSchema):
    """计费规则输出。

    继承 ``EldercareOutSchema`` 获得 id 与审计字段；
    ``model_config`` 沿用基类的 ``from_attributes=True``，可直接由 ORM 对象构造。
    """

    rule_version: str = Field(..., max_length=12, description='规则版本号')
    item_id: str = Field(..., max_length=8, description='服务项目ID')
    subsidy_type: int = Field(..., ge=0, le=3, description='适用补贴类型：0=无 / 1=高龄 / 2=失能护理 / 3=政府购买服务')
    price: int = Field(..., description='价格（分）')
    subsidy_ratio: Decimal = Field(..., max_digits=4, decimal_places=2, description='补贴比例')
    effective_date: date = Field(..., description='生效日期')
    expire_date: date | None = Field(None, description='失效日期')
    status: int = Field(..., ge=0, le=1, description='状态：0=生效 / 1=停用')


class PriceRuleQueryParam(EldercareQueryBase):
    """计费规则查询参数。

    字段上的 ``json_schema_extra={"q": ...}`` 由 ``search_to_dict`` 读取，
    翻译成 ``(操作符, 值)`` 元组交给 ``CRUDBase._resolve_condition``。
    """

    rule_version: str | None = Field(None, description='规则版本号', json_schema_extra={'q': 'eq'})
    item_id: str | None = Field(None, description='服务项目ID', json_schema_extra={'q': 'eq'})
    subsidy_type: int | None = Field(None, description='适用补贴类型', json_schema_extra={'q': 'eq'})
    price: int | None = Field(None, description='价格（分）', json_schema_extra={'q': 'eq'})
    subsidy_ratio: Decimal | None = Field(None, description='补贴比例')
    effective_date: date | None = Field(None, description='生效日期', json_schema_extra={'q': 'eq'})
    expire_date: date | None = Field(None, description='失效日期', json_schema_extra={'q': 'eq'})
    status: int | None = Field(None, description='状态', json_schema_extra={'q': 'eq'})
