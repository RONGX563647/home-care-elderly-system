"""服务商 —— 数据契约（创建 / 更新 / 输出 / 查询）。

对应物理表 ``服务商表``。金额字段单位一律为「分」。
"""

from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.modules.eldercare.base.schema import EldercareOutSchema, EldercareQueryBase


class ProviderCreateSchema(BaseModel):
    """创建服务商。"""

    provider_id: str = Field(..., max_length=10, description='服务商ID')
    provider_name: str = Field(..., max_length=64, description='服务商名称')
    license_no: str = Field(..., max_length=40, description='资质编号')
    service_scope: str = Field(..., max_length=100, description='服务范围')
    contact_name: str | None = Field(None, max_length=20, description='联系人')
    contact_phone: str | None = Field(None, max_length=20, description='联系电话')
    address: str | None = Field(None, max_length=128, description='地址')
    rating: Decimal = Field(..., max_digits=3, decimal_places=2, description='评级')
    credit_score: int = Field(..., description='信用分')
    status: int = Field(..., ge=0, le=2, description='状态：0=正常 / 1=暂停 / 2=退出')


class ProviderUpdateSchema(BaseModel):
    """更新服务商。

    全字段可选：``CRUDBase.update`` 用 ``exclude_unset=True`` 取差异，
    只有调用方显式提交的键才会被写库。显式传 ``null`` 表示清空该字段。
    """

    provider_id: str | None = Field(None, max_length=10, description='服务商ID')
    provider_name: str | None = Field(None, max_length=64, description='服务商名称')
    license_no: str | None = Field(None, max_length=40, description='资质编号')
    service_scope: str | None = Field(None, max_length=100, description='服务范围')
    contact_name: str | None = Field(None, max_length=20, description='联系人')
    contact_phone: str | None = Field(None, max_length=20, description='联系电话')
    address: str | None = Field(None, max_length=128, description='地址')
    rating: Decimal | None = Field(None, max_digits=3, decimal_places=2, description='评级')
    credit_score: int | None = Field(None, description='信用分')
    status: int | None = Field(None, ge=0, le=2, description='状态：0=正常 / 1=暂停 / 2=退出')


class ProviderOutSchema(EldercareOutSchema):
    """服务商输出。

    继承 ``EldercareOutSchema`` 获得 id 与审计字段；
    ``model_config`` 沿用基类的 ``from_attributes=True``，可直接由 ORM 对象构造。
    """

    provider_id: str = Field(..., max_length=10, description='服务商ID')
    provider_name: str = Field(..., max_length=64, description='服务商名称')
    license_no: str = Field(..., max_length=40, description='资质编号')
    service_scope: str = Field(..., max_length=100, description='服务范围')
    contact_name: str | None = Field(None, max_length=20, description='联系人')
    contact_phone: str | None = Field(None, max_length=20, description='联系电话')
    address: str | None = Field(None, max_length=128, description='地址')
    rating: Decimal = Field(..., max_digits=3, decimal_places=2, description='评级')
    credit_score: int = Field(..., description='信用分')
    status: int = Field(..., ge=0, le=2, description='状态：0=正常 / 1=暂停 / 2=退出')


class ProviderQueryParam(EldercareQueryBase):
    """服务商查询参数。

    字段上的 ``json_schema_extra={"q": ...}`` 由 ``search_to_dict`` 读取，
    翻译成 ``(操作符, 值)`` 元组交给 ``CRUDBase._resolve_condition``。
    """

    provider_id: str | None = Field(None, description='服务商ID', json_schema_extra={'q': 'eq'})
    provider_name: str | None = Field(None, description='服务商名称', json_schema_extra={'q': 'eq'})
    license_no: str | None = Field(None, description='资质编号', json_schema_extra={'q': 'eq'})
    service_scope: str | None = Field(None, description='服务范围', json_schema_extra={'q': 'eq'})
    contact_name: str | None = Field(None, description='联系人', json_schema_extra={'q': 'eq'})
    contact_phone: str | None = Field(None, description='联系电话', json_schema_extra={'q': 'eq'})
    address: str | None = Field(None, description='地址', json_schema_extra={'q': 'eq'})
    rating: Decimal | None = Field(None, description='评级')
    credit_score: int | None = Field(None, description='信用分', json_schema_extra={'q': 'eq'})
    status: int | None = Field(None, description='状态', json_schema_extra={'q': 'eq'})
