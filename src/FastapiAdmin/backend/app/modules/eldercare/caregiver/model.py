from typing import TYPE_CHECKING

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..base import EldercareBase

if TYPE_CHECKING:
    from ..provider.model import ProviderModel


class CaregiverModel(EldercareBase):
    """服务人员（护理员）模型（D11 / E12）。"""

    __tablename__: str = "t_caregiver"
    __table_args__: dict[str, str] = {"comment": "服务人员表"}

    caregiver_id: Mapped[str] = mapped_column(
        String(10), unique=True, nullable=False, index=True, comment="护理员ID"
    )
    provider_id: Mapped[str] = mapped_column(
        String(10), nullable=False, index=True, comment="所属服务商ID"
    )
    name: Mapped[str] = mapped_column(String(20), nullable=False, comment="姓名")
    gender: Mapped[str] = mapped_column(
        String(1), default="F", nullable=False, comment="性别(M:男 F:女)"
    )
    phone: Mapped[str] = mapped_column(String(20), nullable=False, comment="联系电话")
    cert_no: Mapped[str | None] = mapped_column(String(40), nullable=True, comment="护理员证书编号")
    cert_level: Mapped[int] = mapped_column(
        Integer, default=1, nullable=False,
        comment="证书等级(1:初级 2:中级 3:高级 4:技师)",
    )
    skill_tags: Mapped[str | None] = mapped_column(
        String(100), nullable=True, comment="技能标签，逗号分隔"
    )
    work_status: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, index=True,
        comment="工作状态(0:空闲 1:服务中 2:休假 3:离职)",
    )

    provider: Mapped["ProviderModel"] = relationship(
        back_populates="caregivers",
        primaryjoin="foreign(CaregiverModel.provider_id) == ProviderModel.provider_id",
    )
