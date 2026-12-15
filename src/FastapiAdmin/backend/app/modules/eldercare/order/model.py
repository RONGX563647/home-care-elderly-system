from datetime import datetime

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import DateTime, Integer, String

from ..base import EldercareBase


class OrderModel(EldercareBase):
    """服务工单模型（D7 / E07，约 180 万行）。

    金额三列恒满足 ``amount = subsidy_amount + self_amount``，单位均为「分」。
    ``status`` 为报告 §5.4 与表 5-2 统一的口径：0 待派 / 1 已派 / 2 已接 /
    3 服务中 / 4 完成 / 5 已结算 / 9 取消（共 7 个状态值）。
    """

    __tablename__: str = "t_order"
    __table_args__: dict[str, str] = {"comment": "服务工单主表"}

    order_id: Mapped[str] = mapped_column(
        String(16), unique=True, nullable=False, index=True,
        comment="工单ID：日期 8 位 + 序号 8 位",
    )
    elder_id: Mapped[str] = mapped_column(
        String(12), nullable=False, index=True, comment="老人ID"
    )
    item_id: Mapped[str] = mapped_column(String(8), nullable=False, comment="服务项目ID")
    provider_id: Mapped[str | None] = mapped_column(
        String(10), nullable=True, index=True, comment="服务商ID；派单后非空"
    )
    caregiver_id: Mapped[str | None] = mapped_column(
        String(10), nullable=True, index=True, comment="护理员ID；派单后非空"
    )
    plan_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True, comment="计划服务时间"
    )
    start_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="签到时间"
    )
    end_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="签退时间"
    )
    status: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, index=True,
        comment="状态(0:待派 1:已派 2:已接 3:服务中 4:完成 5:已结算 9:取消)",
    )
    amount: Mapped[int] = mapped_column(Integer, default=0, nullable=False, comment="工单总额（分）")
    subsidy_amount: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="补贴金额（分）"
    )
    self_amount: Mapped[int] = mapped_column(Integer, default=0, nullable=False, comment="自费金额（分）")
    rule_version: Mapped[str | None] = mapped_column(
        String(12), nullable=True, comment="计费所用规则版本"
    )
    source: Mapped[int] = mapped_column(
        Integer, default=1, nullable=False,
        comment="来源(1:小程序 2:电话 3:网格员代办 4:一键呼叫)",
    )
    creator: Mapped[str | None] = mapped_column(String(20), nullable=True, comment="受理人")
    cancel_reason: Mapped[str | None] = mapped_column(String(100), nullable=True, comment="取消原因")
