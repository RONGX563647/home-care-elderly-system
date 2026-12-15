from datetime import date, datetime

from sqlalchemy import Date, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from ..base import EldercareBase


class BillModel(EldercareBase):
    """账单模型（D11 / E15），与工单 1:1。

    ``total_amt = subsidy_amt + self_amt``，单位「分」。
    日终对账时本表合计须与 ``t_payment`` 成功流水合计一致。
    """

    __tablename__: str = "t_bill"
    __table_args__: dict[str, str] = {"comment": "账单表"}

    bill_id: Mapped[str] = mapped_column(
        String(16), unique=True, nullable=False, index=True, comment="账单ID，与工单一一对应"
    )
    order_id: Mapped[str] = mapped_column(
        String(16), unique=True, nullable=False, index=True, comment="工单ID（唯一）"
    )
    elder_id: Mapped[str] = mapped_column(
        String(12), nullable=False, index=True, comment="老人ID"
    )
    total_amt: Mapped[int] = mapped_column(Integer, default=0, nullable=False, comment="账单总额（分）")
    subsidy_amt: Mapped[int] = mapped_column(Integer, default=0, nullable=False, comment="补贴金额（分）")
    self_amt: Mapped[int] = mapped_column(Integer, default=0, nullable=False, comment="自费金额（分）")
    pay_status: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="支付状态(0:未付 1:已付 2:已退)"
    )
    pay_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="支付时间"
    )
    pay_channel: Mapped[int | None] = mapped_column(
        Integer, nullable=True, comment="支付渠道(1:微信 2:支付宝 3:现金 4:银行卡)"
    )
    settle_date: Mapped[date | None] = mapped_column(
        Date, nullable=True, index=True, comment="结算日期；日终与支付流水校验"
    )
