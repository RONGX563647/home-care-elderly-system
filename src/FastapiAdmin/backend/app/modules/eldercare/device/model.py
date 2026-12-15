from datetime import date, datetime

from sqlalchemy import Date, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from ..base import EldercareBase


class DeviceModel(EldercareBase):
    """智能设备台账模型（D5 / E05）。"""

    __tablename__: str = "t_device"
    __table_args__: dict[str, str] = {"comment": "智能设备台账表"}

    device_id: Mapped[str] = mapped_column(
        String(12), unique=True, nullable=False, index=True, comment="设备ID"
    )
    elder_id: Mapped[str | None] = mapped_column(
        String(12), nullable=True, index=True, comment="绑定老人ID；未绑定为空"
    )
    device_type: Mapped[int] = mapped_column(
        Integer, default=1, nullable=False,
        comment="类型(1:SOS按钮 2:手环 3:门磁 4:烟感 5:红外)",
    )
    device_sn: Mapped[str] = mapped_column(
        String(40), unique=True, nullable=False, comment="设备序列号"
    )
    vendor: Mapped[str | None] = mapped_column(String(64), nullable=True, comment="厂商")
    install_date: Mapped[date | None] = mapped_column(Date, nullable=True, comment="安装日期")
    online_status: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="在线状态(0:离线 1:在线)"
    )
    last_online: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="最后在线时间"
    )
    battery: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="电量百分比")
    status: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="状态(0:正常 1:停用 2:报废)"
    )
