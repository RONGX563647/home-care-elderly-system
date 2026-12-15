"""居家养老业务域 —— 数据访问公共基类。

为什么需要这一层
================
框架的 ``CRUDBase`` 判断「是否支持软删除」的条件是三列同时存在
（``is_deleted`` / ``deleted_time`` / ``deleted_id``），而本域 ``EldercareBase``
刻意不含 ``deleted_id``（见 ``eldercare/base/__init__.py`` 第 3 点）。
若不覆盖，``CRUDBase.delete()`` 会走**物理删除**分支 —— 与「审计可追溯」的
业务要求正好相反，而框架的 ``_soft_delete_values()`` 还会写入不存在的
``deleted_id`` 列，直接抛 SQLAlchemy ``ArgumentError``。所以这里显式接管三处：

- ``_supports_soft_delete``：只认 ``is_deleted`` + ``deleted_time``
- ``_soft_delete_values``：不再注入 ``deleted_id``
- ``restore``：恢复时不重置 ``deleted_id``

其余能力（条件解析、分页、预加载、数据权限）全部复用框架实现，不重复造轮子。
"""

from datetime import UTC, datetime
from typing import Any, TypeVar

from pydantic import BaseModel
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_crud import CRUDBase
from app.core.base_schema import AuthSchema
from app.core.exceptions import CustomException
from app.core.logger import logger

ModelT = TypeVar("ModelT")
CreateT = TypeVar("CreateT", bound=BaseModel)
UpdateT = TypeVar("UpdateT", bound=BaseModel)


class EldercareCRUD(CRUDBase[ModelT, CreateT, UpdateT]):
    """业务模型数据层基类。

    子类只需提供 ``model``，例如::

        class ElderCRUD(EldercareCRUD[ElderModel, ElderCreateSchema, ElderUpdateSchema]):
            def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
                super().__init__(model=ElderModel, auth=auth, db=db)
    """

    # ── 软删除适配 ────────────────────────────────────────────────────

    @property
    def _supports_soft_delete(self) -> bool:
        return all(hasattr(self.model, attr) for attr in ("is_deleted", "deleted_time"))

    def _soft_delete_values(self) -> dict[str, Any]:
        return {"is_deleted": True, "deleted_time": datetime.now(UTC)}

    async def restore(self, id: int, data: dict[str, Any] | None = None) -> ModelT:
        """恢复软删除记录，可选覆盖若干字段。"""
        if not self._supports_soft_delete:
            raise CustomException(msg="该数据不支持恢复")
        obj = await self.get(id=id, include_deleted=True)
        if not obj:
            raise CustomException(msg="恢复失败，该数据不存在")

        values: dict[str, Any] = dict(data or {})
        values.update(is_deleted=False, deleted_time=None)
        user = self.auth.user
        if user.id and hasattr(self.model, "updated_id"):
            values["updated_id"] = user.id
        try:
            pk = self._get_pk_col()
            await self.db.execute(update(self.model).where(pk == id).values(**values))
            await self.db.flush()
            restored = await self.get(id=id)
            if not restored:
                raise CustomException(msg="恢复失败，该数据不存在")
            return restored
        except CustomException:
            raise
        except Exception:
            logger.exception("恢复失败")
            raise

    # ── 业务码查询 ────────────────────────────────────────────────────

    async def get_by_code(self, code_field: str, code: str) -> ModelT | None:
        """按业务码（elder_id / order_id / …）取单条，自动过滤软删除。"""
        return await self.get(**{code_field: code})

    async def exists_code(self, code_field: str, code: str, exclude_id: int | None = None) -> bool:
        """业务码是否已被占用；``exclude_id`` 用于更新时排除自身。"""
        obj = await self.get(**{code_field: code})
        return bool(obj) and obj.id != exclude_id
