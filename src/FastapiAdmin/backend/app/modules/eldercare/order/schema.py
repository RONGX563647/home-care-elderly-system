"""服务工单 —— 数据契约（创建 / 更新 / 输出 / 查询）。

对应物理表 ``服务工单主表``。金额字段单位一律为「分」。
"""

from datetime import datetime

from pydantic import BaseModel, Field

from app.modules.eldercare.base.schema import EldercareOutSchema, EldercareQueryBase


class OrderCreateSchema(BaseModel):
    """创建服务工单。"""

    order_id: str = Field(..., max_length=16, description='工单ID（日期 8 位 + 序号 8 位）')
    elder_id: str = Field(..., max_length=12, description='老人ID')
    item_id: str = Field(..., max_length=8, description='服务项目ID')
    provider_id: str | None = Field(None, max_length=10, description='服务商ID')
    caregiver_id: str | None = Field(None, max_length=10, description='护理员ID')
    plan_time: datetime = Field(..., description='计划服务时间')
    start_time: datetime | None = Field(None, description='签到时间')
    end_time: datetime | None = Field(None, description='签退时间')
    status: int = Field(..., description='状态：0=待派 / 1=已派 / 2=已接 / 3=服务中 / 4=完成 / 5=已结算 / 9=取消')
    amount: int = Field(..., description='工单总额（分）')
    subsidy_amount: int = Field(..., description='补贴金额（分）')
    self_amount: int = Field(..., description='自费金额（分）')
    rule_version: str | None = Field(None, max_length=12, description='计费规则版本')
    source: int = Field(..., ge=1, le=4, description='来源：1=小程序 / 2=电话 / 3=网格员代办 / 4=一键呼叫')
    creator: str | None = Field(None, max_length=20, description='受理人')
    cancel_reason: str | None = Field(None, max_length=100, description='取消原因')


class OrderUpdateSchema(BaseModel):
    """更新服务工单。

    全字段可选：``CRUDBase.update`` 用 ``exclude_unset=True`` 取差异，
    只有调用方显式提交的键才会被写库。显式传 ``null`` 表示清空该字段。
    """

    order_id: str | None = Field(None, max_length=16, description='工单ID（日期 8 位 + 序号 8 位）')
    elder_id: str | None = Field(None, max_length=12, description='老人ID')
    item_id: str | None = Field(None, max_length=8, description='服务项目ID')
    provider_id: str | None = Field(None, max_length=10, description='服务商ID')
    caregiver_id: str | None = Field(None, max_length=10, description='护理员ID')
    plan_time: datetime | None = Field(None, description='计划服务时间')
    start_time: datetime | None = Field(None, description='签到时间')
    end_time: datetime | None = Field(None, description='签退时间')
    status: int | None = Field(None, description='状态：0=待派 / 1=已派 / 2=已接 / 3=服务中 / 4=完成 / 5=已结算 / 9=取消')
    amount: int | None = Field(None, description='工单总额（分）')
    subsidy_amount: int | None = Field(None, description='补贴金额（分）')
    self_amount: int | None = Field(None, description='自费金额（分）')
    rule_version: str | None = Field(None, max_length=12, description='计费规则版本')
    source: int | None = Field(None, ge=1, le=4, description='来源：1=小程序 / 2=电话 / 3=网格员代办 / 4=一键呼叫')
    creator: str | None = Field(None, max_length=20, description='受理人')
    cancel_reason: str | None = Field(None, max_length=100, description='取消原因')


class OrderOutSchema(EldercareOutSchema):
    """服务工单输出。

    继承 ``EldercareOutSchema`` 获得 id 与审计字段；
    ``model_config`` 沿用基类的 ``from_attributes=True``，可直接由 ORM 对象构造。
    """

    order_id: str = Field(..., max_length=16, description='工单ID（日期 8 位 + 序号 8 位）')
    elder_id: str = Field(..., max_length=12, description='老人ID')
    item_id: str = Field(..., max_length=8, description='服务项目ID')
    provider_id: str | None = Field(None, max_length=10, description='服务商ID')
    caregiver_id: str | None = Field(None, max_length=10, description='护理员ID')
    plan_time: datetime = Field(..., description='计划服务时间')
    start_time: datetime | None = Field(None, description='签到时间')
    end_time: datetime | None = Field(None, description='签退时间')
    status: int = Field(..., description='状态：0=待派 / 1=已派 / 2=已接 / 3=服务中 / 4=完成 / 5=已结算 / 9=取消')
    amount: int = Field(..., description='工单总额（分）')
    subsidy_amount: int = Field(..., description='补贴金额（分）')
    self_amount: int = Field(..., description='自费金额（分）')
    rule_version: str | None = Field(None, max_length=12, description='计费规则版本')
    source: int = Field(..., ge=1, le=4, description='来源：1=小程序 / 2=电话 / 3=网格员代办 / 4=一键呼叫')
    creator: str | None = Field(None, max_length=20, description='受理人')
    cancel_reason: str | None = Field(None, max_length=100, description='取消原因')


class OrderQueryParam(EldercareQueryBase):
    """服务工单查询参数。

    字段上的 ``json_schema_extra={"q": ...}`` 由 ``search_to_dict`` 读取，
    翻译成 ``(操作符, 值)`` 元组交给 ``CRUDBase._resolve_condition``。
    """

    order_id: str | None = Field(None, description='工单ID（日期 8 位 + 序号 8 位）', json_schema_extra={'q': 'eq'})
    elder_id: str | None = Field(None, description='老人ID', json_schema_extra={'q': 'eq'})
    item_id: str | None = Field(None, description='服务项目ID', json_schema_extra={'q': 'eq'})
    provider_id: str | None = Field(None, description='服务商ID', json_schema_extra={'q': 'eq'})
    caregiver_id: str | None = Field(None, description='护理员ID', json_schema_extra={'q': 'eq'})
    plan_time: list[datetime] | None = Field(None, description='计划服务时间', json_schema_extra={'q': 'between'})
    start_time: list[datetime] | None = Field(None, description='签到时间', json_schema_extra={'q': 'between'})
    end_time: list[datetime] | None = Field(None, description='签退时间', json_schema_extra={'q': 'between'})
    status: int | None = Field(None, description='状态', json_schema_extra={'q': 'eq'})
    amount: int | None = Field(None, description='工单总额（分）', json_schema_extra={'q': 'eq'})
    subsidy_amount: int | None = Field(None, description='补贴金额（分）', json_schema_extra={'q': 'eq'})
    self_amount: int | None = Field(None, description='自费金额（分）', json_schema_extra={'q': 'eq'})
    rule_version: str | None = Field(None, description='计费规则版本', json_schema_extra={'q': 'eq'})
    source: int | None = Field(None, description='来源', json_schema_extra={'q': 'eq'})
    creator: str | None = Field(None, description='受理人', json_schema_extra={'q': 'eq'})
    cancel_reason: str | None = Field(None, description='取消原因', json_schema_extra={'q': 'eq'})
