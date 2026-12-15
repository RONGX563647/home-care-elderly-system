from datetime import datetime

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from ..base import EldercareBase


class AlertModel(EldercareBase):
    """预警记录模型（D6 / E06）。

    ``device_id`` 可空：电话报警、家属报警等人工来源没有设备。
    ``resp_time`` 与 ``trigger_time`` 之差即响应时长，是监管报表的核心指标。
    """

    __tablename__: str = "t_alert"
    __table_args__: dict[str, str] = {"comment": "预警记录表"}

    alert_id: Mapped[str] = mapped_column(
        String(16), unique=True, nullable=False, index=True, comment="预警ID"
    )
    elder_id: Mapped[str] = mapped_column(
        String(12), nullable=False, index=True, comment="老人ID"
    )
    device_id: Mapped[str | None] = mapped_column(
        String(12), nullable=True, index=True, comment="设备ID；人工报警时为空"
    )
    alert_type: Mapped[int] = mapped_column(
        Integer, default=1, nullable=False,
        comment="类型(1:SOS 2:跌倒 3:体征异常 4:设备离线)",
    )
    alert_level: Mapped[int] = mapped_column(
        Integer, default=1, nullable=False, comment="等级(1:一般 2:较重 3:紧急 4:危急)"
    )
    trigger_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True, comment="触发时间"
    )
    resp_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="响应时间；用于计算响应时长"
    )
    handler: Mapped[str | None] = mapped_column(String(20), nullable=True, comment="响应人")
    result: Mapped[str | None] = mapped_column(String(100), nullable=True, comment="处置结果")
    status: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False,
        comment="状态(0:待响应 1:已响应 2:已处置 3:误报)",
    )
