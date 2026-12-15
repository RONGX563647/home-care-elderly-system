"""服务项目 —— 数据契约（创建 / 更新 / 输出 / 查询）。

对应物理表 ``服务项目表``。金额字段单位一律为「分」。
"""

from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.modules.eldercare.base.schema import EldercareOutSchema, EldercareQueryBase


class ServiceItemCreateSchema(BaseModel):
    """创建服务项目。"""

    item_id: str = Field(..., max_length=8, description='服务项目ID')
    item_name: str = Field(..., max_length=64, description='项目名称')
    category: int = Field(..., ge=1, le=6, description='六助分类：1=助餐 / 2=助浴 / 3=助洁 / 4=助医 / 5=助行 / 6=助急')
    unit: str = Field(..., max_length=16, description='计量单位')
    duration: int = Field(..., description='标准时长（分钟）')
    price: int = Field(..., description='标准价（分）')
    subsidy_ratio: Decimal = Field(..., max_digits=4, decimal_places=2, description='补贴比例')
    status: int = Field(..., ge=0, le=1, description='状态：0=上架 / 1=下架')


class ServiceItemUpdateSchema(BaseModel):
    """更新服务项目。

    全字段可选：``CRUDBase.update`` 用 ``exclude_unset=True`` 取差异，
    只有调用方显式提交的键才会被写库。显式传 ``null`` 表示清空该字段。
    """

    item_id: str | None = Field(None, max_length=8, description='服务项目ID')
    item_name: str | None = Field(None, max_length=64, description='项目名称')
    category: int | None = Field(None, ge=1, le=6, description='六助分类：1=助餐 / 2=助浴 / 3=助洁 / 4=助医 / 5=助行 / 6=助急')
    unit: str | None = Field(None, max_length=16, description='计量单位')
    duration: int | None = Field(None, description='标准时长（分钟）')
    price: int | None = Field(None, description='标准价（分）')
    subsidy_ratio: Decimal | None = Field(None, max_digits=4, decimal_places=2, description='补贴比例')
    status: int | None = Field(None, ge=0, le=1, description='状态：0=上架 / 1=下架')


class ServiceItemOutSchema(EldercareOutSchema):
    """服务项目输出。

    继承 ``EldercareOutSchema`` 获得 id 与审计字段；
    ``model_config`` 沿用基类的 ``from_attributes=True``，可直接由 ORM 对象构造。
    """

    item_id: str = Field(..., max_length=8, description='服务项目ID')
    item_name: str = Field(..., max_length=64, description='项目名称')
    category: int = Field(..., ge=1, le=6, description='六助分类：1=助餐 / 2=助浴 / 3=助洁 / 4=助医 / 5=助行 / 6=助急')
    unit: str = Field(..., max_length=16, description='计量单位')
    duration: int = Field(..., description='标准时长（分钟）')
    price: int = Field(..., description='标准价（分）')
    subsidy_ratio: Decimal = Field(..., max_digits=4, decimal_places=2, description='补贴比例')
    status: int = Field(..., ge=0, le=1, description='状态：0=上架 / 1=下架')


class ServiceItemQueryParam(EldercareQueryBase):
    """服务项目查询参数。

    字段上的 ``json_schema_extra={"q": ...}`` 由 ``search_to_dict`` 读取，
    翻译成 ``(操作符, 值)`` 元组交给 ``CRUDBase._resolve_condition``。
    """

    item_id: str | None = Field(None, description='服务项目ID', json_schema_extra={'q': 'eq'})
    item_name: str | None = Field(None, description='项目名称', json_schema_extra={'q': 'eq'})
    category: int | None = Field(None, description='六助分类', json_schema_extra={'q': 'eq'})
    unit: str | None = Field(None, description='计量单位', json_schema_extra={'q': 'eq'})
    duration: int | None = Field(None, description='标准时长（分钟）', json_schema_extra={'q': 'eq'})
    price: int | None = Field(None, description='标准价（分）', json_schema_extra={'q': 'eq'})
    subsidy_ratio: Decimal | None = Field(None, description='补贴比例')
    status: int | None = Field(None, description='状态', json_schema_extra={'q': 'eq'})
