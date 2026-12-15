"""测试数据工厂 —— 按依赖顺序搭出「社区 → 老人 → 服务商 → 护理员 → 项目 → 规则 → 工单」这一条链。

为什么需要工厂
==============
服务层现在会校验引用完整性（ORM 没有外键，规则只能写在服务层），
一条工单要落库，它引用的老人、服务项目、服务商、护理员都得先存在。
如果每个测试各自拼这些入参，会有两处长期隐患：

1. **身份证号必须是合法 18 位。** 老人服务会验校验位，手写的
   ``310101194203080104`` 这类「看起来像」的号有一多半过不了校验，
   测试就会莫名其妙地挂在无关的断言上。``id_card()`` 按国标权重算校验位，
   并以第 17 位决定性别，保证 ``gender`` / ``birth_date`` 与号码自洽。
2. **上游字段每加一条业务规则，所有测试都要跟着改。** 规则（如服务商必须在营）
   集中在工厂里改一次，测试只表达自己关心的那一条。

工厂只调 ``Service.create``，不直接写 ORM —— 这样造出来的测试数据本身也
经过一层校验，测试依赖的数据不会是「库里能存、业务上不成立」的脏数据。
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.modules.eldercare.caregiver.schema import CaregiverCreateSchema
from app.modules.eldercare.caregiver.service import CaregiverService
from app.modules.eldercare.community.schema import CommunityCreateSchema
from app.modules.eldercare.community.service import CommunityService
from app.modules.eldercare.elder.schema import ElderCreateSchema
from app.modules.eldercare.elder.service import ElderService
from app.modules.eldercare.price_rule.schema import PriceRuleCreateSchema
from app.modules.eldercare.price_rule.service import PriceRuleService
from app.modules.eldercare.provider.schema import ProviderCreateSchema
from app.modules.eldercare.provider.service import ProviderService
from app.modules.eldercare.service_item.schema import ServiceItemCreateSchema
from app.modules.eldercare.service_item.service import ServiceItemService

#: GB 11643-1999 加权因子与校验码表
_WEIGHTS = (7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2)
_CHECK_CODES = "10X98765432"


def id_card(seq: int, *, birth: str = "19420308", area: str = "310101") -> str:
    """生成校验位正确、出生日期为 ``birth`` 的 18 位身份证号。

    ``seq`` 是顺序码（001—999），第 17 位的奇偶决定性别 —— 奇数为男。
    测试想指定性别时用 ``id_card_for_gender``。
    """
    if not 0 <= seq <= 999:
        raise ValueError("顺序码必须在 000—999 之间")
    body = f"{area}{birth}{seq:03d}"
    total = sum(int(c) * w for c, w in zip(body, _WEIGHTS, strict=True))
    return body + _CHECK_CODES[total % 11]


def id_card_for_gender(gender: str, seq: int, *, birth: str = "19420308") -> str:
    """在 ``seq`` 附近找一个第 17 位奇偶与 ``gender`` 相符的顺序码。"""
    want_odd = gender == "M"
    base = seq if (seq % 2 == 1) == want_odd else seq + 1
    return id_card(base, birth=birth)


def gender_of(card: str) -> str:
    return "M" if int(card[16]) % 2 == 1 else "F"


# ── 逐层工厂 ──────────────────────────────────────────────────────


async def make_community(
    db: AsyncSession, auth: AuthSchema, *, community_id: str = "3101010101", **kw
) -> CommunityCreateSchema:
    data = {
        "community_id": community_id,
        "community_name": "黄浦区第一社区",
        "street_code": "310101001",
        "grid_code": "G310101-0101",
        "elder_count": 0,
        "status": 0,
    }
    data.update(kw)
    payload = CommunityCreateSchema(**data)
    await CommunityService(auth, db).create(data=payload)
    return payload


async def make_elder(
    db: AsyncSession, auth: AuthSchema, *, elder_id: str = "310101000001", seq: int = 1, **kw
) -> ElderCreateSchema:
    """建一位老人。默认 1942-03-08 出生、女性、住 ``3101010101`` 社区。"""
    card = kw.pop("id_card", id_card(seq))
    data = {
        "elder_id": elder_id,
        "name": "张桂芬",
        "gender": gender_of(card),
        "birth_date": date(1942, 3, 8),
        "id_card": card,
        "phone": "13800001111",
        "ability_level": 1,
        "subsidy_type": 2,
        "living_arrange": 2,
        "main_supporter": 0,
        "community_id": "3101010101",
        "service_status": 1,
        "archive_date": date(2025, 12, 1),
    }
    data.update(kw)
    payload = ElderCreateSchema(**data)
    await ElderService(auth, db).create(data=payload)
    return payload


async def make_provider(
    db: AsyncSession, auth: AuthSchema, *, provider_id: str = "P00310001", **kw
) -> ProviderCreateSchema:
    data = {
        "provider_id": provider_id,
        "provider_name": "颐养居家服务社",
        "license_no": f"LIC-{provider_id}",
        "service_scope": "助餐、助浴、助洁",
        "contact_name": "李主任",
        "contact_phone": "02163000000",
        "address": "上海市黄浦区某路 1 号",
        "rating": Decimal("4.50"),
        "credit_score": 92,
        "status": 0,
    }
    data.update(kw)
    payload = ProviderCreateSchema(**data)
    await ProviderService(auth, db).create(data=payload)
    return payload


async def make_caregiver(
    db: AsyncSession, auth: AuthSchema, *, caregiver_id: str = "C003100001", **kw
) -> CaregiverCreateSchema:
    data = {
        "caregiver_id": caregiver_id,
        "provider_id": "P00310001",
        "name": "王秀英",
        "gender": "F",
        "phone": "13900002222",
        "cert_no": f"CERT-{caregiver_id}",
        "cert_level": 3,
        "skill_tags": "助浴,助洁",
        "work_status": 0,
    }
    data.update(kw)
    payload = CaregiverCreateSchema(**data)
    await CaregiverService(auth, db).create(data=payload)
    return payload


async def make_service_item(
    db: AsyncSession, auth: AuthSchema, *, item_id: str = "SI000001", **kw
) -> ServiceItemCreateSchema:
    data = {
        "item_id": item_id,
        "item_name": "上门助浴",
        "category": 2,
        "unit": "次",
        "duration": 60,
        "price": 1800,
        "subsidy_ratio": Decimal("0.60"),
        "status": 0,
    }
    data.update(kw)
    payload = ServiceItemCreateSchema(**data)
    await ServiceItemService(auth, db).create(data=payload)
    return payload


async def make_price_rule(
    db: AsyncSession, auth: AuthSchema, *, rule_version: str = "PR20251101", **kw
) -> PriceRuleCreateSchema:
    data = {
        "rule_version": rule_version,
        "item_id": "SI000001",
        "subsidy_type": 2,
        "price": 1800,
        "subsidy_ratio": Decimal("0.60"),
        "effective_date": date(2025, 11, 1),
        "expire_date": date(2025, 12, 31),
        "status": 0,
    }
    data.update(kw)
    payload = PriceRuleCreateSchema(**data)
    await PriceRuleService(auth, db).create(data=payload)
    return payload


async def make_order_graph(
    db: AsyncSession, auth: AuthSchema, *, with_rule: bool = True, subsidy_type: int = 2
) -> dict[str, str]:
    """一次搭齐工单依赖的全部上游行，返回各业务码便于测试引用。

    老人 ``subsidy_type`` 与规则的 ``subsidy_type`` 保持一致 —— 工单校验
    计费规则时会拿老人档案里的补贴类型去匹配规则行。
    """
    await make_community(db, auth)
    await make_elder(db, auth, subsidy_type=subsidy_type)
    await make_provider(db, auth)
    await make_caregiver(db, auth)
    await make_service_item(db, auth)
    if with_rule:
        await make_price_rule(db, auth, subsidy_type=subsidy_type)
    return {
        "community_id": "3101010101",
        "elder_id": "310101000001",
        "provider_id": "P00310001",
        "caregiver_id": "C003100001",
        "item_id": "SI000001",
        "rule_version": "PR20251101",
    }


def order_payload(*, order_id: str = "2026010100000001", status: int = 0, **kw) -> dict:
    """工单创建入参。金额三项默认自洽（1800 = 1080 + 720）。"""
    data = {
        "order_id": order_id,
        "elder_id": "310101000001",
        "item_id": "SI000001",
        "provider_id": None,
        "caregiver_id": None,
        "plan_time": datetime(2026, 1, 2, 9, 0),
        "status": status,
        "amount": 1800,
        "subsidy_amount": 1080,
        "self_amount": 720,
        "rule_version": "PR20251101",
        "source": 1,
        "creator": "调度员",
    }
    data.update(kw)
    return data
