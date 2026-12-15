"""Service 层业务规则测试 —— 21 张表手写规则逐条验证。

覆盖范围
========
本域的业务规则分三层落地：库层 CHECK 约束（``sql/01_schema.sql``）、
服务层钩子（各模块 ``service.py`` 的手写段）、MySQL 集成测试（不变量 V01—V38）。
这个文件只测**服务层**这一层，重点是三类规则：

1. **引用完整性**（``Reference`` + ``must_get``）：ORM 没有外键，SQLite 单测
   拿不到任何约束，跨表引用完全靠服务层。这里断言的正是「单测库里唯一
   能拦住悬空引用的那道关」。
2. **状态机与附属数据**：工单 0→1→2→3→4→5、投诉 0→1→2、巡检整改闭环。
   状态机错一次，轨迹、账单、结算会整条链跟着错，事后无法从数据里反推。
3. **跨表金额勾稽**：工单三列 → 账单三列 → 支付成功流水合计，以及补贴
   对工单补贴额。这是库层 CHECK 表达不了的部分。

写法约定
========
- 每条用例只表达「我关心哪条规则」，上游数据一律走 ``factories``；
- 断言异常用 ``pytest.raises(CustomException, match=...)``，match 取错误信息里
  最能定位问题的片段，避免「抛了异常就算过」的写法蒙混过关；
- 负向用例与正向用例成对出现：证明规则拦得住错误，也要证明它没有误伤。
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from factories import (
    id_card,
    id_card_for_gender,
    make_caregiver,
    make_community,
    make_elder,
    make_order_graph,
    make_price_rule,
    make_provider,
    make_service_item,
    order_payload,
)

from app.core.base_schema import AuthSchema
from app.core.exceptions import CustomException
from app.modules.eldercare.address.schema import AddressCreateSchema
from app.modules.eldercare.address.service import AddressService
from app.modules.eldercare.alert.schema import AlertCreateSchema, AlertUpdateSchema
from app.modules.eldercare.alert.service import AlertService
from app.modules.eldercare.assessment.schema import AssessmentCreateSchema, AssessmentUpdateSchema
from app.modules.eldercare.assessment.service import AssessmentService
from app.modules.eldercare.base.service import EldercareService
from app.modules.eldercare.bill.schema import BillCreateSchema, BillUpdateSchema
from app.modules.eldercare.bill.service import BillService
from app.modules.eldercare.caregiver.schema import CaregiverUpdateSchema
from app.modules.eldercare.caregiver.service import CaregiverService
from app.modules.eldercare.community.schema import CommunityUpdateSchema
from app.modules.eldercare.community.service import CommunityService
from app.modules.eldercare.complaint.schema import ComplaintCreateSchema, ComplaintUpdateSchema
from app.modules.eldercare.complaint.service import ComplaintService
from app.modules.eldercare.credit.schema import CreditCreateSchema, CreditUpdateSchema
from app.modules.eldercare.credit.service import CreditService
from app.modules.eldercare.device.schema import DeviceCreateSchema, DeviceUpdateSchema
from app.modules.eldercare.device.service import DeviceService
from app.modules.eldercare.deviceevt.schema import DeviceEventCreateSchema, DeviceEventUpdateSchema
from app.modules.eldercare.deviceevt.service import DeviceEventService
from app.modules.eldercare.elder.schema import ElderUpdateSchema
from app.modules.eldercare.elder.service import ElderService
from app.modules.eldercare.family.schema import FamilyCreateSchema, FamilyUpdateSchema
from app.modules.eldercare.family.service import FamilyService
from app.modules.eldercare.order.schema import OrderCreateSchema, OrderUpdateSchema
from app.modules.eldercare.order.service import OrderService
from app.modules.eldercare.order_log.schema import OrderLogCreateSchema, OrderLogUpdateSchema
from app.modules.eldercare.order_log.service import OrderLogService
from app.modules.eldercare.payment.schema import PaymentCreateSchema, PaymentUpdateSchema
from app.modules.eldercare.payment.service import PaymentService
from app.modules.eldercare.price_rule.schema import PriceRuleUpdateSchema
from app.modules.eldercare.price_rule.service import PriceRuleService
from app.modules.eldercare.provider.schema import ProviderUpdateSchema
from app.modules.eldercare.provider.service import ProviderService
from app.modules.eldercare.service_item.schema import ServiceItemUpdateSchema
from app.modules.eldercare.service_item.service import ServiceItemService
from app.modules.eldercare.subsidy.schema import SubsidyCreateSchema, SubsidyUpdateSchema
from app.modules.eldercare.subsidy.service import SubsidyService
from app.modules.eldercare.supervision.schema import SupervisionCreateSchema, SupervisionUpdateSchema
from app.modules.eldercare.supervision.service import SupervisionService
from app.modules.eldercare.visit.schema import VisitCreateSchema, VisitUpdateSchema
from app.modules.eldercare.visit.service import VisitService

PLAN = datetime(2026, 1, 2, 9, 0)
START = PLAN + timedelta(minutes=5)
END = START + timedelta(minutes=60)
#: 轨迹的事件时间必须晚于工单的 ``created_time``（即「测试跑起来的这一刻」），
#: 所以不能用固定的 ``PLAN``；同时统一用 aware 时间，避免与库里 naive 值比较报错。
EVENT = datetime.now(UTC) + timedelta(minutes=5)


def _order_args(ids: dict[str, str]) -> dict[str, str]:
    """从依赖图里挑出「建单入参」需要的业务码。

    服务商/护理员**不**随建单带入：新工单是「待派(0)」，这两列应为空，
    由派单（status=1）时再填。把 ``ids`` 整个铺进建单入参会让每条工单一出库
    就已经带着派单信息，状态机「派单必须先选人」的规则也就测不到了。
    """
    return {k: ids[k] for k in ("elder_id", "item_id", "rule_version")}


async def _make_order(db, auth: AuthSchema, *, status: int = 0, **kw):
    """建一条待派工单并返回它。依赖图（含计费规则）由 ``make_order_graph`` 一次建好。"""
    ids = await make_order_graph(db, auth)
    service = OrderService(auth, db)
    result = await service.create(
        data=OrderCreateSchema(**order_payload(status=status, **_order_args(ids), **kw))
    )
    return service, result, ids


# ══════════════════════════════════════════════════════════════════
# 一、基类通用能力
# ══════════════════════════════════════════════════════════════════


def test_reference_defaults_to_required() -> None:
    """``Reference`` 默认必填 —— 漏写 ``required=False`` 应当「过严」而非「漏检」。"""
    from app.modules.eldercare.base.service import Reference

    ref = Reference("elder_id", object, "老人")
    assert ref.required is True
    assert ref.label == "老人"


class TestAmountReconciliation:
    """``check_amount`` 的三种行为：勾稽失败、负数、缺项跳过。"""

    def test_balanced_passes(self) -> None:
        EldercareService.check_amount(1800, 1080, 720, label="工单金额")

    def test_mismatch_reports_all_terms(self) -> None:
        with pytest.raises(CustomException, match=r"工单金额不勾稽：1800 ≠ 1000 \+ 700"):
            EldercareService.check_amount(1800, 1000, 700, label="工单金额")

    def test_negative_rejected(self) -> None:
        with pytest.raises(CustomException, match="不能为负数"):
            EldercareService.check_amount(1800, 1080, -720)

    def test_partial_terms_skip_sum_check(self) -> None:
        """只提交总额时无法勾稽，但负数仍要拦 —— 更新场景的常见形态。"""
        EldercareService.check_amount(1800, None, None)
        with pytest.raises(CustomException, match="不能为负数"):
            EldercareService.check_amount(-1, None, None)


class TestSubmittedAndMerged:
    """``submitted`` / ``merged`` 的 PATCH 语义 —— 状态机判断的前提。"""

    def test_submitted_keeps_explicit_none(self) -> None:
        """显式传 ``None`` 算「提交了清空」，不能被当成「没提交」。"""
        data = OrderUpdateSchema(status=3, start_time=None)
        assert EldercareService.submitted(data) == {"status": 3, "start_time": None}

    def test_merged_prefers_submitted(self) -> None:
        class Row:
            status = 1
            provider_id = "P1"

        row = EldercareService.merged(Row(), {"status": 2}, ("status", "provider_id"))
        assert row == {"status": 2, "provider_id": "P1"}


class TestBaseServiceHelpers:
    """基类的三处「不写库也不报错」分支 —— 走错就会静默漏检或误伤。"""

    async def test_keyword_without_searchable_columns_hits_nothing(
        self, db, auth: AuthSchema
    ) -> None:
        """声明的检索列在模型上都不存在时，命中集合为空而不是拼出非法 SQL。"""
        await make_community(db, auth)
        service = CommunityService(auth, db)
        service.search_columns = ("该列不存在",)
        assert await service._keyword_ids("黄浦") == set()

    async def test_ensure_code_unique_skips_id_code_field(
        self, db, auth: AuthSchema
    ) -> None:
        """``code_field`` 为 ``id`` 的表没有对外业务码，查重应直接放行。"""
        service = PaymentService(auth, db)
        assert await service.ensure_code_unique("任意值") is None

    async def test_required_reference_cannot_be_cleared(
        self, db, auth: AuthSchema
    ) -> None:
        """显式把必填引用置空要报「不能为空」，而不是留给库层报约束名。"""
        service, order, ids = await _make_order(db, auth)
        with pytest.raises(CustomException, match="老人不能为空"):
            await service.update(id=order.id, data=OrderUpdateSchema(elder_id=None))

    async def test_set_fields_bulk_updates(self, db, auth: AuthSchema) -> None:
        """``set_fields`` 是批量改状态的入口，空 ids 报错、非空则整批落库。"""
        await make_community(db, auth)
        service = CommunityService(auth, db)
        row = await service.detail_by_code("3101010101")
        with pytest.raises(CustomException, match="请选择要修改的数据"):
            await service.set_fields([], community_name="改名社区")

        await service.set_fields([row.id], community_name="改名社区")
        assert (await service.detail_by_code("3101010101")).community_name == "改名社区"


# ══════════════════════════════════════════════════════════════════
# 二、引用完整性
# ══════════════════════════════════════════════════════════════════


class TestReferenceIntegrity:
    async def test_missing_required_reference_is_rejected(self, db, auth: AuthSchema) -> None:
        """SQLite 没有外键，「社区不存在」只能由服务层拦住。"""
        service = ElderService(auth, db)
        with pytest.raises(CustomException, match="社区不存在"):
            await service.create(data=_elder_in(community_id="不存在的社区"))

    async def test_soft_deleted_reference_counts_as_missing(self, db, auth: AuthSchema) -> None:
        """软删除的社区视同不存在 —— 已撤并的社区不能继续给老人建档。"""
        await make_community(db, auth)
        community = await CommunityService(auth, db).detail_by_code("3101010101")
        await CommunityService(auth, db).delete(ids=[community.id])
        with pytest.raises(CustomException, match="社区不存在"):
            await ElderService(auth, db).create(data=_elder_in(community_id="3101010101"))

    async def test_optional_reference_may_be_null(self, db, auth: AuthSchema) -> None:
        """可选引用（无社区的待建档老人）允许为空，但一旦有值就必须存在。"""
        service = ElderService(auth, db)
        await service.create(data=_elder_in(community_id=None))
        with pytest.raises(CustomException, match="社区不存在"):
            await service.create(
                data=_elder_in(community_id="3101019999", elder_id="310101000009", seq=9)
            )


def _elder_in(*, community_id: str | None, elder_id: str = "310101000001", seq: int = 1):
    """构造老人入参；身份证号由 ``seq`` 派生，避免撞唯一键。"""
    from app.modules.eldercare.elder.schema import ElderCreateSchema

    return ElderCreateSchema(
        elder_id=elder_id,
        name="张桂芬",
        gender="M" if seq % 2 else "F",
        birth_date="1942-03-08",
        id_card=id_card_for_gender("M" if seq % 2 else "F", seq),
        phone="13800001111",
        ability_level=1,
        subsidy_type=2,
        living_arrange=2,
        main_supporter=0,
        community_id=community_id,
        service_status=1,
        archive_date="2025-12-01",
    )


# ══════════════════════════════════════════════════════════════════
# 三、社区 / 老人
# ══════════════════════════════════════════════════════════════════


class TestCommunity:
    async def test_street_code_must_be_nine_digits(self, db, auth: AuthSchema) -> None:
        with pytest.raises(CustomException, match="应为 9 位数字"):
            await make_community(db, auth, street_code="3101010")

    async def test_lnglat_must_be_in_shanghai(self, db, auth: AuthSchema) -> None:
        """经纬度只有同时给出才校验；只给经度不构成一次完整定位。"""
        with pytest.raises(CustomException, match="不在上海市域范围内"):
            await make_community(db, auth, lng=116.40, lat=39.90)

    async def test_negative_elder_count_rejected(self, db, auth: AuthSchema) -> None:
        with pytest.raises(CustomException, match="不能为负数"):
            await make_community(db, auth, elder_count=-1)

    async def test_new_community_must_start_at_zero(self, db, auth: AuthSchema) -> None:
        """新建社区不可能已经有人：非零的冗余统计就是给看板埋假数。

        更新路径要求 ``elder_count`` 等于 ``t_elder`` 实际行数，创建路径却什么
        都不查，等于留了个「先建社区写 999 人、之后再也改不回来」的后门。
        """
        with pytest.raises(CustomException, match="在册老人数应为 0"):
            await make_community(db, auth, elder_count=999)

    async def test_elder_count_must_match_archive(self, db, auth: AuthSchema) -> None:
        """冗余统计写入时必须与 ``t_elder`` 实际行数一致。"""
        await make_community(db, auth)
        await make_elder(db, auth)
        service = CommunityService(auth, db)
        row = await service.detail_by_code("3101010101")

        updated = await service.update(id=row.id, data=CommunityUpdateSchema(elder_count=1))
        assert updated.elder_count == 1

        with pytest.raises(CustomException, match="与档案实际 1 不符"):
            await service.update(id=row.id, data=CommunityUpdateSchema(elder_count=7))

    async def test_recount_elders_excludes_deleted(self, db, auth: AuthSchema) -> None:
        await make_community(db, auth)
        await make_elder(db, auth)
        service = CommunityService(auth, db)
        assert await service.recount_elders("3101010101") == 1

        row = await service.detail_by_code("3101010101")
        elder = await ElderService(auth, db).detail_by_code("310101000001")
        await ElderService(auth, db).delete(ids=[elder.id])
        assert await service.recount_elders("3101010101") == 0
        assert row.elder_count == 0

    async def test_grid_code_must_not_be_empty(self, db, auth: AuthSchema) -> None:
        with pytest.raises(CustomException, match="网格编号不能为空"):
            await make_community(db, auth, grid_code="")

    async def test_lat_out_of_range_with_valid_lng(self, db, auth: AuthSchema) -> None:
        """经度合法时仍要单独校验纬度 —— 两个坐标的报错不能合并成一个。"""
        with pytest.raises(CustomException, match="纬度 39.9 不在上海市域范围内"):
            await make_community(db, auth, lng=121.47, lat=39.9)


class TestElder:
    async def test_id_card_check_digit(self, db, auth: AuthSchema) -> None:
        """校验位写错的号码必须被拒绝，并提示正确校验位。"""
        bad = id_card(1)[:-1] + ("0" if id_card(1)[-1] != "0" else "1")
        with pytest.raises(CustomException, match="校验位错误"):
            await ElderService(auth, db).create(data=_elder_in(community_id=None).model_copy(
                update={"id_card": bad}
            ))

    @pytest.mark.parametrize("card", ["12345", "31010119420308001", "31010119420308001X1"])
    async def test_id_card_must_be_18_digits(self, db, auth: AuthSchema, card: str) -> None:
        with pytest.raises(CustomException, match="必须为 18 位"):
            await ElderService(auth, db).create(
                data=_elder_in(community_id=None).model_copy(update={"id_card": card})
            )

    async def test_gender_must_match_id_card(self, db, auth: AuthSchema) -> None:
        card = id_card_for_gender("F", 1)
        with pytest.raises(CustomException, match="性别与身份证不符"):
            await ElderService(auth, db).create(
                data=_elder_in(community_id=None).model_copy(
                    update={"id_card": card, "gender": "M"}
                )
            )

    async def test_birth_date_must_match_id_card(self, db, auth: AuthSchema) -> None:
        from datetime import date

        card = id_card(1)  # 1942-03-08
        with pytest.raises(CustomException, match="出生日期与身份证不符"):
            await ElderService(auth, db).create(
                data=_elder_in(community_id=None).model_copy(
                    update={"id_card": card, "gender": "M", "birth_date": date(1942, 3, 9)}
                )
            )

    async def test_id_card_is_uppercased_and_unique(self, db, auth: AuthSchema) -> None:
        service = ElderService(auth, db)
        created = await service.create(
            data=_elder_in(community_id=None).model_copy(
                update={"id_card": id_card(1).lower()}
            )
        )
        assert created.id_card == id_card(1).upper()

        with pytest.raises(CustomException, match="身份证号已存在"):
            await service.create(
                data=_elder_in(community_id=None, elder_id="310101000002", seq=2).model_copy(
                    update={"id_card": id_card(1), "gender": "M"}
                )
            )

    async def test_id_card_with_x_check_digit_is_uppercased(self, db, auth: AuthSchema) -> None:
        """校验位为 X 的小写输入要落库成大写 —— 校验码只有大写形态。"""
        card = id_card(18)  # 校验位为 X，第 17 位偶数 → 女
        assert card.endswith("X")
        created = await ElderService(auth, db).create(
            data=_elder_in(community_id=None, seq=18).model_copy(
                update={"id_card": card.lower()}
            )
        )
        assert created.id_card == card

    async def test_update_gender_must_stay_consistent(self, db, auth: AuthSchema) -> None:
        """只改性别也要跟身份证第 17 位自洽 —— 部分更新下的常见漏网之鱼。"""
        await make_community(db, auth)
        await make_elder(db, auth, seq=1)  # 奇数顺序码 → 男
        service = ElderService(auth, db)
        row = await service.detail_by_code("310101000001")
        with pytest.raises(CustomException, match="性别与身份证不符"):
            await service.update(id=row.id, data=ElderUpdateSchema(gender="F"))

    async def test_update_id_card_accepts_valid_change(self, db, auth: AuthSchema) -> None:
        """换一张合法身份证要能落库，并把号码统一成大写。"""
        await make_community(db, auth)
        await make_elder(db, auth, seq=1)
        service = ElderService(auth, db)
        row = await service.detail_by_code("310101000001")
        updated = await service.update(
            id=row.id, data=ElderUpdateSchema(id_card=id_card(3).lower())
        )
        assert updated.id_card == id_card(3)

    async def test_update_id_card_with_mismatched_gender_rejected(self, db, auth: AuthSchema) -> None:
        """同一次提交里「换身份证 + 改性别」，两个新值必须互相对得上。

        create 会校验这种组合，update 若只看「有没有改身份证」而不拿新的性别/
        生日去比，就等于更新路径放行了一份 create 会拒绝的数据。
        """
        await make_community(db, auth)
        await make_elder(db, auth, seq=1)  # 奇数顺序码 → 男
        service = ElderService(auth, db)
        row = await service.detail_by_code("310101000001")
        female_card = id_card_for_gender("F", 3)
        with pytest.raises(CustomException, match="性别与身份证不符"):
            await service.update(
                id=row.id, data=ElderUpdateSchema(id_card=female_card, gender="M")
            )

    async def test_update_id_card_with_matching_gender_passes(self, db, auth: AuthSchema) -> None:
        """同一次提交里换成「女号 + 女」应当放行 —— 上一条的反向对照。"""
        await make_community(db, auth)
        await make_elder(db, auth, seq=1)
        service = ElderService(auth, db)
        row = await service.detail_by_code("310101000001")
        female_card = id_card_for_gender("F", 3)
        updated = await service.update(
            id=row.id, data=ElderUpdateSchema(id_card=female_card, gender="F")
        )
        assert updated.gender == "F"

    async def test_update_id_card_must_stay_unique(self, db, auth: AuthSchema) -> None:
        """更新到别人占用的身份证号要拦下；``exclude_id`` 保证自身不误伤。"""
        await make_community(db, auth)
        await make_elder(db, auth, seq=1)
        await make_elder(db, auth, elder_id="310101000002", seq=3)
        service = ElderService(auth, db)
        row = await service.detail_by_code("310101000001")

        # 提交自己当前的号码应当放行（exclude_id 生效）
        same = await service.update(id=row.id, data=ElderUpdateSchema(id_card=id_card(1)))
        assert same.id_card == id_card(1)

        with pytest.raises(CustomException, match="身份证号已存在"):
            await service.update(id=row.id, data=ElderUpdateSchema(id_card=id_card(3)))

    async def test_id_card_with_impossible_birth_date(self, db, auth: AuthSchema) -> None:
        """校验位正确但日期是 13 月的号码 —— 格式检查之外的日历检查。"""
        bogus = id_card(1, birth="19421301")
        with pytest.raises(CustomException, match="19421301 不是合法日期"):
            await ElderService(auth, db).create(
                data=_elder_in(community_id=None).model_copy(update={"id_card": bogus})
            )


# ══════════════════════════════════════════════════════════════════
# 四、家属 / 住址
# ══════════════════════════════════════════════════════════════════


class TestFamily:
    def _payload(self, **kw) -> FamilyCreateSchema:
        data = {
            "elder_id": "310101000001",
            "name": "张小明",
            "relation": 0,
            "phone": "13800003333",
            "is_guardian": 0,
            "is_emergency": 1,
            "address": "同住",
        }
        data.update(kw)
        return FamilyCreateSchema(**data)

    async def test_phone_format(self, db, auth: AuthSchema) -> None:
        await make_community(db, auth)
        await make_elder(db, auth)
        with pytest.raises(CustomException, match="格式不正确"):
            await FamilyService(auth, db).create(data=self._payload(phone="abc"))

    async def test_single_guardian(self, db, auth: AuthSchema) -> None:
        await make_community(db, auth)
        await make_elder(db, auth)
        service = FamilyService(auth, db)
        await service.create(data=self._payload(is_guardian=1))
        with pytest.raises(CustomException, match="已有监护人"):
            await service.create(data=self._payload(name="张小红", phone="13800004444", is_guardian=1))

    async def test_emergency_contacts_may_be_many(self, db, auth: AuthSchema) -> None:
        """紧急联系人可以多位 —— 只限制监护人，不能把这条规则写宽了。"""
        await make_community(db, auth)
        await make_elder(db, auth)
        service = FamilyService(auth, db)
        await service.create(data=self._payload())
        await service.create(data=self._payload(name="张小红", phone="13800004444"))

    async def test_update_guardian_unique_across_elder_change(self, db, auth: AuthSchema) -> None:
        """把家属改挂到已有监护人的老人名下，也要按搬家后的老人判重。

        只按旧老人判重的话，「先建一个普通家属，再 PATCH 成监护人」能造出
        两位监护人 —— 而这正是危急时刻系统不知道该通知谁的那种数据。
        """
        await make_community(db, auth)
        await make_elder(db, auth)
        await make_elder(db, auth, elder_id="310101000002", seq=2)
        service = FamilyService(auth, db)
        await service.create(data=self._payload(is_guardian=1))  # 老人 1 的监护人
        other = await service.create(
            data=self._payload(elder_id="310101000002", name="张小红", phone="13800004444")
        )
        with pytest.raises(CustomException, match="已有监护人"):
            await service.update(
                id=other.id,
                data=FamilyUpdateSchema(elder_id="310101000001", is_guardian=1),
            )

    async def test_update_same_guardian_row_allowed(self, db, auth: AuthSchema) -> None:
        """给自己这行重提同样的字段不算冲突 —— ``exclude_id`` 的正向对照。"""
        await make_community(db, auth)
        await make_elder(db, auth)
        service = FamilyService(auth, db)
        created = await service.create(data=self._payload(is_guardian=1))
        same = await service.update(
            id=created.id, data=FamilyUpdateSchema(is_guardian=1, phone="13800003333")
        )
        assert same.is_guardian == 1


class TestAddress:
    def _payload(self, **kw) -> AddressCreateSchema:
        data = {
            "address_id": "ADDR0000000001",
            "elder_id": "310101000001",
            "community_id": "3101010101",
            "grid_code": "G310101-0101-01",
            "building": "3 号楼",
            "unit_no": "1",
            "room_no": "502",
            "lng": 121.47,
            "lat": 31.23,
        }
        data.update(kw)
        return AddressCreateSchema(**data)

    async def test_one_address_per_elder(self, db, auth: AuthSchema) -> None:
        await make_community(db, auth)
        await make_elder(db, auth)
        service = AddressService(auth, db)
        await service.create(data=self._payload())
        with pytest.raises(CustomException, match="一人一址"):
            await service.create(data=self._payload(address_id="ADDR0000000002"))

    async def test_grid_must_belong_to_community(self, db, auth: AuthSchema) -> None:
        await make_community(db, auth)
        await make_elder(db, auth)
        with pytest.raises(CustomException, match="不属于社区"):
            await AddressService(auth, db).create(
                data=self._payload(grid_code="G310199-9999-99")
            )

    async def test_lnglat_bounds(self, db, auth: AuthSchema) -> None:
        await make_community(db, auth)
        await make_elder(db, auth)
        with pytest.raises(CustomException, match="不在上海市域范围内"):
            await AddressService(auth, db).create(data=self._payload(lat=39.9))


# ══════════════════════════════════════════════════════════════════
# 五、能力评估
# ══════════════════════════════════════════════════════════════════


class TestAssessment:
    def _payload(self, **kw) -> AssessmentCreateSchema:
        data = {
            "assess_id": "AS20260100001",
            "elder_id": "310101000001",
            "assess_date": "2026-01-01",
            "next_date": "2027-01-01",
            "adl_score": 65,
            "iadl_score": 60,
            "level": 1,
            "assessor": "周评估员",
            "assess_org": "区评估中心",
            "status": 3,
        }
        data.update(kw)
        return AssessmentCreateSchema(**data)

    @pytest.mark.parametrize(("adl", "level"), [(29, 3), (30, 2), (49, 2), (50, 1), (69, 1), (70, 0)])
    def test_expected_level_bands(self, adl: int, level: int) -> None:
        """分档边界是 30/50/70，左闭右开 —— 与种子数据同一口径。"""
        assert AssessmentService.expected_level(adl) == level

    async def test_level_must_match_adl_score(self, db, auth: AuthSchema) -> None:
        await make_community(db, auth)
        await make_elder(db, auth)
        with pytest.raises(CustomException, match="与 ADL 分数 65 不符"):
            await AssessmentService(auth, db).create(data=self._payload(level=2))

    async def test_scores_must_be_in_range(self, db, auth: AuthSchema) -> None:
        await make_community(db, auth)
        await make_elder(db, auth)
        with pytest.raises(CustomException, match="超出 0—100"):
            await AssessmentService(auth, db).create(data=self._payload(adl_score=120))

    async def test_next_date_after_assess_date(self, db, auth: AuthSchema) -> None:
        await make_community(db, auth)
        await make_elder(db, auth)
        with pytest.raises(CustomException, match="必须晚于评估日期"):
            await AssessmentService(auth, db).create(data=self._payload(next_date="2026-01-01"))

    async def test_confirmed_assessment_writes_back_level(self, db, auth: AuthSchema) -> None:
        """已确认的评估把等级写回老人档案 —— 决定服务包与补贴档位。"""
        await make_community(db, auth)
        await make_elder(db, auth, ability_level=0)
        await AssessmentService(auth, db).create(data=self._payload(level=1))

        elder = await ElderService(auth, db).detail_by_code("310101000001")
        assert elder.ability_level == 1

    async def test_draft_assessment_does_not_write_back(self, db, auth: AuthSchema) -> None:
        """草稿没有行政效力，不能改档案。"""
        await make_community(db, auth)
        await make_elder(db, auth, ability_level=0)
        await AssessmentService(auth, db).create(data=self._payload(status=0))

        elder = await ElderService(auth, db).detail_by_code("310101000001")
        assert elder.ability_level == 0

    async def test_update_to_confirmed_also_writes_back(self, db, auth: AuthSchema) -> None:
        await make_community(db, auth)
        await make_elder(db, auth, ability_level=0)
        service = AssessmentService(auth, db)
        created = await service.create(data=self._payload(status=2))
        await service.update(id=created.id, data=AssessmentUpdateSchema(status=3))
        elder = await ElderService(auth, db).detail_by_code("310101000001")
        assert elder.ability_level == 1

    async def test_older_confirmed_assessment_does_not_roll_back(self, db, auth: AuthSchema) -> None:
        """修正一份旧评估不能把老人等级覆盖回旧结论。

        「已确认」不等于「最新」：复核时改个错别字也会走回写路径，若无条件
        回写，最近一次评估的结论就被早年那份盖回去了。
        """
        await make_community(db, auth)
        await make_elder(db, auth, ability_level=0)
        service = AssessmentService(auth, db)
        old = await service.create(data=self._payload(adl_score=65, level=1))
        await service.create(data=self._payload(
            assess_id="AS20270100001", assess_date="2027-01-01", next_date="2028-01-01",
            adl_score=45, level=2,
        ))
        elder = await ElderService(auth, db).detail_by_code("310101000001")
        assert elder.ability_level == 2

        # 回头改早年那份的备注：等级不变，但会重新触发回写
        await service.update(id=old.id, data=AssessmentUpdateSchema(assessor="复核员"))
        elder = await ElderService(auth, db).detail_by_code("310101000001")
        assert elder.ability_level == 2, "旧评估不能覆盖更新一次评估的结论"

    async def test_newer_confirmed_assessment_still_writes_back(self, db, auth: AuthSchema) -> None:
        """最新一份确认后仍要回写 —— 上一条不能把正常回写一起关掉。"""
        await make_community(db, auth)
        await make_elder(db, auth, ability_level=0)
        service = AssessmentService(auth, db)
        await service.create(data=self._payload(adl_score=65, level=1))
        await service.create(data=self._payload(
            assess_id="AS20270100001", assess_date="2027-01-01", next_date="2028-01-01",
            adl_score=25, level=3,
        ))
        elder = await ElderService(auth, db).detail_by_code("310101000001")
        assert elder.ability_level == 3


# ══════════════════════════════════════════════════════════════════
# 六、设备与设备事件
# ══════════════════════════════════════════════════════════════════


class TestDevice:
    def _payload(self, **kw) -> DeviceCreateSchema:
        data = {
            "device_id": "DEV000000001",
            "elder_id": "310101000001",
            "device_type": 1,
            "device_sn": "SN-0001",
            "vendor": "某厂商",
            "install_date": "2026-01-01",
            "online_status": 1,
            "battery": 90,
            "status": 0,
        }
        data.update(kw)
        return DeviceCreateSchema(**data)

    async def test_battery_range(self, db, auth: AuthSchema) -> None:
        await make_community(db, auth)
        await make_elder(db, auth)
        with pytest.raises(CustomException, match="超出 0—100"):
            await DeviceService(auth, db).create(data=self._payload(battery=101))

    async def test_device_sn_unique(self, db, auth: AuthSchema) -> None:
        await make_community(db, auth)
        await make_elder(db, auth)
        service = DeviceService(auth, db)
        await service.create(data=self._payload())
        with pytest.raises(CustomException, match="序列号 SN-0001 已存在"):
            await service.create(data=self._payload(device_id="DEV000000002"))

    async def test_bind_requires_serving_elder(self, db, auth: AuthSchema) -> None:
        await make_community(db, auth)
        await make_elder(db, auth, service_status=0)  # 待建档
        with pytest.raises(CustomException, match="只有「在服务/暂停」可以绑定设备"):
            await DeviceService(auth, db).create(data=self._payload())

    async def test_single_device_per_type(self, db, auth: AuthSchema) -> None:
        await make_community(db, auth)
        await make_elder(db, auth)
        service = DeviceService(auth, db)
        await service.create(data=self._payload())
        with pytest.raises(CustomException, match="已有同类设备"):
            await service.create(data=self._payload(device_id="DEV000000002", device_sn="SN-0002"))

    async def test_different_types_allowed(self, db, auth: AuthSchema) -> None:
        """不同类型各一台是允许的（SOS + 跌倒 + 门磁）。"""
        await make_community(db, auth)
        await make_elder(db, auth)
        service = DeviceService(auth, db)
        await service.create(data=self._payload())
        await service.create(
            data=self._payload(device_id="DEV000000002", device_sn="SN-0002", device_type=2)
        )

    async def test_scrapped_device_cannot_stay_bound(self, db, auth: AuthSchema) -> None:
        await make_community(db, auth)
        await make_elder(db, auth)
        service = DeviceService(auth, db)
        created = await service.create(data=self._payload())
        with pytest.raises(CustomException, match="已报废的设备不能继续绑定老人"):
            await service.update(id=created.id, data=DeviceUpdateSchema(status=2))

    async def test_scrapped_device_cannot_be_created_bound(self, db, auth: AuthSchema) -> None:
        """「报废设备不得绑定老人」在创建路径上同样成立。

        更新路径拦着、创建路径放过，等于允许直接造一台「已报废却属于某位老人」
        的设备：之后的预警照样能挂上去、事件照样能写进来。
        """
        await make_community(db, auth)
        await make_elder(db, auth)
        with pytest.raises(CustomException, match="已报废的设备不能继续绑定老人"):
            await DeviceService(auth, db).create(data=self._payload(status=2))

    async def test_scrapped_device_may_be_created_unbound(self, db, auth: AuthSchema) -> None:
        """补录库存中的报废设备（不绑老人）是正常业务，不能被上一条误伤。"""
        await make_community(db, auth)
        await make_elder(db, auth)
        created = await DeviceService(auth, db).create(
            data=self._payload(elder_id=None, status=2)
        )
        assert created.status == 2
        assert created.elder_id is None

    async def test_update_to_used_serial_rejected(self, db, auth: AuthSchema) -> None:
        """更新把序列号改成别人已占用的那个要拦下。"""
        await make_community(db, auth)
        await make_elder(db, auth)
        service = DeviceService(auth, db)
        await service.create(data=self._payload())  # SN-0001
        second = await service.create(
            data=self._payload(device_id="DEV000000002", device_sn="SN-0002", device_type=2)
        )
        with pytest.raises(CustomException, match="设备序列号 SN-0001 已存在"):
            await service.update(id=second.id, data=DeviceUpdateSchema(device_sn="SN-0001"))

    async def test_update_own_serial_allowed(self, db, auth: AuthSchema) -> None:
        """提交自己当前的序列号不算冲突 —— ``exclude_id`` 的正向对照。"""
        await make_community(db, auth)
        await make_elder(db, auth)
        service = DeviceService(auth, db)
        created = await service.create(data=self._payload())
        same = await service.update(id=created.id, data=DeviceUpdateSchema(device_sn="SN-0001"))
        assert same.device_sn == "SN-0001"

    async def test_rebind_into_same_type_conflict(self, db, auth: AuthSchema) -> None:
        """把设备改绑到已挂同类设备的老人 —— 走 ``exclude_id`` 后的冲突分支。"""
        await make_community(db, auth)
        await make_elder(db, auth)
        await make_elder(db, auth, elder_id="310101000002", seq=2)
        service = DeviceService(auth, db)
        first = await service.create(data=self._payload())  # 老人 1 + 类型 1
        second = await service.create(
            data=self._payload(
                device_id="DEV000000002", device_sn="SN-0002",
                elder_id="310101000002", device_type=1,
            )
        )
        with pytest.raises(CustomException, match="老人 310101000001 已有同类设备"):
            await service.update(id=second.id, data=DeviceUpdateSchema(elder_id="310101000001"))
        assert first.elder_id == "310101000001"

    async def test_unbound_device_skips_same_type_check(self, db, auth: AuthSchema) -> None:
        """未绑定老人的设备没有类型冲突可言 —— ``device_type`` 缺失时提前返回。"""
        await make_community(db, auth)
        await make_elder(db, auth)
        service = DeviceService(auth, db)
        await service.create(data=self._payload())  # 老人 1 + 类型 1
        free = await service.create(
            data=self._payload(device_id="DEV000000002", device_sn="SN-0002", elder_id=None)
        )
        # 只改状态（不带 elder_id/device_type）不触发同类型检查，也不误报
        updated = await service.update(id=free.id, data=DeviceUpdateSchema(status=1))
        assert updated.status == 1
        assert updated.elder_id is None

    async def test_missing_device_type_skips_single_device_check(self, db, auth: AuthSchema) -> None:
        """``device_type`` 为空时「同类型一台」无从判断，校验应直接放行。

        正常建出来的设备总有类型（列非空），这里直接打校验方法本身，
        而不是硬造一条类型为空的设备再指望它写得进库。
        """
        await make_community(db, auth)
        await make_elder(db, auth)
        service = DeviceService(auth, db)
        await service.create(data=self._payload())  # 老人 1 + 类型 1
        # 若走完整类型校验，这行会因「已有同类设备」报错；类型为空时应静默返回
        assert await service._check_single_device("310101000001", None) is None


class TestDeviceEvent:
    async def test_payload_must_be_object(self, db, auth: AuthSchema) -> None:
        """服务层兜底：报文被上游拼成数组时必须拦下。

        ``DeviceEventCreateSchema`` 声明 ``payload: dict``，正常情况下 pydantic
        就会拒绝列表，这一层检查跑不到。但设备网关的报文经常先经 JSON 解码
        再透传，绕过 schema 直接进 service 的路径（批处理脚本、内部调用）也会
        存在，所以用 ``model_construct`` 构造一个「已经过校验形状、内容却不对」
        的入参，验证服务层自己那道关仍然有效。
        """
        await make_community(db, auth)
        await make_elder(db, auth)
        await DeviceService(auth, db).create(data=DeviceCreateSchema(
            device_id="DEV000000001", elder_id="310101000001", device_type=1,
            device_sn="SN-0001", online_status=1, battery=90, status=0,
        ))
        bad = DeviceEventCreateSchema.model_construct(
            device_id="DEV000000001", event_time=PLAN, event_type=1, payload=["x"]
        )
        with pytest.raises(CustomException, match="必须是 JSON 对象"):
            await DeviceEventService(auth, db).create(data=bad)

    async def test_fall_event_requires_payload(self, db, auth: AuthSchema) -> None:
        await make_community(db, auth)
        await make_elder(db, auth)
        await DeviceService(auth, db).create(data=DeviceCreateSchema(
            device_id="DEV000000001", elder_id="310101000001", device_type=1,
            device_sn="SN-0001", online_status=1, battery=90, status=0,
        ))
        with pytest.raises(CustomException, match="跌倒事件必须带报文"):
            await DeviceEventService(auth, db).create(data=DeviceEventCreateSchema(
                device_id="DEV000000001", event_time=PLAN, event_type=3,
            ))

    async def test_scrapped_device_rejects_events(self, db, auth: AuthSchema) -> None:
        await make_community(db, auth)
        await make_elder(db, auth)
        await DeviceService(auth, db).create(data=DeviceCreateSchema(
            device_id="DEV000000001", device_type=1, device_sn="SN-0001",
            online_status=0, battery=0, status=2,
        ))
        with pytest.raises(CustomException, match="已报废，不再接收事件"):
            await DeviceEventService(auth, db).create(data=DeviceEventCreateSchema(
                device_id="DEV000000001", event_time=PLAN, event_type=1,
            ))

    async def test_update_cannot_strip_fall_payload(self, db, auth: AuthSchema) -> None:
        """把跌倒事件的报文清空要拦 —— 事后复核就靠这份现场数据。"""
        await make_community(db, auth)
        await make_elder(db, auth)
        await DeviceService(auth, db).create(data=DeviceCreateSchema(
            device_id="DEV000000001", elder_id="310101000001", device_type=1,
            device_sn="SN-0001", online_status=1, battery=90, status=0,
        ))
        service = DeviceEventService(auth, db)
        created = await service.create(data=DeviceEventCreateSchema(
            device_id="DEV000000001", event_time=PLAN, event_type=3,
            payload={"acceleration": 2.4},
        ))
        with pytest.raises(CustomException, match="跌倒事件必须带报文"):
            await service.update(id=created.id, data=DeviceEventUpdateSchema(payload=None))

    async def test_update_may_keep_fall_payload(self, db, auth: AuthSchema) -> None:
        """不动报文、只改时间的更新要能过 —— 上一条的反向对照。"""
        await make_community(db, auth)
        await make_elder(db, auth)
        await DeviceService(auth, db).create(data=DeviceCreateSchema(
            device_id="DEV000000001", elder_id="310101000001", device_type=1,
            device_sn="SN-0001", online_status=1, battery=90, status=0,
        ))
        service = DeviceEventService(auth, db)
        created = await service.create(data=DeviceEventCreateSchema(
            device_id="DEV000000001", event_time=PLAN, event_type=3,
            payload={"acceleration": 2.4},
        ))
        updated = await service.update(
            id=created.id, data=DeviceEventUpdateSchema(event_time=PLAN + timedelta(minutes=1))
        )
        assert updated.payload == {"acceleration": 2.4}


# ══════════════════════════════════════════════════════════════════
# 七、预警
# ══════════════════════════════════════════════════════════════════


class TestAlert:
    def _payload(self, **kw) -> AlertCreateSchema:
        data = {
            "alert_id": "AL202601000001",
            "elder_id": "310101000001",
            "device_id": None,
            "alert_type": 1,
            "alert_level": 4,
            "trigger_time": PLAN,
            "status": 0,
        }
        data.update(kw)
        return AlertCreateSchema(**data)

    async def test_response_before_trigger_rejected(self, db, auth: AuthSchema) -> None:
        await make_community(db, auth)
        await make_elder(db, auth)
        with pytest.raises(CustomException, match="早于触发时间"):
            await AlertService(auth, db).create(data=self._payload(
                resp_time=PLAN - timedelta(minutes=5), handler="李网格",
                status=1,
            ))

    async def test_pending_must_not_have_response_fields(self, db, auth: AuthSchema) -> None:
        await make_community(db, auth)
        await make_elder(db, auth)
        with pytest.raises(CustomException, match="不应有响应时间与响应人"):
            await AlertService(auth, db).create(data=self._payload(handler="李网格"))

    async def test_responded_requires_fields(self, db, auth: AuthSchema) -> None:
        await make_community(db, auth)
        await make_elder(db, auth)
        with pytest.raises(CustomException, match="必须有响应时间与响应人"):
            await AlertService(auth, db).create(data=self._payload(status=1))

    async def test_device_owner_must_match(self, db, auth: AuthSchema) -> None:
        await make_community(db, auth)
        await make_elder(db, auth)
        await make_elder(db, auth, elder_id="310101000002", seq=2)
        await DeviceService(auth, db).create(data=DeviceCreateSchema(
            device_id="DEV000000001", elder_id="310101000001", device_type=1,
            device_sn="SN-0001", online_status=1, battery=90, status=0,
        ))
        with pytest.raises(CustomException, match="与预警老人"):
            await AlertService(auth, db).create(data=self._payload(
                elder_id="310101000002", device_id="DEV000000001",
            ))

    async def test_resp_time_is_immutable(self, db, auth: AuthSchema) -> None:
        """响应时长是考核指标，写进去就不能改。"""
        await make_community(db, auth)
        await make_elder(db, auth)
        service = AlertService(auth, db)
        created = await service.create(data=self._payload(
            status=1, resp_time=PLAN + timedelta(minutes=3), handler="李网格",
        ))
        with pytest.raises(CustomException, match="响应时间一旦记录不可修改"):
            await service.update(
                id=created.id,
                data=AlertUpdateSchema(resp_time=PLAN + timedelta(minutes=30)),
            )

    async def test_handled_requires_result(self, db, auth: AuthSchema) -> None:
        await make_community(db, auth)
        await make_elder(db, auth)
        service = AlertService(auth, db)
        created = await service.create(data=self._payload(
            status=1, resp_time=PLAN + timedelta(minutes=3), handler="李网格",
        ))
        with pytest.raises(CustomException, match="必须填写处置结果"):
            await service.update(id=created.id, data=AlertUpdateSchema(status=2))

    async def test_response_minutes_and_overtime(self, db, auth: AuthSchema) -> None:
        await make_community(db, auth)
        await make_elder(db, auth)
        service = AlertService(auth, db)
        created = await service.create(data=self._payload(
            status=1, resp_time=PLAN + timedelta(minutes=7), handler="李网格",
        ))
        alert = await service.crud.get_or_404(id=created.id)
        assert service.response_minutes(alert) == 7.0
        assert service.is_overtime(alert) is True, "等级 4 的 SLA 是 5 分钟"

    async def test_update_device_requires_owner_match(self, db, auth: AuthSchema) -> None:
        """更新时挂上的设备同样要属于该老人 —— 只在创建时查等于给 PUT 留门。"""
        await make_community(db, auth)
        await make_elder(db, auth)
        await make_elder(db, auth, elder_id="310101000002", seq=2)
        await DeviceService(auth, db).create(data=DeviceCreateSchema(
            device_id="DEV000000001", elder_id="310101000001", device_type=1,
            device_sn="SN-0001", online_status=1, battery=90, status=0,
        ))
        service = AlertService(auth, db)
        created = await service.create(data=self._payload(elder_id="310101000002"))
        with pytest.raises(CustomException, match="与预警老人"):
            await service.update(
                id=created.id, data=AlertUpdateSchema(device_id="DEV000000001")
            )

    async def test_update_device_only_partial_does_not_crash(self, db, auth: AuthSchema) -> None:
        """只提 ``device_id`` 的部分更新不能因缺字段抛 KeyError。

        合并列里少了 ``device_id`` 时，``row["device_id"]`` 会直接 IndexError/KeyError，
        表现为 500 而不是 400 —— 这类「整行拼不齐」的漏洞在部分更新中最常见。
        """
        await make_community(db, auth)
        await make_elder(db, auth)
        await DeviceService(auth, db).create(data=DeviceCreateSchema(
            device_id="DEV000000001", elder_id="310101000001", device_type=1,
            device_sn="SN-0001", online_status=1, battery=90, status=0,
        ))
        service = AlertService(auth, db)
        created = await service.create(data=self._payload())
        updated = await service.update(
            id=created.id, data=AlertUpdateSchema(device_id="DEV000000001")
        )
        assert updated.device_id == "DEV000000001"

    async def test_naive_and_aware_times_compare_cleanly(self, db, auth: AuthSchema) -> None:
        """库里的 naive 时间与入参的 aware 时间混比不能抛 TypeError。

        SQLite 存的是 naive、MySQL 往返带时区，两边直接比会 500。统一成 aware
        之后再比，这条路径才能同时跑在两种库上。
        """
        aware_resp = PLAN.replace(tzinfo=UTC) + timedelta(minutes=3)
        assert AlertService._check_time(PLAN, aware_resp) is None
        with pytest.raises(CustomException, match="早于触发时间"):
            AlertService._check_time(PLAN, aware_resp - timedelta(minutes=10))


# ══════════════════════════════════════════════════════════════════
# 八、服务商 / 护理员 / 服务项目 / 计费规则
# ══════════════════════════════════════════════════════════════════


class TestProvider:
    async def test_license_no_unique_and_rating_range(self, db, auth: AuthSchema) -> None:
        await make_provider(db, auth)
        with pytest.raises(CustomException, match="已被占用"):
            await make_provider(db, auth, provider_id="P00310002", license_no="LIC-P00310001")
        with pytest.raises(CustomException, match="超出 0—5"):
            await make_provider(db, auth, provider_id="P00310003", license_no="LIC-X", rating=Decimal("6.00"))

    async def test_cannot_exit_with_active_caregivers(self, db, auth: AuthSchema) -> None:
        await make_provider(db, auth)
        await make_caregiver(db, auth)
        service = ProviderService(auth, db)
        row = await service.detail_by_code("P00310001")
        with pytest.raises(CustomException, match="在岗护理员"):
            await service.update(id=row.id, data=ProviderUpdateSchema(status=2))

    async def test_update_license_to_existing_rejected(self, db, auth: AuthSchema) -> None:
        """资质编号改到别人已占用的值要拦下。"""
        await make_provider(db, auth)  # LIC-P00310001
        await make_provider(db, auth, provider_id="P00310002", license_no="LIC-P00310002")
        service = ProviderService(auth, db)
        row = await service.detail_by_code("P00310002")
        with pytest.raises(CustomException, match="资质编号 LIC-P00310001 已被占用"):
            await service.update(id=row.id, data=ProviderUpdateSchema(license_no="LIC-P00310001"))

    async def test_update_license_to_new_value_allowed(self, db, auth: AuthSchema) -> None:
        """换成没人用的资质编号没问题；提交自身当前值也不该算冲突。"""
        await make_provider(db, auth)
        service = ProviderService(auth, db)
        row = await service.detail_by_code("P00310001")
        same = await service.update(id=row.id, data=ProviderUpdateSchema(license_no="LIC-P00310001"))
        assert same.license_no == "LIC-P00310001"
        changed = await service.update(id=row.id, data=ProviderUpdateSchema(license_no="LIC-NEW"))
        assert changed.license_no == "LIC-NEW"

    async def test_update_credit_score_range(self, db, auth: AuthSchema) -> None:
        """更新路径上的信用分范围校验与创建是同一口径。"""
        await make_provider(db, auth)
        service = ProviderService(auth, db)
        row = await service.detail_by_code("P00310001")
        with pytest.raises(CustomException, match="信用分 101 超出 0—100"):
            await service.update(id=row.id, data=ProviderUpdateSchema(credit_score=101))


class TestCaregiver:
    async def test_provider_must_be_active(self, db, auth: AuthSchema) -> None:
        await make_provider(db, auth, status=1)  # 暂停
        with pytest.raises(CustomException, match="不能新增或转入护理员"):
            await make_caregiver(db, auth)

    async def test_phone_must_be_11_digits(self, db, auth: AuthSchema) -> None:
        await make_provider(db, auth)
        with pytest.raises(CustomException, match="手机号 .* 格式不正确"):
            await make_caregiver(db, auth, phone="1390000")

    async def test_cannot_leave_with_active_orders(self, db, auth: AuthSchema) -> None:
        """护理员身上还有未终了工单时不能置为离职 —— 否则在途工单无人负责。"""
        ids = await make_order_graph(db, auth)
        service = OrderService(auth, db)
        order = await service.create(data=OrderCreateSchema(**order_payload(status=0, **_order_args(ids))))
        await service.update(
            id=order.id,
            data=OrderUpdateSchema(status=1, provider_id=ids["provider_id"], caregiver_id=ids["caregiver_id"]),
        )

        caregiver_service = CaregiverService(auth, db)
        row = await caregiver_service.detail_by_code("C003100001")
        with pytest.raises(CustomException, match="仍有未完成工单"):
            await caregiver_service.update(id=row.id, data=CaregiverUpdateSchema(work_status=3))

    async def test_cannot_transfer_with_active_orders(self, db, auth: AuthSchema) -> None:
        """身上挂着在途工单的护理员不能换东家 —— 否则新服务商平白多出旧单。"""
        ids = await make_order_graph(db, auth)
        service = OrderService(auth, db)
        order = await service.create(data=OrderCreateSchema(**order_payload(status=0, **_order_args(ids))))
        await service.update(
            id=order.id,
            data=OrderUpdateSchema(
                status=1, provider_id=ids["provider_id"], caregiver_id=ids["caregiver_id"]
            ),
        )
        await make_provider(db, auth, provider_id="P00310002")

        caregiver_service = CaregiverService(auth, db)
        row = await caregiver_service.detail_by_code("C003100001")
        with pytest.raises(CustomException, match="不能变更所属服务商"):
            await caregiver_service.update(
                id=row.id, data=CaregiverUpdateSchema(provider_id="P00310002")
            )

        # 无在途工单的护理员可以正常换东家
        await make_caregiver(db, auth, caregiver_id="C003100002", name="赵六")
        idle = await caregiver_service.detail_by_code("C003100002")
        moved = await caregiver_service.update(
            id=idle.id, data=CaregiverUpdateSchema(provider_id="P00310002")
        )
        assert moved.provider_id == "P00310002"

    async def test_update_gender_and_phone_validated(self, db, auth: AuthSchema) -> None:
        """更新路径同样要校性别与手机号 —— 创建时校过不代表更新时能绕过。"""
        await make_provider(db, auth)
        await make_caregiver(db, auth)
        caregiver_service = CaregiverService(auth, db)
        row = await caregiver_service.detail_by_code("C003100001")
        with pytest.raises(CustomException, match="性别 X 只能为 M 或 F"):
            await caregiver_service.update(id=row.id, data=CaregiverUpdateSchema(gender="X"))
        with pytest.raises(CustomException, match="手机号 .* 格式不正确"):
            await caregiver_service.update(id=row.id, data=CaregiverUpdateSchema(phone="139"))


class TestServiceItem:
    async def test_values_range(self, db, auth: AuthSchema) -> None:
        with pytest.raises(CustomException, match="补贴比例"):
            await make_service_item(db, auth, subsidy_ratio=Decimal("1.20"))
        with pytest.raises(CustomException, match="标准时长"):
            await make_service_item(db, auth, item_id="SI000002", duration=0)

    async def test_cannot_delist_with_active_rules(self, db, auth: AuthSchema) -> None:
        await make_service_item(db, auth)
        await make_price_rule(db, auth)
        service = ServiceItemService(auth, db)
        row = await service.detail_by_code("SI000001")
        with pytest.raises(CustomException, match="请先停用规则再下架"):
            await service.update(id=row.id, data=ServiceItemUpdateSchema(status=1))


class TestPriceRule:
    async def test_triple_key_unique(self, db, auth: AuthSchema) -> None:
        await make_service_item(db, auth)
        await make_price_rule(db, auth)
        with pytest.raises(CustomException, match="已存在"):
            await make_price_rule(db, auth)  # 同版本 + 同项目 + 同补贴类型

    async def test_same_version_other_subsidy_type_allowed(self, db, auth: AuthSchema) -> None:
        await make_service_item(db, auth)
        await make_price_rule(db, auth)
        await make_price_rule(db, auth, subsidy_type=3)

    async def test_date_and_ratio_bounds(self, db, auth: AuthSchema) -> None:
        await make_service_item(db, auth)
        with pytest.raises(CustomException, match="不能早于生效日期"):
            await make_price_rule(db, auth, expire_date="2025-10-01")
        with pytest.raises(CustomException, match="补贴比例"):
            await make_price_rule(db, auth, subsidy_ratio=Decimal("1.50"))

    async def test_update_to_colliding_key_rejected(self, db, auth: AuthSchema) -> None:
        """把版本改到与既有规则同一「项目 + 补贴类型」要拦下。"""
        await make_service_item(db, auth)
        await make_price_rule(db, auth)  # PR20251101 / SI000001 / 类型 2
        other = await make_price_rule(db, auth, rule_version="PR20251201", subsidy_type=2)
        service = PriceRuleService(auth, db)
        row = await service.crud.get(rule_version="PR20251201", subsidy_type=2)
        with pytest.raises(CustomException, match="已存在"):
            await service.update(id=row.id, data=PriceRuleUpdateSchema(rule_version="PR20251101"))
        assert other.rule_version == "PR20251201"

    async def test_update_to_free_key_allowed(self, db, auth: AuthSchema) -> None:
        """改到不冲突的版本号能正常落库 —— 唯一性检查不能误伤合法改版。"""
        await make_service_item(db, auth)
        await make_price_rule(db, auth)
        service = PriceRuleService(auth, db)
        row = await service.crud.get(rule_version="PR20251101")
        updated = await service.update(
            id=row.id, data=PriceRuleUpdateSchema(rule_version="PR20251201")
        )
        assert updated.rule_version == "PR20251201"

    async def test_cannot_price_delisted_item(self, db, auth: AuthSchema) -> None:
        """已下架的项目不能再定新价 —— 「下架前先停规则」的反方向。

        只拦一个方向，就能先把规则停用、再把项目下架、然后新建一条生效规则，
        项目带着在用规则「复活」。
        """
        await make_service_item(db, auth, status=1)
        with pytest.raises(CustomException, match="已下架，不能为其配置计费规则"):
            await make_price_rule(db, auth)

    async def test_update_rules_cannot_move_to_delisted_item(self, db, auth: AuthSchema) -> None:
        """把已有规则改挂到下架项目上同样要拦 —— 等价于新建。"""
        await make_service_item(db, auth)
        await make_service_item(
            db, auth, item_id="SI000002", item_name="助洁", status=1
        )
        await make_price_rule(db, auth)  # 挂在 SI000001
        service = PriceRuleService(auth, db)
        row = await service.crud.get(rule_version="PR20251101")
        with pytest.raises(CustomException, match="已下架，不能为其配置计费规则"):
            await service.update(id=row.id, data=PriceRuleUpdateSchema(item_id="SI000002"))

    async def test_update_to_listed_item_allowed(self, db, auth: AuthSchema) -> None:
        """改挂到已上架的项目要能过 —— 上一条不能误伤正常改挂。"""
        await make_service_item(db, auth)
        await make_service_item(db, auth, item_id="SI000002", item_name="助洁")
        await make_price_rule(db, auth)
        service = PriceRuleService(auth, db)
        row = await service.crud.get(rule_version="PR20251101")
        updated = await service.update(id=row.id, data=PriceRuleUpdateSchema(item_id="SI000002"))
        assert updated.item_id == "SI000002"


# ══════════════════════════════════════════════════════════════════
# 九、工单状态机
# ══════════════════════════════════════════════════════════════════


class TestOrderStateMachine:
    async def test_create_status_restricted_to_pending_or_cancelled(self, db, auth: AuthSchema) -> None:
        ids = await make_order_graph(db, auth)
        with pytest.raises(CustomException, match="只能为待派\\(0\\)或取消\\(9\\)"):
            await OrderService(auth, db).create(
                data=OrderCreateSchema(**order_payload(status=4, **_order_args(ids)))
            )

    async def test_create_cancelled_requires_reason(self, db, auth: AuthSchema) -> None:
        ids = await make_order_graph(db, auth)
        with pytest.raises(CustomException, match="必须填写取消原因"):
            await OrderService(auth, db).create(
                data=OrderCreateSchema(**order_payload(status=9, **_order_args(ids)))
            )

    async def test_create_rejects_sign_times(self, db, auth: AuthSchema) -> None:
        ids = await make_order_graph(db, auth)
        with pytest.raises(CustomException, match="不应带签到/签退时间"):
            await OrderService(auth, db).create(
                data=OrderCreateSchema(**order_payload(status=0, start_time=START, **_order_args(ids)))
            )

    async def test_amount_must_reconcile(self, db, auth: AuthSchema) -> None:
        ids = await make_order_graph(db, auth)
        with pytest.raises(CustomException, match="工单金额不勾稽"):
            await OrderService(auth, db).create(data=OrderCreateSchema(
                **order_payload(status=0, amount=1800, subsidy_amount=1000, self_amount=700, **_order_args(ids))
            ))

    async def test_illegal_transition_rejected(self, db, auth: AuthSchema) -> None:
        """0 → 4 跳过派单、接单、签到，直接完成，必须被拦。"""
        service, order, ids = await _make_order(db, auth)
        with pytest.raises(CustomException, match="不能从 0 直接变为 4"):
            await service.update(id=order.id, data=OrderUpdateSchema(status=4, end_time=END))

    async def test_dispatch_requires_assignee(self, db, auth: AuthSchema) -> None:
        service, order, ids = await _make_order(db, auth)
        with pytest.raises(CustomException, match="状态 1 缺少：服务商、护理员"):
            await service.update(id=order.id, data=OrderUpdateSchema(status=1))

    async def test_dispatch_with_assignee_passes(self, db, auth: AuthSchema) -> None:
        service, order, ids = await _make_order(db, auth)
        updated = await service.update(
            id=order.id,
            data=OrderUpdateSchema(
                status=1, provider_id=ids["provider_id"], caregiver_id=ids["caregiver_id"]
            ),
        )
        assert updated.status == 1
        assert updated.caregiver_id == ids["caregiver_id"]

    async def test_caregiver_must_belong_to_provider(self, db, auth: AuthSchema) -> None:
        ids = await make_order_graph(db, auth)
        await make_provider(db, auth, provider_id="P00310002")
        service = OrderService(auth, db)
        order = await service.create(data=OrderCreateSchema(**order_payload(status=0, **_order_args(ids))))

        with pytest.raises(CustomException, match="不属于服务商 P00310002"):
            await service.update(
                id=order.id,
                data=OrderUpdateSchema(status=1, provider_id="P00310002", caregiver_id=ids["caregiver_id"]),
            )

    async def test_dispatch_to_departed_caregiver_rejected(self, db, auth: AuthSchema) -> None:
        """离职护理员即使仍挂在该服务商下也不能再被派单。"""
        service, order, ids = await _make_order(db, auth)
        caregiver_service = CaregiverService(auth, db)
        caregiver = await caregiver_service.detail_by_code(ids["caregiver_id"])
        await caregiver_service.update(id=caregiver.id, data=CaregiverUpdateSchema(work_status=3))

        with pytest.raises(CustomException, match="已离职，不能派单"):
            await service.update(
                id=order.id,
                data=OrderUpdateSchema(
                    status=1, provider_id=ids["provider_id"], caregiver_id=ids["caregiver_id"]
                ),
            )

    async def test_started_requires_sign_in(self, db, auth: AuthSchema) -> None:
        service, order, ids = await _make_order(db, auth)
        await service.update(
            id=order.id,
            data=OrderUpdateSchema(status=1, provider_id=ids["provider_id"], caregiver_id=ids["caregiver_id"]),
        )
        await service.update(id=order.id, data=OrderUpdateSchema(status=2))
        with pytest.raises(CustomException, match="状态 3 缺少：签到时间"):
            await service.update(id=order.id, data=OrderUpdateSchema(status=3))

    async def test_full_happy_path(self, db, auth: AuthSchema) -> None:
        """0 → 1 → 2 → 3 → 4 → 5 全程走通，时间线每步一条。"""
        service, order, ids = await _make_order(db, auth)
        steps = [
            OrderUpdateSchema(status=1, provider_id=ids["provider_id"], caregiver_id=ids["caregiver_id"]),
            OrderUpdateSchema(status=2),
            OrderUpdateSchema(status=3, start_time=START),
            OrderUpdateSchema(status=4, end_time=END),
            OrderUpdateSchema(status=5),
        ]
        status = order.status
        for step in steps:
            updated = await service.update(id=order.id, data=step)
            assert updated.status == step.status
            status = updated.status
        assert status == 5

    async def test_cancel_requires_reason_and_is_terminal(self, db, auth: AuthSchema) -> None:
        service, order, ids = await _make_order(db, auth)
        with pytest.raises(CustomException, match="必须填写取消原因"):
            await service.update(id=order.id, data=OrderUpdateSchema(status=9))
        await service.update(id=order.id, data=OrderUpdateSchema(status=9, cancel_reason="老人住院"))
        with pytest.raises(CustomException, match="终态"):
            await service.update(id=order.id, data=OrderUpdateSchema(status=1, provider_id=ids["provider_id"], caregiver_id=ids["caregiver_id"]))

    async def test_cancel_reason_only_for_cancelled(self, db, auth: AuthSchema) -> None:
        service, order, ids = await _make_order(db, auth)
        with pytest.raises(CustomException, match="只有取消的工单才能填写取消原因"):
            await service.update(id=order.id, data=OrderUpdateSchema(cancel_reason="随便写"))

    async def test_cancelled_order_may_lack_sign_in(self, db, auth: AuthSchema) -> None:
        """9 已取消数值上大于 3，但不能被签到时间规则误伤。"""
        service, order, ids = await _make_order(db, auth)
        await service.update(
            id=order.id,
            data=OrderUpdateSchema(status=1, provider_id=ids["provider_id"], caregiver_id=ids["caregiver_id"]),
        )
        updated = await service.update(
            id=order.id, data=OrderUpdateSchema(status=9, cancel_reason="老人临时住院")
        )
        assert updated.status == 9

    async def test_amount_edit_must_stay_balanced(self, db, auth: AuthSchema) -> None:
        service, order, ids = await _make_order(db, auth)
        with pytest.raises(CustomException, match="工单金额不勾稽"):
            await service.update(id=order.id, data=OrderUpdateSchema(amount=2000))
        updated = await service.update(
            id=order.id,
            data=OrderUpdateSchema(amount=2000, subsidy_amount=1200, self_amount=800),
        )
        assert updated.amount == 2000

    async def test_subsidy_capped_by_rule(self, db, auth: AuthSchema) -> None:
        """补贴不得超过工单总额 × 规则比例。"""
        ids = await make_order_graph(db, auth)  # 比例 0.60，上限 1080
        with pytest.raises(CustomException, match="超过规则上限 1080"):
            await OrderService(auth, db).create(data=OrderCreateSchema(
                **order_payload(status=0, subsidy_amount=1500, self_amount=300, **_order_args(ids))
            ))

    async def test_rule_version_must_cover_item_and_type(self, db, auth: AuthSchema) -> None:
        ids = await make_order_graph(db, auth)
        ids["rule_version"] = "PR99999999"
        with pytest.raises(CustomException, match="未覆盖项目"):
            await OrderService(auth, db).create(
                data=OrderCreateSchema(**order_payload(status=0, **_order_args(ids)))
            )

    async def test_rule_version_is_mandatory(self, db, auth: AuthSchema) -> None:
        """没有规则版本的工单不能落库 —— ``null`` 不是「不校验」，而是「没有依据」。

        补贴结算要能复算出「按哪一版政策、哪个比例算的」。放行 ``null`` 等于
        留下一批永远无法复算的工单，事后只能靠人工翻台账。
        """
        ids = await make_order_graph(db, auth)
        with pytest.raises(CustomException, match="必须记录计费规则版本"):
            await OrderService(auth, db).create(
                data=OrderCreateSchema(
                    **order_payload(status=0, **{**_order_args(ids), "rule_version": None})
                )
            )

    async def test_update_cannot_clear_rule_version(self, db, auth: AuthSchema) -> None:
        """更新路径同样不能把规则版本清空 —— 只在创建时查等于给 PUT 开后门。"""
        service, order, ids = await _make_order(db, auth)
        with pytest.raises(CustomException, match="必须记录计费规则版本"):
            await service.update(id=order.id, data=OrderUpdateSchema(rule_version=None))

    async def test_update_subsidy_is_capped_by_rule(self, db, auth: AuthSchema) -> None:
        """改金额时补贴上限要重算 —— 创建时 1080 合规，改成 1100 就超了。"""
        service, order, ids = await _make_order(db, auth)
        with pytest.raises(CustomException, match="超过规则上限 1080"):
            await service.update(
                id=order.id,
                data=OrderUpdateSchema(amount=1800, subsidy_amount=1100, self_amount=700),
            )
        # 费率 60% 恰好等于上限时必须放行（10000×0.57 那类整数截断不能被误拒）
        within = await service.update(
            id=order.id,
            data=OrderUpdateSchema(amount=1800, subsidy_amount=1080, self_amount=720),
        )
        assert within.subsidy_amount == 1080

    async def test_update_cannot_switch_to_uncovered_rule(self, db, auth: AuthSchema) -> None:
        """把 rule_version 改到一个不覆盖本项目的版本要拦下。"""
        service, order, ids = await _make_order(db, auth)
        with pytest.raises(CustomException, match="未覆盖项目"):
            await service.update(id=order.id, data=OrderUpdateSchema(rule_version="PR99999999"))

    async def test_create_cancel_rejects_blank_reason(self, db, auth: AuthSchema) -> None:
        """建单即取消也必须写原因 —— 创建路径与更新路径共用同一条取消规则。"""
        ids = await make_order_graph(db, auth)
        with pytest.raises(CustomException, match="取消工单必须填写取消原因"):
            await OrderService(auth, db).create(
                data=OrderCreateSchema(**order_payload(status=9, **_order_args(ids)))
            )

    async def test_create_cancel_with_reason_passes(self, db, auth: AuthSchema) -> None:
        """带原因的建单即取消是正常业务（重复来电、退单）。"""
        ids = await make_order_graph(db, auth)
        created = await OrderService(auth, db).create(
            data=OrderCreateSchema(
                **order_payload(status=9, **_order_args(ids), cancel_reason="家属重复下单")
            )
        )
        assert created.status == 9

    async def test_create_accepts_no_cancel_reason_when_pending(self, db, auth: AuthSchema) -> None:
        """待派工单不带取消原因 —— 上一条的反向对照。"""
        ids = await make_order_graph(db, auth)
        created = await OrderService(auth, db).create(
            data=OrderCreateSchema(**order_payload(status=0, **_order_args(ids)))
        )
        assert created.status == 0

    async def test_timeline_written_on_each_transition(self, db, auth: AuthSchema) -> None:
        """状态每变一次写一条轨迹；原值不变则不多写。"""
        service, order, ids = await _make_order(db, auth)
        await service.update(
            id=order.id,
            data=OrderUpdateSchema(status=1, provider_id=ids["provider_id"], caregiver_id=ids["caregiver_id"]),
        )
        await service.update(id=order.id, data=OrderUpdateSchema(creator="改个受理人"))

        log = OrderLogService(auth, db)
        rows = await log.get_list(order_by=[{"event_time": "asc"}])
        assert [r.event_type for r in rows] == [1, 2], "建单 1 条 + 派单 1 条，改受理人不应新增"


# ══════════════════════════════════════════════════════════════════
# 十、工单轨迹
# ══════════════════════════════════════════════════════════════════


class TestOrderLog:
    async def _order_graph(self, db, auth: AuthSchema) -> str:
        ids = await make_order_graph(db, auth)
        await OrderService(auth, db).create(data=OrderCreateSchema(**order_payload(status=0, **_order_args(ids))))
        return ids["elder_id"] and "2026010100000001"

    async def test_sign_in_requires_lnglat(self, db, auth: AuthSchema) -> None:
        order_id = await self._order_graph(db, auth)
        with pytest.raises(CustomException, match="必须带经纬度"):
            await OrderLogService(auth, db).create(data=OrderLogCreateSchema(
                order_id=order_id, event_time=EVENT, event_type=4, from_status=2, to_status=3,
            ))

    async def test_event_time_before_order_creation(self, db, auth: AuthSchema) -> None:
        order_id = await self._order_graph(db, auth)
        with pytest.raises(CustomException, match="早于工单创建时间"):
            await OrderLogService(auth, db).create(data=OrderLogCreateSchema(
                order_id=order_id, event_time=datetime(2000, 1, 1, tzinfo=UTC), event_type=1,
            ))

    async def test_event_type_must_match_transition(self, db, auth: AuthSchema) -> None:
        order_id = await self._order_graph(db, auth)
        with pytest.raises(CustomException, match="对应事件类型应为 4"):
            await OrderLogService(auth, db).create(data=OrderLogCreateSchema(
                order_id=order_id, event_time=EVENT, event_type=2,
                from_status=2, to_status=3, lng=121.47, lat=31.23,
            ))

    async def test_missing_status_pair_skips_transition_check(self, db, auth: AuthSchema) -> None:
        """只带一端状态（或都不带）不是一次状态变迁，不参与事件类型比对。"""
        order_id = await self._order_graph(db, auth)
        service = OrderLogService(auth, db)
        only_from = await service.create(data=OrderLogCreateSchema(
            order_id=order_id, event_time=EVENT, event_type=1, from_status=0,
        ))
        assert only_from.event_type == 1
        no_pair = await service.create(data=OrderLogCreateSchema(
            order_id=order_id, event_time=EVENT, event_type=1,
        ))
        assert no_pair.event_type == 1

    async def test_same_status_pair_skips_transition_check(self, db, auth: AuthSchema) -> None:
        """from == to 是同状态补记，不存在「变迁」可言，不应报错。"""
        order_id = await self._order_graph(db, auth)
        created = await OrderLogService(auth, db).create(data=OrderLogCreateSchema(
            order_id=order_id, event_time=EVENT, event_type=1, from_status=0, to_status=0,
        ))
        assert created.event_type == 1

    async def test_unknown_transition_rejected(self, db, auth: AuthSchema) -> None:
        """状态机里不存在的变迁（0→4）直接给出「不存在的状态变迁」。"""
        order_id = await self._order_graph(db, auth)
        with pytest.raises(CustomException, match="不存在的状态变迁 0→4"):
            await OrderLogService(auth, db).create(data=OrderLogCreateSchema(
                order_id=order_id, event_time=EVENT, event_type=3,
                from_status=0, to_status=4,
            ))

    async def test_valid_transition_with_matching_event_passes(self, db, auth: AuthSchema) -> None:
        """正向对照：0→1 配事件类型 2 应放行。"""
        order_id = await self._order_graph(db, auth)
        created = await OrderLogService(auth, db).create(data=OrderLogCreateSchema(
            order_id=order_id, event_time=EVENT, event_type=2, from_status=0, to_status=1,
        ))
        assert created.event_type == 2

    @pytest.mark.parametrize("from_status", [0, 1, 2, 3])
    async def test_any_active_status_can_cancel(
        self, db, auth: AuthSchema, from_status: int
    ) -> None:
        """0—3 任一状态都能取消（事件 7）—— 状态机里有几条变迁，轨迹口径就要有几条。

        漏掉某条时，那张状态下的取消事件会被判成「不存在的状态变迁」，
        而真实业务里恰恰是「已派但没人接」这类单最常被取消。
        """
        order_id = await self._order_graph(db, auth)
        created = await OrderLogService(auth, db).create(data=OrderLogCreateSchema(
            order_id=order_id, event_time=EVENT, event_type=7,
            from_status=from_status, to_status=9,
        ))
        assert created.event_type == 7

    async def test_cancel_event_type_must_be_cancel(self, db, auth: AuthSchema) -> None:
        """取消变迁配了别的事件类型同样要拦。"""
        order_id = await self._order_graph(db, auth)
        with pytest.raises(CustomException, match="对应事件类型应为 7"):
            await OrderLogService(auth, db).create(data=OrderLogCreateSchema(
                order_id=order_id, event_time=EVENT, event_type=6,
                from_status=1, to_status=9,
            ))

    async def test_update_cannot_clear_sign_in_coordinates(self, db, auth: AuthSchema) -> None:
        """更新时把签到坐标清空等于抹掉「护理员确实到场」的唯一凭据。"""
        order_id = await self._order_graph(db, auth)
        service = OrderLogService(auth, db)
        created = await service.create(data=OrderLogCreateSchema(
            order_id=order_id, event_time=EVENT, event_type=4,
            from_status=2, to_status=3, lng=121.47, lat=31.23,
        ))
        with pytest.raises(CustomException, match="必须带经纬度"):
            await service.update(id=created.id, data=OrderLogUpdateSchema(lng=None, lat=None))

    async def test_update_may_edit_note_of_sign_in_event(self, db, auth: AuthSchema) -> None:
        """改操作人/备注可以，坐标不动 —— 上一条不能把正常改法一起禁掉。"""
        order_id = await self._order_graph(db, auth)
        service = OrderLogService(auth, db)
        created = await service.create(data=OrderLogCreateSchema(
            order_id=order_id, event_time=EVENT, event_type=4,
            from_status=2, to_status=3, lng=121.47, lat=31.23,
        ))
        updated = await service.update(
            id=created.id, data=OrderLogUpdateSchema(operator="复核员")
        )
        assert updated.operator == "复核员"
        assert updated.lng == 121.47


# ══════════════════════════════════════════════════════════════════
# 十一、账单 / 支付 / 补贴
# ══════════════════════════════════════════════════════════════════


async def _completed_order(db, auth: AuthSchema):
    """建一条「已完成」的工单（可出账），返回服务与工单行。"""
    ids = await make_order_graph(db, auth)
    service = OrderService(auth, db)
    order = await service.create(data=OrderCreateSchema(**order_payload(status=0, **_order_args(ids))))
    await service.update(
        id=order.id,
        data=OrderUpdateSchema(status=1, provider_id=ids["provider_id"], caregiver_id=ids["caregiver_id"]),
    )
    await service.update(id=order.id, data=OrderUpdateSchema(status=2))
    await service.update(id=order.id, data=OrderUpdateSchema(status=3, start_time=START))
    order = await service.update(id=order.id, data=OrderUpdateSchema(status=4, end_time=END))
    return ids, order


async def _finish_order(db, auth: AuthSchema, ids: dict[str, str], *, order_id: str):
    """在**已有**依赖图上报一条走到「完成(4)」的工单，供「两张单对比」的用例使用。"""
    service = OrderService(auth, db)
    order = await service.create(
        data=OrderCreateSchema(**order_payload(order_id=order_id, status=0, **_order_args(ids)))
    )
    await service.update(
        id=order.id,
        data=OrderUpdateSchema(status=1, provider_id=ids["provider_id"], caregiver_id=ids["caregiver_id"]),
    )
    await service.update(id=order.id, data=OrderUpdateSchema(status=2))
    await service.update(id=order.id, data=OrderUpdateSchema(status=3, start_time=START))
    return await service.update(id=order.id, data=OrderUpdateSchema(status=4, end_time=END))


def _bill_payload(order_id: str = "2026010100000001", **kw) -> BillCreateSchema:
    data = {
        "bill_id": "BL202601000001",
        "order_id": order_id,
        "elder_id": "310101000001",
        "total_amt": 1800,
        "subsidy_amt": 1080,
        "self_amt": 720,
        "pay_status": 0,
    }
    data.update(kw)
    return BillCreateSchema(**data)


class TestBill:
    async def test_billing_requires_finished_order(self, db, auth: AuthSchema) -> None:
        ids = await make_order_graph(db, auth)
        await OrderService(auth, db).create(data=OrderCreateSchema(**order_payload(status=0, **_order_args(ids))))
        with pytest.raises(CustomException, match="不允许出账"):
            await BillService(auth, db).create(data=_bill_payload())

    async def test_bill_amounts_must_match_order(self, db, auth: AuthSchema) -> None:
        await _completed_order(db, auth)
        with pytest.raises(CustomException, match="账单与工单金额不一致"):
            await BillService(auth, db).create(
                data=_bill_payload(total_amt=2000, subsidy_amt=1080, self_amt=920)
            )

    async def test_bill_internal_reconciliation(self, db, auth: AuthSchema) -> None:
        await _completed_order(db, auth)
        with pytest.raises(CustomException, match="账单金额不勾稽"):
            await BillService(auth, db).create(
                data=_bill_payload(total_amt=1800, subsidy_amt=1000, self_amt=700)
            )

    async def test_one_bill_per_order(self, db, auth: AuthSchema) -> None:
        await _completed_order(db, auth)
        service = BillService(auth, db)
        await service.create(data=_bill_payload())
        with pytest.raises(CustomException, match="一单一账"):
            await service.create(data=_bill_payload(bill_id="BL202601000002"))

    async def test_paid_bill_requires_pay_time(self, db, auth: AuthSchema) -> None:
        await _completed_order(db, auth)
        with pytest.raises(CustomException, match="必须填写支付时间"):
            await BillService(auth, db).create(data=_bill_payload(pay_status=1))

    async def test_unpaid_bill_must_not_have_pay_time(self, db, auth: AuthSchema) -> None:
        await _completed_order(db, auth)
        service = BillService(auth, db)
        created = await service.create(data=_bill_payload())
        with pytest.raises(CustomException, match="未支付的账单不应有支付时间"):
            await service.update(
                id=created.id, data=BillUpdateSchema(pay_time=datetime(2026, 1, 3, 10, 0))
            )

    async def test_update_to_paid_requires_pay_time(self, db, auth: AuthSchema) -> None:
        """更新为已付时同样要带支付时间 —— 与创建路径同一规则。"""
        await _completed_order(db, auth)
        service = BillService(auth, db)
        created = await service.create(data=_bill_payload())
        with pytest.raises(CustomException, match="已支付的账单必须填写支付时间"):
            await service.update(id=created.id, data=BillUpdateSchema(pay_status=1))

    async def test_bill_elder_must_match_order(self, db, auth: AuthSchema) -> None:
        """账单挂到别的老人名下 —— 跨老人勾稽要拦。"""
        await _completed_order(db, auth)
        await make_elder(db, auth, elder_id="310101000002", seq=2)
        with pytest.raises(CustomException, match="账单老人 310101000002 与工单老人 310101000001"):
            await BillService(auth, db).create(
                data=_bill_payload(elder_id="310101000002")
            )

    async def test_update_elder_rechecks_order_owner(self, db, auth: AuthSchema) -> None:
        """改账单的老人同样要重跑跨老人勾稽 —— 只在创建时查等于给 PUT 留门。"""
        await _completed_order(db, auth)
        await make_elder(db, auth, elder_id="310101000002", seq=2)
        service = BillService(auth, db)
        created = await service.create(data=_bill_payload())
        with pytest.raises(CustomException, match="与工单老人"):
            await service.update(id=created.id, data=BillUpdateSchema(elder_id="310101000002"))

    async def test_update_cannot_switch_to_unfinished_order(self, db, auth: AuthSchema) -> None:
        """把账单改挂到未完成的工单上要拦 —— V08 在更新路径上同样成立。"""
        ids, _ = await _completed_order(db, auth)
        pending = await OrderService(auth, db).create(
            data=OrderCreateSchema(order_id="2026010100000003", elder_id=ids["elder_id"],
                                   item_id=ids["item_id"], rule_version=ids["rule_version"],
                                   plan_time=PLAN, status=0, amount=1800,
                                   subsidy_amount=1080, self_amount=720, source=1)
        )
        service = BillService(auth, db)
        created = await service.create(data=_bill_payload())
        with pytest.raises(CustomException, match="不允许出账"):
            await service.update(id=created.id, data=BillUpdateSchema(order_id=pending.order_id))

    async def test_update_cannot_reuse_billed_order(self, db, auth: AuthSchema) -> None:
        """换单时一单一账仍要守 —— 两张单都已有账单，换过去就成了重复出账。"""
        ids, _ = await _completed_order(db, auth)
        second = await _finish_order(db, auth, ids, order_id="2026010100000002")
        service = BillService(auth, db)
        first_bill = await service.create(data=_bill_payload())
        await service.create(data=_bill_payload(bill_id="BL202601000002", order_id=second.order_id))
        with pytest.raises(CustomException, match="一单一账"):
            await service.update(id=first_bill.id, data=BillUpdateSchema(order_id=second.order_id))


class TestPayment:
    async def _bill(self, db, auth: AuthSchema):
        await _completed_order(db, auth)
        return await BillService(auth, db).create(data=_bill_payload())

    def _payload(self, **kw) -> PaymentCreateSchema:
        data = {
            "bill_id": "BL202601000001",
            "pay_channel": 2,
            "pay_amt": 720,
            "trade_no": "T2026010300001",
            "pay_time": datetime(2026, 1, 3, 10, 0),
            "status": 1,
        }
        data.update(kw)
        return PaymentCreateSchema(**data)

    async def test_successful_payment_cannot_overpay(self, db, auth: AuthSchema) -> None:
        """成功流水求和不超自费部分 —— 1:N 流水下最容易写错的一条。"""
        await self._bill(db, auth)
        service = PaymentService(auth, db)
        await service.create(data=self._payload(pay_amt=700))
        with pytest.raises(CustomException, match="收款超过应收"):
            await service.create(data=self._payload(pay_amt=100, trade_no="T2"))

    async def test_failed_payments_do_not_count(self, db, auth: AuthSchema) -> None:
        """失败流水不占用额度。"""
        await self._bill(db, auth)
        service = PaymentService(auth, db)
        await service.create(data=self._payload(pay_amt=720, status=0))
        await service.create(data=self._payload(pay_amt=720, trade_no="T2"))

    async def test_pay_amt_must_be_positive(self, db, auth: AuthSchema) -> None:
        await self._bill(db, auth)
        with pytest.raises(CustomException, match="必须大于 0"):
            await PaymentService(auth, db).create(data=self._payload(pay_amt=0))

    async def test_successful_payment_immutable(self, db, auth: AuthSchema) -> None:
        await self._bill(db, auth)
        service = PaymentService(auth, db)
        created = await service.create(data=self._payload(pay_amt=500))
        with pytest.raises(CustomException, match="不能修改账单或金额"):
            await service.update(id=created.id, data=PaymentUpdateSchema(pay_amt=600))
        with pytest.raises(CustomException, match="请改用退款状态"):
            await service.update(id=created.id, data=PaymentUpdateSchema(status=0))

    async def test_refund_is_allowed(self, db, auth: AuthSchema) -> None:
        await self._bill(db, auth)
        service = PaymentService(auth, db)
        created = await service.create(data=self._payload(pay_amt=500))
        updated = await service.update(id=created.id, data=PaymentUpdateSchema(status=3))
        assert updated.status == 3

    async def test_successful_payment_on_paid_bill_rejected(self, db, auth: AuthSchema) -> None:
        """账单已标记已付后，再建成功流水就是重复收款。"""
        bill = await self._bill(db, auth)
        await BillService(auth, db).update(
            id=bill.id,
            data=BillUpdateSchema(pay_status=1, pay_time=datetime(2026, 1, 3, 10, 0)),
        )
        with pytest.raises(CustomException, match="已支付，不能重复创建成功流水"):
            await PaymentService(auth, db).create(data=self._payload())

    async def test_refunded_bill_rejects_new_payment(self, db, auth: AuthSchema) -> None:
        """已退款账单连失败流水也不该继续收 —— 退款后应重新出账。"""
        bill = await self._bill(db, auth)
        await BillService(auth, db).update(
            id=bill.id,
            data=BillUpdateSchema(
                pay_status=2, pay_time=datetime(2026, 1, 3, 10, 0)
            ),
        )
        with pytest.raises(CustomException, match="已退款，不能继续收款"):
            await PaymentService(auth, db).create(data=self._payload())

    async def test_confirm_pending_payment_rechecks_overpay(self, db, auth: AuthSchema) -> None:
        """待支付流水改判成功时要重新核额，不能只按创建时的金额放行。"""
        await self._bill(db, auth)
        service = PaymentService(auth, db)
        await service.create(data=self._payload(pay_amt=700))
        pending = await service.create(
            data=self._payload(pay_amt=100, trade_no="T-PENDING", status=0)
        )

        # 先抬高金额到与已收合计超额，再改判成功
        with pytest.raises(CustomException, match="收款超过应收"):
            await service.update(id=pending.id, data=PaymentUpdateSchema(status=1, pay_amt=30))

    async def test_confirm_pending_payment_within_budget(self, db, auth: AuthSchema) -> None:
        """额度内的待支付流水可以正常确认，证明上一条不是一刀切。"""
        await self._bill(db, auth)
        service = PaymentService(auth, db)
        await service.create(data=self._payload(pay_amt=700))
        pending = await service.create(
            data=self._payload(pay_amt=20, trade_no="T-PENDING", status=0)
        )
        confirmed = await service.update(id=pending.id, data=PaymentUpdateSchema(status=1))
        assert confirmed.status == 1

    async def test_update_pay_amt_must_stay_positive(self, db, auth: AuthSchema) -> None:
        """把待支付流水改成 0 或负数要拦 —— 负流水会把合计冲抵成「少收钱」。"""
        await self._bill(db, auth)
        service = PaymentService(auth, db)
        pending = await service.create(
            data=self._payload(pay_amt=100, trade_no="T-PENDING", status=0)
        )
        with pytest.raises(CustomException, match="必须大于 0"):
            await service.update(id=pending.id, data=PaymentUpdateSchema(pay_amt=0))
        with pytest.raises(CustomException, match="必须大于 0"):
            await service.update(id=pending.id, data=PaymentUpdateSchema(pay_amt=-100))

    async def test_cannot_confirm_payment_on_refunded_bill(self, db, auth: AuthSchema) -> None:
        """账单先退款、流水后确认 —— 更新路径也要看账单状态。"""
        bill = await self._bill(db, auth)
        service = PaymentService(auth, db)
        pending = await service.create(
            data=self._payload(pay_amt=100, trade_no="T-PENDING", status=0)
        )
        await BillService(auth, db).update(
            id=bill.id,
            data=BillUpdateSchema(pay_status=2, pay_time=datetime(2026, 1, 3, 10, 0)),
        )
        with pytest.raises(CustomException, match="已退款，不能继续收款"):
            await service.update(id=pending.id, data=PaymentUpdateSchema(status=1))


class TestSubsidy:
    def _payload(self, **kw) -> SubsidyCreateSchema:
        data = {
            "elder_id": "310101000001",
            "order_id": None,
            "subsidy_type": 1,
            "subsidy_month": "2026-01",
            "amount": 30000,
            "audit_status": 0,
        }
        data.update(kw)
        return SubsidyCreateSchema(**data)

    async def test_month_format(self, db, auth: AuthSchema) -> None:
        await make_community(db, auth)
        await make_elder(db, auth)
        with pytest.raises(CustomException, match="不是合法的 yyyy-MM"):
            await SubsidyService(auth, db).create(data=self._payload(subsidy_month="2026/01"))

    @pytest.mark.parametrize("month", ["2026-1", "26-01", "2026-13", "2026-00", ""])
    async def test_month_must_be_zero_padded(self, db, auth: AuthSchema, month: str) -> None:
        """``2026-1`` 与 ``2026-01`` 是两个字面量不同的键，不能都收。

        ``strptime("%Y-%m")`` 接受 ``"2026-1"``，于是同一个月能用两种写法各记
        一笔，月度唯一形同虚设 —— 所以这里按形状严格匹配，不做宽松解析。
        """
        await make_community(db, auth)
        await make_elder(db, auth)
        with pytest.raises(CustomException, match="不是合法的 yyyy-MM"):
            await SubsidyService(auth, db).create(data=self._payload(subsidy_month=month))

    async def test_month_format_rechecked_on_update(self, db, auth: AuthSchema) -> None:
        """更新改月份同样要过格式校验。"""
        await make_community(db, auth)
        await make_elder(db, auth)
        service = SubsidyService(auth, db)
        created = await service.create(data=self._payload())
        with pytest.raises(CustomException, match="不是合法的 yyyy-MM"):
            await service.update(id=created.id, data=SubsidyUpdateSchema(subsidy_month="2026-2"))

    async def test_negative_amount_rejected_on_update(self, db, auth: AuthSchema) -> None:
        """把金额改成负数等于让台账冲抵财政款 —— 更新路径要拦。"""
        await make_community(db, auth)
        await make_elder(db, auth)
        service = SubsidyService(auth, db)
        created = await service.create(data=self._payload())
        with pytest.raises(CustomException, match="不能为负数"):
            await service.update(id=created.id, data=SubsidyUpdateSchema(amount=-1))

    async def test_auditing_by_patch_cannot_bypass_monthly_duplicate(
        self, db, auth: AuthSchema
    ) -> None:
        """先存待审、再 PATCH 成已审 —— 月度判重同样要在这一刻拦一次。

        创建时判重只在 ``audit_status=1`` 时生效，所以「已审一笔 + 待审一笔」
        能并存；若更新路径不再判一次，把待审那笔改成已审核就等于同月重复拨付。
        """
        await make_community(db, auth)
        await make_elder(db, auth)
        service = SubsidyService(auth, db)
        await service.create(data=self._payload(
            audit_status=1, auditor="某审核员", audit_time=datetime(2026, 1, 5, 9, 0)
        ))
        pending = await service.create(data=self._payload())
        audited = {"audit_status": 1, "auditor": "某审核员", "audit_time": datetime(2026, 1, 5, 9, 0)}
        with pytest.raises(CustomException, match="补贴已存在"):
            await service.update(id=pending.id, data=SubsidyUpdateSchema(**audited))

    async def test_audit_fields_coherent(self, db, auth: AuthSchema) -> None:
        await make_community(db, auth)
        await make_elder(db, auth)
        service = SubsidyService(auth, db)
        with pytest.raises(CustomException, match="必须有审核人与审核时间"):
            await service.create(data=self._payload(audit_status=1))
        with pytest.raises(CustomException, match="不应有审核人与审核时间"):
            await service.create(data=self._payload(audit_status=0, auditor="某审核员"))

    async def test_amount_must_match_order(self, db, auth: AuthSchema) -> None:
        """V05：关联工单时，补贴金额必须与工单补贴额相等（工单补贴 1080 分）。"""
        ids, order = await _completed_order(db, auth)
        with pytest.raises(CustomException, match="与工单补贴额 1080 不一致"):
            await SubsidyService(auth, db).create(
                data=self._payload(order_id=order.order_id, amount=30000, subsidy_type=2)
            )
        created = await SubsidyService(auth, db).create(
            data=self._payload(order_id=order.order_id, amount=1080, subsidy_type=2)
        )
        assert created.amount == 1080

    async def test_monthly_duplicate_for_means_tested_types(self, db, auth: AuthSchema) -> None:
        await make_community(db, auth)
        await make_elder(db, auth)
        service = SubsidyService(auth, db)
        audited = {"audit_status": 1, "auditor": "某审核员", "audit_time": datetime(2026, 1, 5, 9, 0)}
        await service.create(data=self._payload(**audited))
        with pytest.raises(CustomException, match="补贴已存在"):
            await service.create(data=self._payload(**audited))

    async def test_disability_care_may_repeat_monthly(self, db, auth: AuthSchema) -> None:
        """失能护理按次发放，同月多笔是正常业务。"""
        await make_community(db, auth)
        await make_elder(db, auth)
        service = SubsidyService(auth, db)
        audited = {"audit_status": 1, "auditor": "某审核员", "audit_time": datetime(2026, 1, 5, 9, 0)}
        await service.create(data=self._payload(subsidy_type=2, **audited))
        await service.create(data=self._payload(subsidy_type=2, **audited))

    async def test_audited_amount_is_immutable(self, db, auth: AuthSchema) -> None:
        await make_community(db, auth)
        await make_elder(db, auth)
        service = SubsidyService(auth, db)
        created = await service.create(data=self._payload(
            audit_status=1, auditor="某审核员", audit_time=datetime(2026, 1, 5, 9, 0)
        ))
        with pytest.raises(CustomException, match="不能修改金额"):
            await service.update(id=created.id, data=SubsidyUpdateSchema(amount=50000))


# ══════════════════════════════════════════════════════════════════
# 十二、投诉 / 回访 / 信用 / 巡检
# ══════════════════════════════════════════════════════════════════


class TestComplaint:
    def _payload(self, **kw) -> ComplaintCreateSchema:
        data = {
            "complaint_id": "CP202601000001",
            "order_id": None,
            "elder_id": "310101000001",
            "complaint_type": 2,
            "content": "护理员迟到一小时",
            "channel": 1,
            "status": 0,
        }
        data.update(kw)
        return ComplaintCreateSchema(**data)

    async def test_initial_status_must_be_pending(self, db, auth: AuthSchema) -> None:
        await make_community(db, auth)
        await make_elder(db, auth)
        with pytest.raises(CustomException, match="只能为待受理"):
            await ComplaintService(auth, db).create(data=self._payload(status=1))

    async def test_initial_must_not_have_handle_fields(self, db, auth: AuthSchema) -> None:
        await make_community(db, auth)
        await make_elder(db, auth)
        with pytest.raises(CustomException, match="不应带处理人"):
            await ComplaintService(auth, db).create(data=self._payload(handler="某客服"))

    async def test_state_machine_and_close_requirements(self, db, auth: AuthSchema) -> None:
        await make_community(db, auth)
        await make_elder(db, auth)
        service = ComplaintService(auth, db)
        created = await service.create(data=self._payload())

        updated = await service.update(id=created.id, data=ComplaintUpdateSchema(status=1))
        assert updated.status == 1

        with pytest.raises(CustomException, match="必须填写处理结果"):
            await service.update(id=created.id, data=ComplaintUpdateSchema(status=2))
        closed = await service.update(
            id=created.id,
            data=ComplaintUpdateSchema(
                status=2, handle_result="已致电解释并补偿", handle_time=datetime(2026, 1, 4, 10, 0)
            ),
        )
        assert closed.status == 2

        with pytest.raises(CustomException, match="终态"):
            await service.update(id=created.id, data=ComplaintUpdateSchema(status=1))

    async def test_order_owner_must_match(self, db, auth: AuthSchema) -> None:
        ids, order = await _completed_order(db, auth)
        await make_elder(db, auth, elder_id="310101000002", seq=2)
        with pytest.raises(CustomException, match="与工单老人"):
            await ComplaintService(auth, db).create(
                data=self._payload(order_id=order.order_id, elder_id="310101000002")
            )

    async def test_close_without_handle_time_rejected(self, db, auth: AuthSchema) -> None:
        """办结时处理结果与处理时间缺一不可 —— 只填结果也要拦。"""
        await make_community(db, auth)
        await make_elder(db, auth)
        service = ComplaintService(auth, db)
        created = await service.create(data=self._payload())
        await service.update(id=created.id, data=ComplaintUpdateSchema(status=1))
        with pytest.raises(CustomException, match="必须填写处理时间"):
            await service.update(
                id=created.id, data=ComplaintUpdateSchema(status=2, handle_result="已处理")
            )

    async def test_update_order_must_still_belong_to_elder(self, db, auth: AuthSchema) -> None:
        """更新时挂上的工单同样要属于该投诉的老人。"""
        ids, order = await _completed_order(db, auth)
        await make_elder(db, auth, elder_id="310101000002", seq=2)
        service = ComplaintService(auth, db)
        created = await service.create(data=self._payload(elder_id="310101000002"))
        with pytest.raises(CustomException, match="与工单老人"):
            await service.update(
                id=created.id, data=ComplaintUpdateSchema(order_id=order.order_id)
            )

    async def test_update_elder_must_still_match_order(self, db, auth: AuthSchema) -> None:
        """反向的换人：工单不动、把投诉的老人换掉，同样要重查归属。

        只查「换了工单」这一侧的话，换老人就能绕过同一道检查。
        """
        ids, order = await _completed_order(db, auth)
        await make_elder(db, auth, elder_id="310101000002", seq=2)
        service = ComplaintService(auth, db)
        created = await service.create(data=self._payload(order_id=order.order_id))
        with pytest.raises(CustomException, match="与工单老人"):
            await service.update(
                id=created.id, data=ComplaintUpdateSchema(elder_id="310101000002")
            )


class TestVisit:
    async def test_visit_time_not_before_plan(self, db, auth: AuthSchema) -> None:
        ids, order = await _completed_order(db, auth)
        with pytest.raises(CustomException, match="早于工单计划时间"):
            await VisitService(auth, db).create(data=VisitCreateSchema(
                order_id=order.order_id, elder_id="310101000001", visit_type=1,
                visit_time=PLAN - timedelta(days=1),
            ))

    async def test_satisfaction_bounds_allow_none(self, db, auth: AuthSchema) -> None:
        ids, order = await _completed_order(db, auth)
        service = VisitService(auth, db)
        created = await service.create(data=VisitCreateSchema(
            order_id=order.order_id, elder_id="310101000001", visit_type=1, visit_time=END,
        ))
        assert created.satisfaction is None
        with pytest.raises(CustomException, match="超出 1—5"):
            await service.update(id=created.id, data=VisitUpdateSchema(satisfaction=6))

    async def test_elder_must_match_order(self, db, auth: AuthSchema) -> None:
        ids, order = await _completed_order(db, auth)
        await make_elder(db, auth, elder_id="310101000002", seq=2)
        with pytest.raises(CustomException, match="与工单老人"):
            await VisitService(auth, db).create(data=VisitCreateSchema(
                order_id=order.order_id, elder_id="310101000002", visit_type=1, visit_time=END,
            ))

    async def test_update_visit_time_rechecks_plan_time(self, db, auth: AuthSchema) -> None:
        """改回访时间同样要重跑「不早于计划时间」—— 部分更新下的第二次校验。"""
        ids, order = await _completed_order(db, auth)
        service = VisitService(auth, db)
        created = await service.create(data=VisitCreateSchema(
            order_id=order.order_id, elder_id="310101000001", visit_type=1, visit_time=END,
        ))
        with pytest.raises(CustomException, match="早于工单计划时间"):
            await service.update(
                id=created.id,
                data=VisitUpdateSchema(visit_time=PLAN - timedelta(days=1)),
            )
        moved = await service.update(
            id=created.id, data=VisitUpdateSchema(visit_time=END + timedelta(hours=1))
        )
        assert moved.visit_time == END + timedelta(hours=1)

    async def test_update_elder_must_still_match_order(self, db, auth: AuthSchema) -> None:
        """把回访记录改挂到另一位老人名下要拦 —— 换人一侧的同一道勾稽。"""
        ids, order = await _completed_order(db, auth)
        await make_elder(db, auth, elder_id="310101000002", seq=2)
        service = VisitService(auth, db)
        created = await service.create(data=VisitCreateSchema(
            order_id=order.order_id, elder_id="310101000001", visit_type=1, visit_time=END,
        ))
        with pytest.raises(CustomException, match="与工单老人"):
            await service.update(
                id=created.id, data=VisitUpdateSchema(elder_id="310101000002")
            )


class TestCredit:
    def _payload(self, **kw) -> CreditCreateSchema:
        data = {
            "provider_id": "P00310001",
            "quarter": "2026Q1",
            "score": 88,
            "order_count": 120,
            "complaint_count": 3,
            "on_time_rate": Decimal("97.50"),
        }
        data.update(kw)
        return CreditCreateSchema(**data)

    async def test_quarter_format(self, db, auth: AuthSchema) -> None:
        await make_provider(db, auth)
        with pytest.raises(CustomException, match="应为 yyyyQ1—Q4"):
            await CreditService(auth, db).create(data=self._payload(quarter="2026Q5"))

    async def test_score_and_rate_bounds(self, db, auth: AuthSchema) -> None:
        await make_provider(db, auth)
        service = CreditService(auth, db)
        with pytest.raises(CustomException, match="信用分"):
            await service.create(data=self._payload(score=101))
        with pytest.raises(CustomException, match="准时率"):
            await service.create(data=self._payload(on_time_rate=Decimal("120.00")))

    async def test_provider_quarter_unique(self, db, auth: AuthSchema) -> None:
        await make_provider(db, auth)
        service = CreditService(auth, db)
        await service.create(data=self._payload())
        with pytest.raises(CustomException, match="信用记录已存在"):
            await service.create(data=self._payload())

    async def test_update_to_colliding_quarter_rejected(self, db, auth: AuthSchema) -> None:
        """把季度改到同服务商已存在的季度要拦下。"""
        await make_provider(db, auth)
        service = CreditService(auth, db)
        await service.create(data=self._payload(quarter="2026Q1"))
        other = await service.create(data=self._payload(quarter="2026Q2"))
        row = await service.crud.get(provider_id="P00310001", quarter="2026Q2")
        with pytest.raises(CustomException, match="2026Q1 信用记录已存在"):
            await service.update(id=row.id, data=CreditUpdateSchema(quarter="2026Q1"))
        assert other.quarter == "2026Q2"

    async def test_update_to_free_quarter_allowed(self, db, auth: AuthSchema) -> None:
        """改到没人用的季度可以落库 —— 唯一性检查不能误伤正常改版。"""
        await make_provider(db, auth)
        service = CreditService(auth, db)
        await service.create(data=self._payload(quarter="2026Q1"))
        row = await service.crud.get(provider_id="P00310001", quarter="2026Q1")
        updated = await service.update(id=row.id, data=CreditUpdateSchema(quarter="2026Q3"))
        assert updated.quarter == "2026Q3"

    async def test_update_provider_conflict_detected(self, db, auth: AuthSchema) -> None:
        """只换服务商、季度不变，也可能撞上目标服务商的同季度记录。

        唯一键是 (服务商, 季度)，所以「换哪一维」都要按**组合**重查一次。
        """
        await make_provider(db, auth)
        await make_provider(db, auth, provider_id="P00310002", license_no="LIC-P00310002")
        service = CreditService(auth, db)
        await service.create(data=self._payload(provider_id="P00310001", quarter="2026Q1"))
        other = await service.create(
            data=self._payload(provider_id="P00310002", quarter="2026Q1")
        )
        with pytest.raises(CustomException, match="P00310001 的 2026Q1 信用记录已存在"):
            await service.update(id=other.id, data=CreditUpdateSchema(provider_id="P00310001"))

    async def test_update_to_free_provider_allowed(self, db, auth: AuthSchema) -> None:
        """换到没有该季度记录的服务商可以落库 —— 上一条的反向对照。"""
        await make_provider(db, auth)
        await make_provider(db, auth, provider_id="P00310002", license_no="LIC-P00310002")
        service = CreditService(auth, db)
        await service.create(data=self._payload(provider_id="P00310001", quarter="2026Q1"))
        other = await service.create(
            data=self._payload(provider_id="P00310002", quarter="2026Q2")
        )
        moved = await service.update(id=other.id, data=CreditUpdateSchema(provider_id="P00310001"))
        assert moved.provider_id == "P00310001"


class TestSupervision:
    def _payload(self, **kw) -> SupervisionCreateSchema:
        data = {
            "provider_id": "P00310001",
            "check_type": 1,
            "check_date": "2026-01-10",
            "inspector": "督查员",
            "result": 0,
            "status": 2,
        }
        data.update(kw)
        return SupervisionCreateSchema(**data)

    async def test_failed_check_requires_rectify_date_and_issue(self, db, auth: AuthSchema) -> None:
        await make_provider(db, auth)
        service = SupervisionService(auth, db)
        with pytest.raises(CustomException, match="必须设定整改期限"):
            await service.create(data=self._payload(result=2, status=1, issue_desc="记录缺失"))
        with pytest.raises(CustomException, match="必须填写问题描述"):
            await service.create(data=self._payload(result=2, status=1, rectify_date="2026-02-01"))

    async def test_passed_check_must_not_enter_rectify(self, db, auth: AuthSchema) -> None:
        await make_provider(db, auth)
        with pytest.raises(CustomException, match="不应进入整改流程"):
            await SupervisionService(auth, db).create(data=self._payload(result=0, status=1))

    async def test_closed_check_requires_rectify_date(self, db, auth: AuthSchema) -> None:
        await make_provider(db, auth)
        service = SupervisionService(auth, db)
        created = await service.create(data=self._payload(
            result=1, status=1, rectify_date="2026-02-01", issue_desc="台账不全"
        ))
        with pytest.raises(CustomException, match="必须有整改期限"):
            await service.update(
                id=created.id,
                data=SupervisionUpdateSchema(status=2, rectify_date=None),
            )

    async def test_passed_check_may_close_without_rectify_date(self, db, auth: AuthSchema) -> None:
        """合格的检查「闭环」是归档，不是整改，不该强制填整改期限。

        把 ``result == 0`` 一律拦在整改流程外，会把「合格且已归档」这种正常
        录入也判成违规；只有结论需要整改时，闭环才必须能算出及时率。
        """
        await make_provider(db, auth)
        created = await SupervisionService(auth, db).create(
            data=self._payload(result=0, status=2)
        )
        assert created.status == 2
        assert created.rectify_date is None

    async def test_basically_qualified_may_be_archived(self, db, auth: AuthSchema) -> None:
        """「基本合格」属于需要整改的结论，同样可以带着整改期限归档。"""
        await make_provider(db, auth)
        created = await SupervisionService(auth, db).create(
            data=self._payload(result=1, status=2, rectify_date="2026-02-01", issue_desc="台账不全")
        )
        assert created.result == 1
        assert created.status == 2
