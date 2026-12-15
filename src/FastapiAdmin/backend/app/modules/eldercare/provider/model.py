from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..base import EldercareBase

if TYPE_CHECKING:
    from ..caregiver.model import CaregiverModel


class ProviderModel(EldercareBase):
    """服务商模型（D11 / E11）。

    ``rating`` 用 ``Numeric(3, 2)`` 而非浮点：评级是可比对的业务指标，
    浮点会让 4.35 这类值在比较与排序时出现意外。
    """

    __tablename__: str = "t_provider"
    __table_args__: dict[str, str] = {"comment": "服务商表"}

    provider_id: Mapped[str] = mapped_column(
        String(10), unique=True, nullable=False, index=True, comment="服务商ID"
    )
    provider_name: Mapped[str] = mapped_column(String(64), nullable=False, comment="服务商名称")
    license_no: Mapped[str] = mapped_column(
        String(40), unique=True, nullable=False, comment="资质编号"
    )
    service_scope: Mapped[str] = mapped_column(String(100), nullable=False, comment="服务范围")
    contact_name: Mapped[str | None] = mapped_column(String(20), nullable=True, comment="联系人")
    contact_phone: Mapped[str | None] = mapped_column(String(20), nullable=True, comment="联系电话")
    address: Mapped[str | None] = mapped_column(String(128), nullable=True, comment="地址")
    rating: Mapped[Decimal] = mapped_column(
        Numeric(3, 2), default=Decimal("0.00"), nullable=False, comment="评级 0—5"
    )
    credit_score: Mapped[int] = mapped_column(
        Integer, default=100, nullable=False, comment="信用分 0—100"
    )
    status: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="状态(0:正常 1:暂停 2:退出)"
    )

    caregivers: Mapped[list["CaregiverModel"]] = relationship(
        back_populates="provider",
        primaryjoin="ProviderModel.provider_id == foreign(CaregiverModel.provider_id)",
    )
