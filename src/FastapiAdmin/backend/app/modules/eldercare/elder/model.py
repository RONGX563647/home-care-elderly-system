from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import Date, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..base import EldercareBase

if TYPE_CHECKING:
    from ..address.model import AddressModel
    from ..assessment.model import AssessmentModel
    from ..community.model import CommunityModel
    from ..family.model import FamilyModel


class ElderModel(EldercareBase):
    """老人主档模型（D1 / E01）。

    ``elder_id`` 为业务码（区划 6 位 + 序号 6 位），建唯一索引；
    物理主键沿用基类的自增 ``id``，理由见 ``eldercare/base/__init__.py``。
    ``id_card`` 生产环境应存入 AES 密文，仅在服务层解密后脱敏输出。
    """

    __tablename__: str = "t_elder"
    __table_args__: dict[str, str] = {"comment": "老人主档表"}

    elder_id: Mapped[str] = mapped_column(
        String(12), unique=True, nullable=False, index=True,
        comment="老人ID：区划 6 位 + 序号 6 位",
    )
    name: Mapped[str] = mapped_column(String(20), nullable=False, comment="姓名")
    gender: Mapped[str] = mapped_column(String(1), nullable=False, comment="性别(M:男 F:女)")
    birth_date: Mapped[date] = mapped_column(Date, nullable=False, comment="出生日期")
    id_card: Mapped[str] = mapped_column(
        String(18), unique=True, nullable=False, comment="身份证号；加密存储，界面脱敏"
    )
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True, comment="联系电话")
    ability_level: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, index=True,
        comment="能力等级(0:自理 1:轻度失能 2:中度失能 3:重度失能)",
    )
    subsidy_type: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False,
        comment="补贴类型(0:无 1:高龄 2:失能护理 3:政府购买服务)",
    )
    living_arrange: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False,
        comment="居住安排(0:独居 1:与配偶同住 2:与子女同住 3:子女异地 4:机构居住)",
    )
    main_supporter: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="主要赡养人(0:子女 1:配偶 2:社会供养)"
    )
    community_id: Mapped[str | None] = mapped_column(
        String(12), nullable=True, index=True, comment="所属社区ID"
    )
    service_status: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, index=True,
        comment="服务状态(0:待建档 1:在服务 2:暂停 3:终止)",
    )
    archive_date: Mapped[date | None] = mapped_column(Date, nullable=True, comment="建档日期")
    remark: Mapped[str | None] = mapped_column(Text, nullable=True, comment="备注")

    community: Mapped["CommunityModel | None"] = relationship(
        back_populates="elders",
        primaryjoin="foreign(ElderModel.community_id) == CommunityModel.community_id",
        uselist=False,
    )
    families: Mapped[list["FamilyModel"]] = relationship(
        back_populates="elder",
        primaryjoin="ElderModel.elder_id == foreign(FamilyModel.elder_id)",
    )
    address: Mapped["AddressModel | None"] = relationship(
        back_populates="elder",
        primaryjoin="ElderModel.elder_id == foreign(AddressModel.elder_id)",
        uselist=False,
    )
    assessments: Mapped[list["AssessmentModel"]] = relationship(
        back_populates="elder",
        primaryjoin="ElderModel.elder_id == foreign(AssessmentModel.elder_id)",
    )
