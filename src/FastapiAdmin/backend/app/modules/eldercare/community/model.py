from typing import TYPE_CHECKING

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..base import EldercareBase

if TYPE_CHECKING:
    from ..elder.model import ElderModel


class CommunityModel(EldercareBase):
    """社区网格模型（D3 / E03）。"""

    __tablename__: str = "t_community"
    __table_args__: dict[str, str] = {"comment": "社区网格表"}

    community_id: Mapped[str] = mapped_column(
        String(12), unique=True, nullable=False, index=True,
        comment="社区ID：区划 6 位 + 社区 6 位",
    )
    community_name: Mapped[str] = mapped_column(String(64), nullable=False, comment="社区名称")
    street_code: Mapped[str] = mapped_column(
        String(9), nullable=False, index=True,
        comment="所属街道行政区划码（区县 6 位 + 街道 3 位）",
    )
    grid_code: Mapped[str] = mapped_column(String(16), nullable=False, comment="网格编号")
    lng: Mapped[float | None] = mapped_column(nullable=True, comment="中心点经度")
    lat: Mapped[float | None] = mapped_column(nullable=True, comment="中心点纬度")
    elder_count: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="在册老人数（冗余统计）"
    )
    status: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="状态(0:启用 1:停用)"
    )

    elders: Mapped[list["ElderModel"]] = relationship(
        back_populates="community", primaryjoin="CommunityModel.community_id == foreign(ElderModel.community_id)"
    )
