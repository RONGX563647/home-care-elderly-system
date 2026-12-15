from decimal import Decimal

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Integer, Numeric, String

from ..base import EldercareBase


class CreditModel(EldercareBase):
    """信用记录模型（D12 / E13），按服务商 + 季度唯一。"""

    __tablename__: str = "t_credit"
    __table_args__: dict[str, str] = {"comment": "信用记录表"}

    provider_id: Mapped[str] = mapped_column(
        String(10), nullable=False, index=True, comment="服务商ID"
    )
    quarter: Mapped[str] = mapped_column(
        String(6), nullable=False, index=True, comment="季度标识 yyyyQq，如 2026Q1"
    )
    score: Mapped[int] = mapped_column(Integer, default=100, nullable=False, comment="信用分 0—100")
    order_count: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="本季度完成工单数"
    )
    complaint_count: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="本季度投诉数"
    )
    on_time_rate: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), default=Decimal("0.00"), nullable=False, comment="准时率（%）"
    )
    deduct_reason: Mapped[str | None] = mapped_column(
        String(255), nullable=True, comment="扣分原因"
    )
    rank_no: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="区级排名")
