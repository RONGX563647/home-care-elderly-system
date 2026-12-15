from datetime import datetime

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import DateTime, Integer, String

from ..base import EldercareBase


class VisitModel(EldercareBase):
    """回访模型（D10 / E10）。

    ``satisfaction`` 允许为空：多次回访未接通时不应强行填一个默认满意度，
    否则满意度均值和分布会被系统性拉偏。
    """

    __tablename__: str = "t_visit"
    __table_args__: dict[str, str] = {"comment": "回访记录表"}

    order_id: Mapped[str] = mapped_column(
        String(16), nullable=False, index=True, comment="工单ID"
    )
    elder_id: Mapped[str] = mapped_column(
        String(12), nullable=False, index=True, comment="老人ID"
    )
    visit_type: Mapped[int] = mapped_column(
        Integer, default=1, nullable=False, comment="类型(1:服务回访 2:投诉回访 3:例行关怀)"
    )
    visit_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True, comment="回访时间"
    )
    visitor: Mapped[str | None] = mapped_column(String(20), nullable=True, comment="回访人")
    satisfaction: Mapped[int | None] = mapped_column(
        Integer, nullable=True, comment="满意度 1—5"
    )
    visit_result: Mapped[str | None] = mapped_column(
        String(255), nullable=True, comment="回访记录"
    )
