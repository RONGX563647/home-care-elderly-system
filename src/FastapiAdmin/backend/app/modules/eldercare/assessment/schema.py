"""能力评估 —— 数据契约（创建 / 更新 / 输出 / 查询）。

对应物理表 ``能力评估记录表``。金额字段单位一律为「分」。
"""

from datetime import date

from pydantic import BaseModel, ConfigDict, Field

from app.modules.eldercare.base.schema import EldercareOutSchema, EldercareQueryBase


class AssessmentCreateSchema(BaseModel):
    """创建能力评估。"""

    assess_id: str = Field(..., max_length=14, description='评估流水号')
    elder_id: str = Field(..., max_length=12, description='老人ID')
    assess_date: date = Field(..., description='评估日期')
    next_date: date | None = Field(None, description='复评到期日')
    adl_score: int = Field(..., description='ADL 量表原始分')
    iadl_score: int = Field(..., description='IADL 量表原始分')
    level: int = Field(..., ge=0, le=3, description='评定等级：0=自理 / 1=轻度失能 / 2=中度失能 / 3=重度失能')
    assessor: str = Field(..., max_length=20, description='评估员')
    assess_org: str | None = Field(None, max_length=64, description='评估机构')
    status: int = Field(..., description='状态：0=草稿 / 1=待复核 / 2=已公示 / 3=已确认 / 9=作废')
    remark: str | None = Field(None, max_length=255, description='评估说明')


class AssessmentUpdateSchema(BaseModel):
    """更新能力评估。

    全字段可选：``CRUDBase.update`` 用 ``exclude_unset=True`` 取差异，
    只有调用方显式提交的键才会被写库。显式传 ``null`` 表示清空该字段。
    """

    assess_id: str | None = Field(None, max_length=14, description='评估流水号')
    elder_id: str | None = Field(None, max_length=12, description='老人ID')
    assess_date: date | None = Field(None, description='评估日期')
    next_date: date | None = Field(None, description='复评到期日')
    adl_score: int | None = Field(None, description='ADL 量表原始分')
    iadl_score: int | None = Field(None, description='IADL 量表原始分')
    level: int | None = Field(None, ge=0, le=3, description='评定等级：0=自理 / 1=轻度失能 / 2=中度失能 / 3=重度失能')
    assessor: str | None = Field(None, max_length=20, description='评估员')
    assess_org: str | None = Field(None, max_length=64, description='评估机构')
    status: int | None = Field(None, description='状态：0=草稿 / 1=待复核 / 2=已公示 / 3=已确认 / 9=作废')
    remark: str | None = Field(None, max_length=255, description='评估说明')


class AssessmentOutSchema(EldercareOutSchema):
    """能力评估输出。

    继承 ``EldercareOutSchema`` 获得 id 与审计字段；
    ``model_config`` 沿用基类的 ``from_attributes=True``，可直接由 ORM 对象构造。
    """

    assess_id: str = Field(..., max_length=14, description='评估流水号')
    elder_id: str = Field(..., max_length=12, description='老人ID')
    assess_date: date = Field(..., description='评估日期')
    next_date: date | None = Field(None, description='复评到期日')
    adl_score: int = Field(..., description='ADL 量表原始分')
    iadl_score: int = Field(..., description='IADL 量表原始分')
    level: int = Field(..., ge=0, le=3, description='评定等级：0=自理 / 1=轻度失能 / 2=中度失能 / 3=重度失能')
    assessor: str = Field(..., max_length=20, description='评估员')
    assess_org: str | None = Field(None, max_length=64, description='评估机构')
    status: int = Field(..., description='状态：0=草稿 / 1=待复核 / 2=已公示 / 3=已确认 / 9=作废')
    remark: str | None = Field(None, max_length=255, description='评估说明')


class AssessmentQueryParam(EldercareQueryBase):
    """能力评估查询参数。

    字段上的 ``json_schema_extra={"q": ...}`` 由 ``search_to_dict`` 读取，
    翻译成 ``(操作符, 值)`` 元组交给 ``CRUDBase._resolve_condition``。
    """

    assess_id: str | None = Field(None, description='评估流水号', json_schema_extra={'q': 'eq'})
    elder_id: str | None = Field(None, description='老人ID', json_schema_extra={'q': 'eq'})
    assess_date: date | None = Field(None, description='评估日期', json_schema_extra={'q': 'eq'})
    next_date: date | None = Field(None, description='复评到期日', json_schema_extra={'q': 'eq'})
    adl_score: int | None = Field(None, description='ADL 量表原始分', json_schema_extra={'q': 'eq'})
    iadl_score: int | None = Field(None, description='IADL 量表原始分', json_schema_extra={'q': 'eq'})
    level: int | None = Field(None, description='评定等级', json_schema_extra={'q': 'eq'})
    assessor: str | None = Field(None, description='评估员', json_schema_extra={'q': 'eq'})
    assess_org: str | None = Field(None, description='评估机构', json_schema_extra={'q': 'eq'})
    status: int | None = Field(None, description='状态', json_schema_extra={'q': 'eq'})
    remark: str | None = Field(None, description='评估说明', json_schema_extra={'q': 'eq'})
