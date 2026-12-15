from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Date, Integer, Numeric, String

from ..base import EldercareBase


class PriceRuleModel(EldercareBase):
    """计费规则模型（D8，可版本化）。

    工单通过 ``rule_version`` 指向本表，保证「同一工单永远能用当时的规则复算」，
    即便后续调价也不会让历史账单失真。复合唯一约束 (rule_version, item_id, subsidy_type)
    在 ``sql/01_schema.sql`` 中以主键形式表达。
    """

    __tablename__: str = "t_price_rule"
    __table_args__: dict[str, str] = {"comment": "计费规则表"}

    rule_version: Mapped[str] = mapped_column(
        String(12), nullable=False, index=True, comment="规则版本号，如 PR20260101"
    )
    item_id: Mapped[str] = mapped_column(String(8), nullable=False, index=True, comment="服务项目ID")
    subsidy_type: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="适用补贴类型(0—3)"
    )
    price: Mapped[int] = mapped_column(Integer, default=0, nullable=False, comment="该规则下的价格（分）")
    subsidy_ratio: Mapped[Decimal] = mapped_column(
        Numeric(4, 2), default=Decimal("0.00"), nullable=False, comment="补贴比例 0—1"
    )
    effective_date: Mapped[date] = mapped_column(Date, nullable=False, comment="生效日期")
    expire_date: Mapped[date | None] = mapped_column(
        Date, nullable=True, comment="失效日期；NULL 表示长期有效"
    )
    status: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="状态(0:生效 1:停用)"
    )
