"""账单 —— 数据契约（创建 / 更新 / 输出 / 查询）。

对应物理表 ``账单表``。金额字段单位一律为「分」。
"""

from datetime import date
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.modules.eldercare.base.schema import EldercareOutSchema, EldercareQueryBase


class BillCreateSchema(BaseModel):
    """创建账单。"""

    bill_id: str = Field(..., max_length=16, description='账单ID')
    order_id: str = Field(..., max_length=16, description='工单ID（唯一）')
    elder_id: str = Field(..., max_length=12, description='老人ID')
    total_amt: int = Field(..., description='账单总额（分）')
    subsidy_amt: int = Field(..., description='补贴金额（分）')
    self_amt: int = Field(..., description='自费金额（分）')
    pay_status: int = Field(..., ge=0, le=2, description='支付状态：0=未付 / 1=已付 / 2=已退')
    pay_time: datetime | None = Field(None, description='支付时间')
    pay_channel: int | None = Field(None, ge=1, le=4, description='支付渠道：1=微信 / 2=支付宝 / 3=现金 / 4=银行卡')
    settle_date: date | None = Field(None, description='结算日期')


class BillUpdateSchema(BaseModel):
    """更新账单。

    全字段可选：``CRUDBase.update`` 用 ``exclude_unset=True`` 取差异，
    只有调用方显式提交的键才会被写库。显式传 ``null`` 表示清空该字段。
    """

    bill_id: str | None = Field(None, max_length=16, description='账单ID')
    order_id: str | None = Field(None, max_length=16, description='工单ID（唯一）')
    elder_id: str | None = Field(None, max_length=12, description='老人ID')
    total_amt: int | None = Field(None, description='账单总额（分）')
    subsidy_amt: int | None = Field(None, description='补贴金额（分）')
    self_amt: int | None = Field(None, description='自费金额（分）')
    pay_status: int | None = Field(None, ge=0, le=2, description='支付状态：0=未付 / 1=已付 / 2=已退')
    pay_time: datetime | None = Field(None, description='支付时间')
    pay_channel: int | None = Field(None, ge=1, le=4, description='支付渠道：1=微信 / 2=支付宝 / 3=现金 / 4=银行卡')
    settle_date: date | None = Field(None, description='结算日期')


class BillOutSchema(EldercareOutSchema):
    """账单输出。

    继承 ``EldercareOutSchema`` 获得 id 与审计字段；
    ``model_config`` 沿用基类的 ``from_attributes=True``，可直接由 ORM 对象构造。
    """

    bill_id: str = Field(..., max_length=16, description='账单ID')
    order_id: str = Field(..., max_length=16, description='工单ID（唯一）')
    elder_id: str = Field(..., max_length=12, description='老人ID')
    total_amt: int = Field(..., description='账单总额（分）')
    subsidy_amt: int = Field(..., description='补贴金额（分）')
    self_amt: int = Field(..., description='自费金额（分）')
    pay_status: int = Field(..., ge=0, le=2, description='支付状态：0=未付 / 1=已付 / 2=已退')
    pay_time: datetime | None = Field(None, description='支付时间')
    pay_channel: int | None = Field(None, ge=1, le=4, description='支付渠道：1=微信 / 2=支付宝 / 3=现金 / 4=银行卡')
    settle_date: date | None = Field(None, description='结算日期')


class BillQueryParam(EldercareQueryBase):
    """账单查询参数。

    字段上的 ``json_schema_extra={"q": ...}`` 由 ``search_to_dict`` 读取，
    翻译成 ``(操作符, 值)`` 元组交给 ``CRUDBase._resolve_condition``。
    """

    bill_id: str | None = Field(None, description='账单ID', json_schema_extra={'q': 'eq'})
    order_id: str | None = Field(None, description='工单ID（唯一）', json_schema_extra={'q': 'eq'})
    elder_id: str | None = Field(None, description='老人ID', json_schema_extra={'q': 'eq'})
    total_amt: int | None = Field(None, description='账单总额（分）', json_schema_extra={'q': 'eq'})
    subsidy_amt: int | None = Field(None, description='补贴金额（分）', json_schema_extra={'q': 'eq'})
    self_amt: int | None = Field(None, description='自费金额（分）', json_schema_extra={'q': 'eq'})
    pay_status: int | None = Field(None, description='支付状态', json_schema_extra={'q': 'eq'})
    pay_time: datetime | None = Field(None, description='支付时间', json_schema_extra={'q': 'between'})
    pay_channel: int | None = Field(None, description='支付渠道', json_schema_extra={'q': 'eq'})
    settle_date: date | None = Field(None, description='结算日期', json_schema_extra={'q': 'eq'})
