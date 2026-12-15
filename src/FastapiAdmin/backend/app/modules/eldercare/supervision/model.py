from datetime import date

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Date, Integer, String

from ..base import EldercareBase


class SupervisionModel(EldercareBase):
    """监管检查记录模型（D12）。"""

    __tablename__: str = "t_supervision"
    __table_args__: dict[str, str] = {"comment": "监管检查记录表"}

    provider_id: Mapped[str] = mapped_column(
        String(10), nullable=False, index=True, comment="服务商ID"
    )
    check_type: Mapped[int] = mapped_column(
        Integer, default=1, nullable=False,
        comment="检查类型(1:例行检查 2:专项检查 3:投诉核查 4:飞行检查)",
    )
    check_date: Mapped[date] = mapped_column(Date, nullable=False, index=True, comment="检查日期")
    inspector: Mapped[str] = mapped_column(String(20), nullable=False, comment="检查人")
    result: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="结论(0:合格 1:基本合格 2:不合格)"
    )
    issue_desc: Mapped[str | None] = mapped_column(
        String(500), nullable=True, comment="问题描述"
    )
    rectify_date: Mapped[date | None] = mapped_column(Date, nullable=True, comment="整改期限")
    status: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="状态(0:待整改 1:整改中 2:已闭环)"
    )
