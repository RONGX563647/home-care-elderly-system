"""老人档案 —— 数据契约（创建 / 更新 / 输出 / 查询）。

对应物理表 ``老人主档表``。金额字段单位一律为「分」。
"""

from datetime import date

from pydantic import BaseModel, ConfigDict, Field

from app.modules.eldercare.base.schema import EldercareOutSchema, EldercareQueryBase


class ElderCreateSchema(BaseModel):
    """创建老人档案。"""

    elder_id: str = Field(..., max_length=12, description='老人ID（区划 6 位 + 序号 6 位）')
    name: str = Field(..., max_length=20, description='姓名')
    gender: str = Field(..., max_length=1, description='性别：F=女 / M=男')
    birth_date: date = Field(..., description='出生日期')
    id_card: str = Field(..., max_length=18, description='身份证号')
    phone: str | None = Field(None, max_length=20, description='联系电话')
    ability_level: int = Field(..., ge=0, le=3, description='能力等级：0=自理 / 1=轻度失能 / 2=中度失能 / 3=重度失能')
    subsidy_type: int = Field(..., ge=0, le=3, description='补贴类型：0=无 / 1=高龄 / 2=失能护理 / 3=政府购买服务')
    living_arrange: int = Field(..., ge=0, le=4, description='居住安排：0=独居 / 1=与配偶同住 / 2=与子女同住 / 3=子女异地 / 4=机构居住')
    main_supporter: int = Field(..., ge=0, le=2, description='主要赡养人：0=子女 / 1=配偶 / 2=社会供养')
    community_id: str | None = Field(None, max_length=12, description='所属社区ID')
    service_status: int = Field(..., ge=0, le=3, description='服务状态：0=待建档 / 1=在服务 / 2=暂停 / 3=终止')
    archive_date: date | None = Field(None, description='建档日期')
    remark: str | None = Field(None, max_length=65535, description='备注')


class ElderUpdateSchema(BaseModel):
    """更新老人档案。

    全字段可选：``CRUDBase.update`` 用 ``exclude_unset=True`` 取差异，
    只有调用方显式提交的键才会被写库。显式传 ``null`` 表示清空该字段。
    """

    elder_id: str | None = Field(None, max_length=12, description='老人ID（区划 6 位 + 序号 6 位）')
    name: str | None = Field(None, max_length=20, description='姓名')
    gender: str | None = Field(None, max_length=1, description='性别：F=女 / M=男')
    birth_date: date | None = Field(None, description='出生日期')
    id_card: str | None = Field(None, max_length=18, description='身份证号')
    phone: str | None = Field(None, max_length=20, description='联系电话')
    ability_level: int | None = Field(None, ge=0, le=3, description='能力等级：0=自理 / 1=轻度失能 / 2=中度失能 / 3=重度失能')
    subsidy_type: int | None = Field(None, ge=0, le=3, description='补贴类型：0=无 / 1=高龄 / 2=失能护理 / 3=政府购买服务')
    living_arrange: int | None = Field(None, ge=0, le=4, description='居住安排：0=独居 / 1=与配偶同住 / 2=与子女同住 / 3=子女异地 / 4=机构居住')
    main_supporter: int | None = Field(None, ge=0, le=2, description='主要赡养人：0=子女 / 1=配偶 / 2=社会供养')
    community_id: str | None = Field(None, max_length=12, description='所属社区ID')
    service_status: int | None = Field(None, ge=0, le=3, description='服务状态：0=待建档 / 1=在服务 / 2=暂停 / 3=终止')
    archive_date: date | None = Field(None, description='建档日期')
    remark: str | None = Field(None, max_length=65535, description='备注')


class ElderOutSchema(EldercareOutSchema):
    """老人档案输出。

    继承 ``EldercareOutSchema`` 获得 id 与审计字段；
    ``model_config`` 沿用基类的 ``from_attributes=True``，可直接由 ORM 对象构造。
    """

    elder_id: str = Field(..., max_length=12, description='老人ID（区划 6 位 + 序号 6 位）')
    name: str = Field(..., max_length=20, description='姓名')
    gender: str = Field(..., max_length=1, description='性别：F=女 / M=男')
    birth_date: date = Field(..., description='出生日期')
    id_card: str = Field(..., max_length=18, description='身份证号')
    phone: str | None = Field(None, max_length=20, description='联系电话')
    ability_level: int = Field(..., ge=0, le=3, description='能力等级：0=自理 / 1=轻度失能 / 2=中度失能 / 3=重度失能')
    subsidy_type: int = Field(..., ge=0, le=3, description='补贴类型：0=无 / 1=高龄 / 2=失能护理 / 3=政府购买服务')
    living_arrange: int = Field(..., ge=0, le=4, description='居住安排：0=独居 / 1=与配偶同住 / 2=与子女同住 / 3=子女异地 / 4=机构居住')
    main_supporter: int = Field(..., ge=0, le=2, description='主要赡养人：0=子女 / 1=配偶 / 2=社会供养')
    community_id: str | None = Field(None, max_length=12, description='所属社区ID')
    service_status: int = Field(..., ge=0, le=3, description='服务状态：0=待建档 / 1=在服务 / 2=暂停 / 3=终止')
    archive_date: date | None = Field(None, description='建档日期')
    remark: str | None = Field(None, max_length=65535, description='备注')


class ElderQueryParam(EldercareQueryBase):
    """老人档案查询参数。

    字段上的 ``json_schema_extra={"q": ...}`` 由 ``search_to_dict`` 读取，
    翻译成 ``(操作符, 值)`` 元组交给 ``CRUDBase._resolve_condition``。
    """

    elder_id: str | None = Field(None, description='老人ID（区划 6 位 + 序号 6 位）', json_schema_extra={'q': 'eq'})
    name: str | None = Field(None, description='姓名', json_schema_extra={'q': 'eq'})
    gender: str | None = Field(None, description='性别', json_schema_extra={'q': 'eq'})
    birth_date: date | None = Field(None, description='出生日期', json_schema_extra={'q': 'eq'})
    id_card: str | None = Field(None, description='身份证号', json_schema_extra={'q': 'eq'})
    phone: str | None = Field(None, description='联系电话', json_schema_extra={'q': 'eq'})
    ability_level: int | None = Field(None, description='能力等级', json_schema_extra={'q': 'eq'})
    subsidy_type: int | None = Field(None, description='补贴类型', json_schema_extra={'q': 'eq'})
    living_arrange: int | None = Field(None, description='居住安排', json_schema_extra={'q': 'eq'})
    main_supporter: int | None = Field(None, description='主要赡养人', json_schema_extra={'q': 'eq'})
    community_id: str | None = Field(None, description='所属社区ID', json_schema_extra={'q': 'eq'})
    service_status: int | None = Field(None, description='服务状态', json_schema_extra={'q': 'eq'})
    archive_date: date | None = Field(None, description='建档日期', json_schema_extra={'q': 'eq'})
    remark: str | None = Field(None, description='备注')
