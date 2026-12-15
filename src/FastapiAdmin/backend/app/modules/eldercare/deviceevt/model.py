from datetime import datetime

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import DateTime, Integer, String

from ..base import EldercareBase
from ..base import JSONType


class DeviceEventModel(EldercareBase):
    """设备事件模型（D5，约 900 万行，按月分区）。

    注意：分区表的主键必须包含分区键 ``event_time``，因此本模型在
    ``sql/01_schema.sql`` 中的物理主键是 ``(log_id, event_time)``。ORM 侧仍以
    自增 ``id`` 映射 ``log_id`` 便于 ``CRUDBase`` 复用，写入时由数据库补 ``event_time``；
    如需在 MySQL 上按分区裁剪查询，请直接在 DAL 层用 ``event_time`` 作为过滤条件。
    """

    __tablename__: str = "t_device_event"
    __table_args__: dict[str, str] = {"comment": "设备事件表（按月分区）"}

    device_id: Mapped[str] = mapped_column(
        String(12), nullable=False, index=True, comment="设备ID"
    )
    event_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True, comment="事件时间"
    )
    event_type: Mapped[int] = mapped_column(
        Integer, nullable=False,
        comment="事件类型(1:心跳 2:SOS 3:跌倒 4:离线 5:低电 6:开门)",
    )
    payload: Mapped[dict | None] = mapped_column(JSONType, nullable=True, comment="原始报文")
