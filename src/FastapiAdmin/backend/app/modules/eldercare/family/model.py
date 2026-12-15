from typing import TYPE_CHECKING

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..base import EldercareBase

if TYPE_CHECKING:
    from ..elder.model import ElderModel


class FamilyModel(EldercareBase):
    """家属与监护人模型（D2 / E02）。"""

    __tablename__: str = "t_family"
    __table_args__: dict[str, str] = {"comment": "家属与监护人表"}

    elder_id: Mapped[str] = mapped_column(
        String(12), nullable=False, index=True, comment="老人ID"
    )
    name: Mapped[str] = mapped_column(String(20), nullable=False, comment="家属姓名")
    relation: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False,
        comment="关系(0:子女 1:配偶 2:其他亲属 3:监护人 4:邻里)",
    )
    phone: Mapped[str] = mapped_column(String(20), nullable=False, comment="联系电话")
    is_guardian: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="是否监护人(0:否 1:是)"
    )
    is_emergency: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="是否紧急联系人(0:否 1:是)"
    )
    address: Mapped[str | None] = mapped_column(String(128), nullable=True, comment="居住地址")

    elder: Mapped["ElderModel"] = relationship(
        back_populates="families",
        primaryjoin="foreign(FamilyModel.elder_id) == ElderModel.elder_id",
    )
