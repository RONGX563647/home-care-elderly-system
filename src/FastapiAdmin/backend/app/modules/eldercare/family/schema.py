"""家属联系人 —— 数据契约（创建 / 更新 / 输出 / 查询）。

对应物理表 ``家属与监护人表``。金额字段单位一律为「分」。
"""

from pydantic import BaseModel, ConfigDict, Field

from app.modules.eldercare.base.schema import EldercareOutSchema, EldercareQueryBase


class FamilyCreateSchema(BaseModel):
    """创建家属联系人。"""

    elder_id: str = Field(..., max_length=12, description='老人ID')
    name: str = Field(..., max_length=20, description='家属姓名')
    relation: int = Field(..., ge=0, le=4, description='关系：0=子女 / 1=配偶 / 2=其他亲属 / 3=监护人 / 4=邻里')
    phone: str = Field(..., max_length=20, description='联系电话')
    is_guardian: int = Field(..., ge=0, le=1, description='是否监护人：0=否 / 1=是')
    is_emergency: int = Field(..., ge=0, le=1, description='是否紧急联系人：0=否 / 1=是')
    address: str | None = Field(None, max_length=128, description='居住地址')


class FamilyUpdateSchema(BaseModel):
    """更新家属联系人。

    全字段可选：``CRUDBase.update`` 用 ``exclude_unset=True`` 取差异，
    只有调用方显式提交的键才会被写库。显式传 ``null`` 表示清空该字段。
    """

    elder_id: str | None = Field(None, max_length=12, description='老人ID')
    name: str | None = Field(None, max_length=20, description='家属姓名')
    relation: int | None = Field(None, ge=0, le=4, description='关系：0=子女 / 1=配偶 / 2=其他亲属 / 3=监护人 / 4=邻里')
    phone: str | None = Field(None, max_length=20, description='联系电话')
    is_guardian: int | None = Field(None, ge=0, le=1, description='是否监护人：0=否 / 1=是')
    is_emergency: int | None = Field(None, ge=0, le=1, description='是否紧急联系人：0=否 / 1=是')
    address: str | None = Field(None, max_length=128, description='居住地址')


class FamilyOutSchema(EldercareOutSchema):
    """家属联系人输出。

    继承 ``EldercareOutSchema`` 获得 id 与审计字段；
    ``model_config`` 沿用基类的 ``from_attributes=True``，可直接由 ORM 对象构造。
    """

    elder_id: str = Field(..., max_length=12, description='老人ID')
    name: str = Field(..., max_length=20, description='家属姓名')
    relation: int = Field(..., ge=0, le=4, description='关系：0=子女 / 1=配偶 / 2=其他亲属 / 3=监护人 / 4=邻里')
    phone: str = Field(..., max_length=20, description='联系电话')
    is_guardian: int = Field(..., ge=0, le=1, description='是否监护人：0=否 / 1=是')
    is_emergency: int = Field(..., ge=0, le=1, description='是否紧急联系人：0=否 / 1=是')
    address: str | None = Field(None, max_length=128, description='居住地址')


class FamilyQueryParam(EldercareQueryBase):
    """家属联系人查询参数。

    字段上的 ``json_schema_extra={"q": ...}`` 由 ``search_to_dict`` 读取，
    翻译成 ``(操作符, 值)`` 元组交给 ``CRUDBase._resolve_condition``。
    """

    elder_id: str | None = Field(None, description='老人ID', json_schema_extra={'q': 'eq'})
    name: str | None = Field(None, description='家属姓名', json_schema_extra={'q': 'eq'})
    relation: int | None = Field(None, description='关系', json_schema_extra={'q': 'eq'})
    phone: str | None = Field(None, description='联系电话', json_schema_extra={'q': 'eq'})
    is_guardian: int | None = Field(None, description='是否监护人', json_schema_extra={'q': 'eq'})
    is_emergency: int | None = Field(None, description='是否紧急联系人', json_schema_extra={'q': 'eq'})
    address: str | None = Field(None, description='居住地址', json_schema_extra={'q': 'eq'})
