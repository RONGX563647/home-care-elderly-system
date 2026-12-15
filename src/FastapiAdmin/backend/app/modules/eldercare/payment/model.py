from datetime import datetime

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import DateTime, Integer, String

from ..base import EldercareBase


class PaymentModel(EldercareBase):
    """支付流水模型（D11）。

    与账单是 1:N：一次账单可能因支付失败重试产生多条流水，
    因此**对账必须按 status=1（成功）的流水求和**，不能按条数判断。
    """

    __tablename__: str = "t_payment"
    __table_args__: dict[str, str] = {"comment": "支付流水表"}

    bill_id: Mapped[str] = mapped_column(
        String(16), nullable=False, index=True, comment="账单ID"
    )
    pay_channel: Mapped[int] = mapped_column(
        Integer, default=1, nullable=False, comment="渠道(1:微信 2:支付宝 3:现金 4:银行卡)"
    )
    pay_amt: Mapped[int] = mapped_column(Integer, default=0, nullable=False, comment="实付金额（分）")
    trade_no: Mapped[str | None] = mapped_column(
        String(64), nullable=True, index=True, comment="第三方交易号"
    )
    pay_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, comment="支付时间"
    )
    status: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False,
        comment="状态(0:待支付 1:成功 2:失败 3:已退款)",
    )
