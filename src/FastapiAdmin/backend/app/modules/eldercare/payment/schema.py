"""支付流水 —— 数据契约（创建 / 更新 / 输出 / 查询）。

对应物理表 ``支付流水表``。金额字段单位一律为「分」。
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.modules.eldercare.base.schema import EldercareOutSchema, EldercareQueryBase


class PaymentCreateSchema(BaseModel):
    """创建支付流水。"""

    bill_id: str = Field(..., max_length=16, description='账单ID')
    pay_channel: int = Field(..., ge=1, le=4, description='渠道：1=微信 / 2=支付宝 / 3=现金 / 4=银行卡')
    pay_amt: int = Field(..., description='实付金额（分）')
    trade_no: str | None = Field(None, max_length=64, description='第三方交易号')
    pay_time: datetime = Field(..., description='支付时间')
    status: int = Field(..., ge=0, le=3, description='状态：0=待支付 / 1=成功 / 2=失败 / 3=已退款')


class PaymentUpdateSchema(BaseModel):
    """更新支付流水。

    全字段可选：``CRUDBase.update`` 用 ``exclude_unset=True`` 取差异，
    只有调用方显式提交的键才会被写库。显式传 ``null`` 表示清空该字段。
    """

    bill_id: str | None = Field(None, max_length=16, description='账单ID')
    pay_channel: int | None = Field(None, ge=1, le=4, description='渠道：1=微信 / 2=支付宝 / 3=现金 / 4=银行卡')
    pay_amt: int | None = Field(None, description='实付金额（分）')
    trade_no: str | None = Field(None, max_length=64, description='第三方交易号')
    pay_time: datetime | None = Field(None, description='支付时间')
    status: int | None = Field(None, ge=0, le=3, description='状态：0=待支付 / 1=成功 / 2=失败 / 3=已退款')


class PaymentOutSchema(EldercareOutSchema):
    """支付流水输出。

    继承 ``EldercareOutSchema`` 获得 id 与审计字段；
    ``model_config`` 沿用基类的 ``from_attributes=True``，可直接由 ORM 对象构造。
    """

    bill_id: str = Field(..., max_length=16, description='账单ID')
    pay_channel: int = Field(..., ge=1, le=4, description='渠道：1=微信 / 2=支付宝 / 3=现金 / 4=银行卡')
    pay_amt: int = Field(..., description='实付金额（分）')
    trade_no: str | None = Field(None, max_length=64, description='第三方交易号')
    pay_time: datetime = Field(..., description='支付时间')
    status: int = Field(..., ge=0, le=3, description='状态：0=待支付 / 1=成功 / 2=失败 / 3=已退款')


class PaymentQueryParam(EldercareQueryBase):
    """支付流水查询参数。

    字段上的 ``json_schema_extra={"q": ...}`` 由 ``search_to_dict`` 读取，
    翻译成 ``(操作符, 值)`` 元组交给 ``CRUDBase._resolve_condition``。
    """

    bill_id: str | None = Field(None, description='账单ID', json_schema_extra={'q': 'eq'})
    pay_channel: int | None = Field(None, description='渠道', json_schema_extra={'q': 'eq'})
    pay_amt: int | None = Field(None, description='实付金额（分）', json_schema_extra={'q': 'eq'})
    trade_no: str | None = Field(None, description='第三方交易号', json_schema_extra={'q': 'eq'})
    pay_time: datetime | None = Field(None, description='支付时间', json_schema_extra={'q': 'between'})
    status: int | None = Field(None, description='状态', json_schema_extra={'q': 'eq'})
