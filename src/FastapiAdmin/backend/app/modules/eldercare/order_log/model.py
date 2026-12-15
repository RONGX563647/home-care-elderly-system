from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from ..base import EldercareBase


class OrderLogModel(EldercareBase):
    """工单轨迹明细模型（D9 / E09，约 900 万行，按月分区）。

    支撑「单工单时间线回放」：按 ``order_id`` + ``event_time`` 顺序取出即完整过程。
    物理主键在 ``sql/01_schema.sql`` 中为 ``(log_id, event_time)``，因为 MySQL
    要求分区表主键包含分区键。
    """

    __tablename__: str = "t_order_log"
    __table_args__: dict[str, str] = {"comment": "工单轨迹明细表（按月分区）"}

    order_id: Mapped[str] = mapped_column(
        String(16), nullable=False, index=True, comment="工单ID"
    )
    event_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True, comment="事件时间"
    )
    event_type: Mapped[int] = mapped_column(
        Integer, nullable=False,
        comment="事件类型(1:创建 2:派单 3:接单 4:签到 5:签退 6:完成 7:取消 8:改派)",
    )
    operator: Mapped[str | None] = mapped_column(String(20), nullable=True, comment="操作人")
    from_status: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="变更前状态")
    to_status: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="变更后状态")
    lng: Mapped[float | None] = mapped_column(Float, nullable=True, comment="签到经度")
    lat: Mapped[float | None] = mapped_column(Float, nullable=True, comment="签到纬度")
    photo_url: Mapped[str | None] = mapped_column(String(255), nullable=True, comment="现场照片地址")
    remark: Mapped[str | None] = mapped_column(String(255), nullable=True, comment="备注")
