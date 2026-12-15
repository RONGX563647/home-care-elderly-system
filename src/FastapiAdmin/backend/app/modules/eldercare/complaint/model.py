from datetime import datetime

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from ..base import EldercareBase


class ComplaintModel(EldercareBase):
    """投诉模型（D10 / E10）。"""

    __tablename__: str = "t_complaint"
    __table_args__: dict[str, str] = {"comment": "投诉表"}

    complaint_id: Mapped[str] = mapped_column(
        String(16), unique=True, nullable=False, index=True, comment="投诉ID"
    )
    order_id: Mapped[str | None] = mapped_column(
        String(16), nullable=True, index=True, comment="关联工单ID"
    )
    elder_id: Mapped[str] = mapped_column(
        String(12), nullable=False, index=True, comment="老人ID"
    )
    complaint_type: Mapped[int] = mapped_column(
        Integer, default=1, nullable=False,
        comment="类型(1:服务态度 2:服务质量 3:超时 4:收费 5:其他)",
    )
    content: Mapped[str] = mapped_column(String(500), nullable=False, comment="投诉内容")
    channel: Mapped[int] = mapped_column(
        Integer, default=1, nullable=False, comment="渠道(1:电话 2:小程序 3:来访 4:12345)"
    )
    status: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, index=True,
        comment="状态(0:待受理 1:处理中 2:已办结 3:已回退)",
    )
    handler: Mapped[str | None] = mapped_column(String(20), nullable=True, comment="处理人")
    handle_result: Mapped[str | None] = mapped_column(
        String(500), nullable=True, comment="处理结果"
    )
    handle_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="处理时间"
    )
