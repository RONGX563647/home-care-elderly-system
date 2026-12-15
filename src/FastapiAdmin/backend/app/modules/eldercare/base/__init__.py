"""居家养老业务域 —— 模型公共基类。

设计说明
========
框架内置模型（app/modules/system/*）以 ``ModelMixin + UserMixin`` 组合，主键为自增 ``id``。
业务表沿用同一套基础设施，便于复用 ``CRUDBase`` 的条件解析、软删除、分页与权限过滤，
同时在业务语义上做两处扩展：

1. **主键统一为自增 BIGINT ``id``，业务码作为唯一列。**
   报告表 5-2/5-3 以业务码作主键（如 ``elder_id CHAR(12)``）。若照搬，``CRUDBase.update(id=...)``
   这类写死在框架里的 ``id: int`` 签名将无法使用，且 MySQL InnoDB 聚簇索引在随机字符串主键上
   会产生页分裂。实际落地取折中：``id`` 作物理主键，业务码 ``elder_id`` 建唯一索引，
   对外 API 与报表仍以业务码为准。``sql/01_schema.sql`` 提供直接按业务码建模的等效 DDL。

2. **金额一律整数分。**
   ``amount`` 等列用 ``Integer``（对应 DDL 的 ``INT``，单位分），不做浮点转换，
   避免「0.1 + 0.2」这类二进制浮点误差进入账务。

3. **不继承 ``UserMixin``。**
   该 Mixin 会为 created_by/updated_by/deleted_by 建立三条指向 ``sys_user`` 的关系，
   业务表数量多（21 张），每条关系都会在查询时触发额外 join 开销；本域不记操作人外键，
   改由业务语义的操作人字段（如 ``handler``、``assessor``、``creator``）与框架操作日志承担。
"""

from datetime import UTC, datetime

from sqlalchemy import BigInteger, Boolean, DateTime, Index, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.core.base_model import JSONType, MappedBase


class EldercareBase(MappedBase):
    """业务表公共字段基类。

    提供自增主键、审计时间与软删除标记。两条高频索引列
    （``is_deleted``、``created_time``）用 ``index=True`` 声明，各表据此生成
    ``idx_<表>_is_deleted`` 与 ``idx_<表>_created``；复合业务索引由各表的
    ``__table_args__`` 按查询模式单独声明，不在基类里统一加。
    """

    __abstract__ = True

    # SQLite 只把 `INTEGER PRIMARY KEY` 认作 rowid 别名，`BIGINT PRIMARY KEY`
    # 不会自动取号。生产库（MySQL）要 BIGINT，测试库（SQLite）要 INTEGER，
    # 用 with_variant 一次声明、按方言分别编译，比在测试里手工塞 id 干净。
    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"),
        primary_key=True,
        autoincrement=True,
        comment="主键ID",
    )
    is_deleted: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        index=True,
        comment="是否已删除(0:否 1:是)",
    )
    created_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
        index=True,
        comment="创建时间",
    )
    updated_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
        comment="更新时间",
    )
    deleted_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        default=None,
        nullable=True,
        comment="删除时间",
    )


__all__ = ["EldercareBase", "Index", "JSONType"]
