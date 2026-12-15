from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import Date, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..base import EldercareBase

if TYPE_CHECKING:
    from ..elder.model import ElderModel


class AssessmentModel(EldercareBase):
    """能力评估记录模型（D4 / E04）。

    ``adl_score`` / ``iadl_score`` 保留原始分，``level`` 可由此复算校验，
    防止上游直接改等级而分数不支撑。
    """

    __tablename__: str = "t_assessment"
    __table_args__: dict[str, str] = {"comment": "能力评估记录表"}

    assess_id: Mapped[str] = mapped_column(
        String(14), unique=True, nullable=False, index=True,
        comment="评估流水号：区划 6 位 + 年度 4 位 + 序号 4 位",
    )
    elder_id: Mapped[str] = mapped_column(
        String(12), nullable=False, index=True, comment="老人ID"
    )
    assess_date: Mapped[date] = mapped_column(Date, nullable=False, index=True, comment="评估日期")
    next_date: Mapped[date | None] = mapped_column(
        Date, nullable=True, index=True, comment="复评到期日；到期前 30 天生成待办"
    )
    adl_score: Mapped[int] = mapped_column(Integer, default=0, nullable=False, comment="ADL 量表原始分")
    iadl_score: Mapped[int] = mapped_column(Integer, default=0, nullable=False, comment="IADL 量表原始分")
    level: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="评定等级(0—3)，与 elder.ability_level 同步"
    )
    assessor: Mapped[str] = mapped_column(String(20), nullable=False, comment="持证评估员")
    assess_org: Mapped[str | None] = mapped_column(String(64), nullable=True, comment="评估机构")
    status: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False,
        comment="状态(0:草稿 1:待复核 2:已公示 3:已确认 9:作废)",
    )
    remark: Mapped[str | None] = mapped_column(String(255), nullable=True, comment="评估说明")

    elder: Mapped["ElderModel"] = relationship(
        back_populates="assessments",
        primaryjoin="foreign(AssessmentModel.elder_id) == ElderModel.elder_id",
    )
