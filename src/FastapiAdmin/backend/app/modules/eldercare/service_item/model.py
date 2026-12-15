from decimal import Decimal

from sqlalchemy import Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from ..base import EldercareBase


class ServiceItemModel(EldercareBase):
    """服务项目模型（D8 / E08）。六助分类见 ``category`` 注释。"""

    __tablename__: str = "t_service_item"
    __table_args__: dict[str, str] = {"comment": "服务项目表"}

    item_id: Mapped[str] = mapped_column(
        String(8), unique=True, nullable=False, index=True, comment="服务项目ID"
    )
    item_name: Mapped[str] = mapped_column(String(64), nullable=False, comment="项目名称")
    category: Mapped[int] = mapped_column(
        Integer, default=1, nullable=False, index=True,
        comment="六助分类(1:助餐 2:助浴 3:助洁 4:助医 5:助行 6:助急)",
    )
    unit: Mapped[str] = mapped_column(String(16), default="次", nullable=False, comment="计量单位")
    duration: Mapped[int] = mapped_column(Integer, default=60, nullable=False, comment="标准时长（分钟）")
    price: Mapped[int] = mapped_column(Integer, default=0, nullable=False, comment="标准价（分）")
    subsidy_ratio: Mapped[Decimal] = mapped_column(
        Numeric(4, 2), default=Decimal("0.00"), nullable=False, comment="补贴比例 0—1"
    )
    status: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="状态(0:上架 1:下架)"
    )
