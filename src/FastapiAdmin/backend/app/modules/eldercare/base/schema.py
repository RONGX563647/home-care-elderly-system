"""居家养老业务域 —— Schema 公共基类。

三个约定
========
1. **输出模型一律带审计字段。**
   ``id`` / ``created_time`` / ``updated_time`` / ``is_deleted`` / ``deleted_time``
   由基类统一声明，业务 Schema 只写自身字段，避免 21 个模块重复 5 行样板。
   ``deleted_time`` 也一并回显：回收站列表要显示「删除于何时」，只给一个
   ``is_deleted`` 布尔值，前端无法排序也无法告诉用户数据是什么时候没的。

2. **更新模型全字段可选。**
   框架内置模块的 ``NoticeUpdateSchema`` 直接继承 Create 模型（全字段必填），
   调用方改一个字段就要把整行传回来。本域改为全可选：``CRUDBase.update`` 用
   ``exclude_unset=True`` 取差异，只更新调用方真正提交的键，配合
   「显式传 null 以清空字段」的语义，是一次正确的 PATCH。

3. **查询参数用 ``json_schema_extra={"q": op}`` 声明操作符。**
   框架的 ``search_to_dict`` 读取该标记生成 ``(op, value)`` 元组，
   再由 ``CRUDBase._resolve_condition`` 翻译成 SQL 条件。操作符穷举见
   ``app/core/base_crud.py`` 的 ``_OPERATOR_MAP``。
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.core.base_schema import BaseQueryParam
from app.core.validator import DateTimeStr


class EldercareOutSchema(BaseModel):
    """业务模型输出基类：主键 + 审计字段。"""

    model_config = ConfigDict(from_attributes=True)

    id: int = Field(description="主键ID")
    created_time: DateTimeStr | None = Field(default=None, description="创建时间")
    updated_time: DateTimeStr | None = Field(default=None, description="更新时间")
    is_deleted: bool = Field(default=False, description="是否已删除")
    deleted_time: DateTimeStr | None = Field(default=None, description="删除时间")


class EldercareQueryBase(BaseQueryParam):
    """业务模型查询基类。

    ``created_time`` / ``updated_time`` 时间范围由 ``BaseQueryParam`` 提供，
    ``search_to_dict`` 会把 ``created_time=[start, end]`` 自动转成 between 条件。
    """

    id: int | None = Field(None, description="主键ID", json_schema_extra={"q": "eq"})


def optional_fields(schema_cls: type[BaseModel]) -> dict[str, Any]:
    """把一个 Create 模型的所有字段复制为「可选」，用于生成 Update 模型。

    仅用于文档/测试说明，实际 Update 模型在 schema.py 中显式声明，
    以获得准确的 OpenAPI 描述与编辑器补全。
    """
    return {
        name: (field.annotation | None, None)
        for name, field in schema_cls.model_fields.items()
    }


__all__ = ["EldercareOutSchema", "EldercareQueryBase", "datetime"]
