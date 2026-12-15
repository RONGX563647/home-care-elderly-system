from typing import TYPE_CHECKING

from sqlalchemy import Float, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..base import EldercareBase

if TYPE_CHECKING:
    from ..elder.model import ElderModel


class AddressModel(EldercareBase):
    """住址与空间网格模型（D3 / E03）。与老人 1:1。"""

    __tablename__: str = "t_address"
    __table_args__: dict[str, str] = {"comment": "住址与空间网格表"}

    address_id: Mapped[str] = mapped_column(
        String(14), unique=True, nullable=False, index=True,
        comment="地址ID：老人ID 12 位 + 序号 2 位",
    )
    elder_id: Mapped[str] = mapped_column(
        String(12), unique=True, nullable=False, index=True, comment="老人ID（1:1）"
    )
    community_id: Mapped[str] = mapped_column(
        String(12), nullable=False, index=True, comment="社区ID"
    )
    grid_code: Mapped[str] = mapped_column(String(16), nullable=False, comment="网格编号")
    building: Mapped[str | None] = mapped_column(String(32), nullable=True, comment="楼栋")
    unit_no: Mapped[str | None] = mapped_column(String(16), nullable=True, comment="单元")
    room_no: Mapped[str | None] = mapped_column(String(16), nullable=True, comment="门牌号")
    lng: Mapped[float | None] = mapped_column(Float, nullable=True, comment="经度")
    lat: Mapped[float | None] = mapped_column(Float, nullable=True, comment="纬度")

    elder: Mapped["ElderModel"] = relationship(
        back_populates="address",
        primaryjoin="foreign(AddressModel.elder_id) == ElderModel.elder_id",
    )
