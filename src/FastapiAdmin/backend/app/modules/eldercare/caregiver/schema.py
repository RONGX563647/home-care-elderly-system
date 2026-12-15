"""服务人员 —— 数据契约（创建 / 更新 / 输出 / 查询）。

对应物理表 ``服务人员表``。金额字段单位一律为「分」。
"""

from pydantic import BaseModel, ConfigDict, Field

from app.modules.eldercare.base.schema import EldercareOutSchema, EldercareQueryBase


class CaregiverCreateSchema(BaseModel):
    """创建服务人员。"""

    caregiver_id: str = Field(..., max_length=10, description='护理员ID')
    provider_id: str = Field(..., max_length=10, description='所属服务商ID')
    name: str = Field(..., max_length=20, description='姓名')
    gender: str = Field(..., max_length=1, description='性别：F=女 / M=男')
    phone: str = Field(..., max_length=20, description='联系电话')
    cert_no: str | None = Field(None, max_length=40, description='护理员证书编号')
    cert_level: int = Field(..., ge=1, le=4, description='证书等级：1=初级 / 2=中级 / 3=高级 / 4=技师')
    skill_tags: str | None = Field(None, max_length=100, description='技能标签')
    work_status: int = Field(..., ge=0, le=3, description='工作状态：0=空闲 / 1=服务中 / 2=休假 / 3=离职')


class CaregiverUpdateSchema(BaseModel):
    """更新服务人员。

    全字段可选：``CRUDBase.update`` 用 ``exclude_unset=True`` 取差异，
    只有调用方显式提交的键才会被写库。显式传 ``null`` 表示清空该字段。
    """

    caregiver_id: str | None = Field(None, max_length=10, description='护理员ID')
    provider_id: str | None = Field(None, max_length=10, description='所属服务商ID')
    name: str | None = Field(None, max_length=20, description='姓名')
    gender: str | None = Field(None, max_length=1, description='性别：F=女 / M=男')
    phone: str | None = Field(None, max_length=20, description='联系电话')
    cert_no: str | None = Field(None, max_length=40, description='护理员证书编号')
    cert_level: int | None = Field(None, ge=1, le=4, description='证书等级：1=初级 / 2=中级 / 3=高级 / 4=技师')
    skill_tags: str | None = Field(None, max_length=100, description='技能标签')
    work_status: int | None = Field(None, ge=0, le=3, description='工作状态：0=空闲 / 1=服务中 / 2=休假 / 3=离职')


class CaregiverOutSchema(EldercareOutSchema):
    """服务人员输出。

    继承 ``EldercareOutSchema`` 获得 id 与审计字段；
    ``model_config`` 沿用基类的 ``from_attributes=True``，可直接由 ORM 对象构造。
    """

    caregiver_id: str = Field(..., max_length=10, description='护理员ID')
    provider_id: str = Field(..., max_length=10, description='所属服务商ID')
    name: str = Field(..., max_length=20, description='姓名')
    gender: str = Field(..., max_length=1, description='性别：F=女 / M=男')
    phone: str = Field(..., max_length=20, description='联系电话')
    cert_no: str | None = Field(None, max_length=40, description='护理员证书编号')
    cert_level: int = Field(..., ge=1, le=4, description='证书等级：1=初级 / 2=中级 / 3=高级 / 4=技师')
    skill_tags: str | None = Field(None, max_length=100, description='技能标签')
    work_status: int = Field(..., ge=0, le=3, description='工作状态：0=空闲 / 1=服务中 / 2=休假 / 3=离职')


class CaregiverQueryParam(EldercareQueryBase):
    """服务人员查询参数。

    字段上的 ``json_schema_extra={"q": ...}`` 由 ``search_to_dict`` 读取，
    翻译成 ``(操作符, 值)`` 元组交给 ``CRUDBase._resolve_condition``。
    """

    caregiver_id: str | None = Field(None, description='护理员ID', json_schema_extra={'q': 'eq'})
    provider_id: str | None = Field(None, description='所属服务商ID', json_schema_extra={'q': 'eq'})
    name: str | None = Field(None, description='姓名', json_schema_extra={'q': 'eq'})
    gender: str | None = Field(None, description='性别', json_schema_extra={'q': 'eq'})
    phone: str | None = Field(None, description='联系电话', json_schema_extra={'q': 'eq'})
    cert_no: str | None = Field(None, description='护理员证书编号', json_schema_extra={'q': 'eq'})
    cert_level: int | None = Field(None, description='证书等级', json_schema_extra={'q': 'eq'})
    skill_tags: str | None = Field(None, description='技能标签', json_schema_extra={'q': 'eq'})
    work_status: int | None = Field(None, description='工作状态', json_schema_extra={'q': 'eq'})
