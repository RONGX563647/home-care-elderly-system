from datetime import datetime

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from ..base import EldercareBase


class SubsidyModel(EldercareBase):
    """补贴台账模型（D11 / E14）。

    粒度是「人 + 月 + 类型」，``order_id`` 可为空（整月定额补贴不对应具体工单）。
    ``subsidy_month`` 存 ``yyyy-MM`` 字符串而非 DATE：月度账期是标识而非时点，
    用字符串可避免跨时区解释差异。
    """

    __tablename__: str = "t_subsidy"
    __table_args__: dict[str, str] = {"comment": "补贴台账表"}

    elder_id: Mapped[str] = mapped_column(
        String(12), nullable=False, index=True, comment="老人ID"
    )
    order_id: Mapped[str | None] = mapped_column(
        String(16), nullable=True, index=True, comment="关联工单ID，可回溯"
    )
    subsidy_type: Mapped[int] = mapped_column(
        Integer, default=1, nullable=False,
        comment="补贴类型(1:高龄 2:失能护理 3:政府购买服务)",
    )
    subsidy_month: Mapped[str] = mapped_column(
        String(7), nullable=False, index=True, comment="补贴月份 yyyy-MM"
    )
    amount: Mapped[int] = mapped_column(Integer, default=0, nullable=False, comment="补贴金额（分）")
    audit_status: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="审核状态(0:待审 1:通过 2:驳回)"
    )
    auditor: Mapped[str | None] = mapped_column(String(20), nullable=True, comment="审核人")
    audit_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="审核时间"
    )
