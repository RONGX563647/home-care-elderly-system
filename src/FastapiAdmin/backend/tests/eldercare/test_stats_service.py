"""统计报表服务测试 —— 四条只读聚合口径的服务层验证。

测什么
======
统计模块不写库、不产生业务数据，风险集中在**口径**而不是约束：

1. **空库不崩。** ``sum()`` 在无行时返回 ``NULL``，直接 ``int()`` 会抛
   ``TypeError`` —— 这是聚合接口上线后最常出现的 500，先在空库上钉死。
2. **边界算对。** 「近 7 天」的日界、「本月」的月界都按 ``settings.TIMEZONE``
   的本地日历切分，再用 UTC naive 去过滤；差一小时就会把整条白班算到昨天。
3. **排除项不漏。** 取消（9）与未派单（``provider_id`` 为空）的工单不应
   进结算；已软删除的老人/护理员不应出现在总览里。
4. **对账真能发现差异。** 服务层的写入校验会拦住大多数脏数据，所以差异数据
   直接用 ORM 插入绕过校验 —— 对账接口存在的意义正是「假设库里已经有脏数据」。

写法约定与 ``test_service_rules.py`` 一致：上游依赖走 ``factories``，只对
本模块关心的规则做断言；负向用例与正向用例成对出现。
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest
from factories import make_caregiver, make_community, make_elder, make_provider

from app.config.setting import settings
from app.core.base_schema import AuthSchema
from app.core.exceptions import CustomException
from app.modules.eldercare.alert.model import AlertModel
from app.modules.eldercare.bill.model import BillModel
from app.modules.eldercare.order.model import OrderModel
from app.modules.eldercare.payment.model import PaymentModel
from app.modules.eldercare.service_item.model import ServiceItemModel
from app.modules.eldercare.stats.service import StatsService
from app.modules.eldercare.subsidy.model import SubsidyModel

TZ = ZoneInfo(settings.TIMEZONE)


def _local_ts(year: int, month: int, day: int, hour: int = 10) -> datetime:
    """本地日历时间 → naive UTC（与 ``StatsService._local_bounds`` 同一口径）。

    模型在 SQLite 上按 naive 存 UTC，直接塞本地时间会让「今天」的工单落到
    昨天 —— 测试本身就会把这个偏差再放大一次，所以插入数据也必须走同一套换算。
    """
    return datetime(year, month, day, hour, tzinfo=TZ).astimezone(UTC).replace(tzinfo=None)


def _order(
    order_id: str,
    *,
    status: int = 4,
    provider_id: str | None = "P00310001",
    item_id: str = "SI000001",
    plan_time: datetime | None = None,
    amount: int = 1800,
    subsidy_amount: int = 1080,
    self_amount: int = 720,
    is_deleted: bool = False,
) -> OrderModel:
    """直接构造工单 ORM 行（绕过状态机，用于造统计口径的样本）。"""
    return OrderModel(
        order_id=order_id,
        elder_id="310101000001",
        item_id=item_id,
        provider_id=provider_id,
        plan_time=plan_time or datetime(2026, 1, 2, 9, 0),
        status=status,
        amount=amount,
        subsidy_amount=subsidy_amount,
        self_amount=self_amount,
        source=1,
        is_deleted=is_deleted,
    )


def _bill(
    bill_id: str,
    order_id: str,
    *,
    total_amt: int = 1800,
    subsidy_amt: int = 1080,
    self_amt: int = 720,
    pay_status: int = 0,
) -> BillModel:
    return BillModel(
        bill_id=bill_id,
        order_id=order_id,
        elder_id="310101000001",
        total_amt=total_amt,
        subsidy_amt=subsidy_amt,
        self_amt=self_amt,
        pay_status=pay_status,
        pay_time=datetime(2026, 1, 3, 10, 0) if pay_status in (1, 2) else None,
    )


def _alert(
    alert_id: str,
    *,
    level: int = 4,
    trigger_time: datetime,
    resp_time: datetime | None = None,
    status: int = 0,
) -> AlertModel:
    return AlertModel(
        alert_id=alert_id,
        elder_id="310101000001",
        alert_type=1,
        alert_level=level,
        trigger_time=trigger_time,
        resp_time=resp_time,
        handler="李网格" if resp_time else None,
        status=status,
    )


async def _flush(db, *rows) -> None:
    db.add_all(rows)
    await db.flush()


# ══════════════════════════════════════════════════════════════════
# 一、总览
# ══════════════════════════════════════════════════════════════════


class TestOverview:
    async def test_empty_db_returns_zeros_without_crashing(self, db, auth: AuthSchema) -> None:
        """空库是 ``sum(None)`` 的直接杀手：所有合计都必须落到 0 而不是抛异常。"""
        result = await StatsService(auth, db).overview()

        assert result.today == StatsService._today().isoformat()
        assert (result.elder.total, result.elder.in_service) == (0, 0)
        assert (result.order.total, result.order.unpaid) == (0, 0)
        assert result.order.by_status == []
        assert (result.alert.total, result.alert.open, result.alert.overtime) == (0, 0, 0)
        assert (result.caregiver.total, result.caregiver.on_duty) == (0, 0)
        assert (result.provider.total, result.provider.active) == (0, 0)
        assert result.pending_settle == 0
        assert len(result.week.labels) == 7
        assert result.week.counts == [0] * 7

    async def test_counts_by_status_alert_and_duty(self, db, auth: AuthSchema) -> None:
        """总览各卡片的基本口径：软删除不计、在服务/在岗/在营按状态值挑选。"""
        await make_community(db, auth)
        await make_elder(db, auth, service_status=1)  # 在服务
        await make_elder(db, auth, elder_id="310101000002", seq=2, service_status=2)  # 暂停
        await make_provider(db, auth, status=0)  # 在营
        await make_provider(db, auth, provider_id="P00310002", status=1)  # 暂停
        await make_caregiver(db, auth, work_status=0)  # 空闲 → 在岗
        await make_caregiver(db, auth, caregiver_id="C003100002", name="赵六", work_status=2)  # 休假

        now = datetime.now(UTC).replace(tzinfo=None)
        await _flush(
            db,
            _order("O1", status=0, provider_id=None),
            _order("O2", status=4),
            _order("O3", status=4),
            _order("O4", status=9),
            _order("O5", status=4, is_deleted=True),  # 软删除不应计入
            # 等级 4 的 SLA 是 5 分钟：10 分钟未响应即超时
            _alert("A1", level=4, trigger_time=now - timedelta(minutes=10), status=0),
            # 等级 1 的 SLA 是 120 分钟：10 分钟远未超时
            _alert("A2", level=1, trigger_time=now - timedelta(minutes=10), status=1),
            # 已处置的预警不算 open，也不参与超时统计
            _alert("A3", level=4, trigger_time=now - timedelta(hours=1), status=2),
        )

        result = await StatsService(auth, db).overview()

        assert (result.elder.total, result.elder.in_service) == (2, 1)
        assert (result.order.total, result.order.unpaid) == (4, 2)
        assert [(row.status, row.count) for row in result.order.by_status] == [(0, 1), (4, 2), (9, 1)]
        assert [row.label for row in result.order.by_status] == ["待派", "完成", "取消"]
        assert (result.alert.total, result.alert.open, result.alert.overtime) == (3, 2, 1)
        assert (result.caregiver.total, result.caregiver.on_duty) == (2, 1)
        assert (result.provider.total, result.provider.active) == (2, 1)
        assert result.pending_settle == 2

    async def test_week_has_seven_labels_and_counts_the_right_day(self, db, auth: AuthSchema) -> None:
        """近 7 天必须是「含今天在内的 7 个自然日」，且按本地日分桶。"""
        today = StatsService._today()
        three_days_ago = today - timedelta(days=3)
        eight_days_ago = today - timedelta(days=8)

        await _flush(
            db,
            _order("O1", plan_time=datetime(today.year, today.month, today.day, 10, tzinfo=TZ).astimezone(UTC).replace(tzinfo=None)),
            _order(
                "O2",
                plan_time=datetime(three_days_ago.year, three_days_ago.month, three_days_ago.day, 10, tzinfo=TZ)
                .astimezone(UTC)
                .replace(tzinfo=None),
            ),
            # 窗口之外的工单不能落进任何一个桶
            _order(
                "O3",
                plan_time=datetime(eight_days_ago.year, eight_days_ago.month, eight_days_ago.day, 10, tzinfo=TZ)
                .astimezone(UTC)
                .replace(tzinfo=None),
            ),
        )

        week = (await StatsService(auth, db).overview()).week

        assert len(week.labels) == 7
        assert week.labels[-1] == today.strftime("%m-%d")
        assert week.labels[0] == (today - timedelta(days=6)).strftime("%m-%d")
        assert week.counts[-1] == 1
        assert week.counts[3] == 1, "3 天前应落在倒数第 4 个桶"
        assert sum(week.counts) == 2, "8 天前的工单不应计入窗口"


# ══════════════════════════════════════════════════════════════════
# 二、月度结算
# ══════════════════════════════════════════════════════════════════


class TestSettle:
    async def test_rows_sum_to_totals_and_exclude_cancelled_and_unassigned(self, db, auth: AuthSchema) -> None:
        today = StatsService._today()
        plan = _local_ts(today.year, today.month, 1)
        month = today.strftime("%Y-%m")

        await _flush(
            db,
            _order("O1", status=4, provider_id="P1", plan_time=plan, amount=1000, subsidy_amount=600, self_amount=400),
            _order("O2", status=5, provider_id="P2", plan_time=plan, amount=2000, subsidy_amount=1200, self_amount=800),
            _order("O3", status=9, provider_id="P1", plan_time=plan, amount=3000, subsidy_amount=1800, self_amount=1200),
            _order("O4", status=4, provider_id=None, plan_time=plan, amount=4000, subsidy_amount=2400, self_amount=1600),
        )

        result = await StatsService(auth, db).settle(month)

        assert result.month == month
        assert {row.provider_id for row in result.rows} == {"P1", "P2"}, "取消单与未派单不得进结算"
        assert result.totals.orders == 2
        assert result.totals.amount == 3000
        assert result.totals.subsidy == 1800
        assert result.totals.self == 1200
        # 行合计必须与总计逐项相等，否则页头与表格对不上
        assert result.totals.orders == sum(row.orders for row in result.rows)
        assert result.totals.amount == sum(row.amount for row in result.rows)
        assert [row.provider_id for row in result.rows] == ["P2", "P1"], "按金额降序"

    async def test_status_derivation_covers_all_three_outcomes(self, db, auth: AuthSchema) -> None:
        """已付→已对账、未付→待对账、退款→差异挂起（退款优先级最高）。"""
        today = StatsService._today()
        plan = _local_ts(today.year, today.month, 1)
        month = today.strftime("%Y-%m")

        await _flush(
            db,
            _order("O1", provider_id="P1", plan_time=plan, amount=1800),
            _order("O2", provider_id="P2", plan_time=plan, amount=2000),
            _order("O3", provider_id="P3", plan_time=plan, amount=500),
            _order("O4", provider_id="P3", plan_time=plan, amount=600),
            _bill("B1", "O1", pay_status=1),
            _bill("B2", "O2", pay_status=0),
            _bill("B3", "O3", total_amt=500, subsidy_amt=300, self_amt=200, pay_status=2),
            # P3 另有一张未付账单：差异挂起必须压过「待对账」
            _bill("B4", "O4", total_amt=600, subsidy_amt=400, self_amt=200, pay_status=0),
        )

        rows = {row.provider_id: row for row in (await StatsService(auth, db).settle(month)).rows}

        assert rows["P1"].status == "已对账"
        assert rows["P2"].status == "待对账"
        assert rows["P3"].status == "差异挂起"

    async def test_refund_from_another_month_still_suspends(self, db, auth: AuthSchema) -> None:
        """退款不按账期截断：上月退款、本月照常结算等于把差异越推越远。"""
        plan = _local_ts(2026, 3, 1)
        last_month = _local_ts(2026, 2, 1)
        await _flush(
            db,
            _order("O1", provider_id="P1", plan_time=plan),
            _order("O2", provider_id="P1", plan_time=last_month),
            _bill("B1", "O1", pay_status=1),
            _bill("B2", "O2", pay_status=2),  # 二月退款
        )

        rows = {row.provider_id: row for row in (await StatsService(auth, db).settle("2026-03")).rows}

        assert rows["P1"].status == "差异挂起"

    @pytest.mark.parametrize("month", ["2026-1", "2026-13", ""])
    async def test_month_validation_rejects_loose_formats(self, db, auth: AuthSchema, month: str) -> None:
        """``strptime`` 会放过 ``2026-1``；按月对账的键必须是严格的 ``yyyy-MM``。"""
        with pytest.raises(CustomException, match="月份 month 必须为 yyyy-MM"):
            await StatsService(auth, db).settle(month)

    async def test_month_validation_also_applies_to_reconcile(self, db, auth: AuthSchema) -> None:
        with pytest.raises(CustomException, match="月份 month 必须为 yyyy-MM"):
            await StatsService(auth, db).reconcile("2026-1")


# ══════════════════════════════════════════════════════════════════
# 三、月度对账
# ══════════════════════════════════════════════════════════════════


def _checks_by_key(result) -> dict[str, object]:
    return {check.key: check for check in result.checks}


class TestReconcile:
    async def test_order_amount_discrepancy_detected(self, db, auth: AuthSchema) -> None:
        """工单三列不勾稽（绕过库层 CHECK 与 Service 校验）。"""
        await _flush(db, _order("O1", plan_time=_local_ts(2026, 3, 1), amount=1801, self_amount=720))

        result = await StatsService(auth, db).reconcile("2026-03")
        check = _checks_by_key(result)["order_amount"]

        assert (check.total, check.passed, check.failed, check.ok) == (1, 0, 1, False)
        [row] = result.discrepancies
        assert row.kind == "order_amount"
        assert row.order_id == "O1"
        assert (row.expected, row.actual) == (1800, 1801)

    async def test_bill_vs_order_discrepancy_detected(self, db, auth: AuthSchema) -> None:
        await _flush(
            db,
            _order("O1", plan_time=_local_ts(2026, 3, 1)),
            _bill("B1", "O1", total_amt=999, subsidy_amt=999, self_amt=0),
        )

        result = await StatsService(auth, db).reconcile("2026-03")
        check = _checks_by_key(result)["bill_vs_order"]

        assert (check.total, check.failed, check.ok) == (1, 1, False)
        [row] = [item for item in result.discrepancies if item.kind == "bill_vs_order"]
        assert (row.order_id, row.bill_id) == ("O1", "B1")
        assert (row.expected, row.actual) == (1800, 999)

    async def test_payment_vs_bill_discrepancy_detected(self, db, auth: AuthSchema) -> None:
        """成功流水合计与已付账单自费额不一致（少收 20 分）。"""
        await _flush(
            db,
            _order("O1", plan_time=_local_ts(2026, 3, 1)),
            _bill("B1", "O1", pay_status=1),
            PaymentModel(
                bill_id="B1",
                pay_channel=2,
                pay_amt=700,
                trade_no="T1",
                pay_time=datetime(2026, 3, 2, 10, 0),
                status=1,
            ),
        )

        result = await StatsService(auth, db).reconcile("2026-03")
        check = _checks_by_key(result)["payment_vs_bill"]

        assert (check.total, check.failed, check.ok) == (1, 1, False)
        [row] = [item for item in result.discrepancies if item.kind == "payment_vs_bill"]
        assert (row.order_id, row.bill_id) == ("O1", "B1")
        assert (row.expected, row.actual) == (720, 700)

    async def test_subsidy_vs_order_discrepancy_detected(self, db, auth: AuthSchema) -> None:
        await _flush(
            db,
            _order("O1", plan_time=_local_ts(2026, 3, 1)),
            SubsidyModel(
                elder_id="310101000001",
                order_id="O1",
                subsidy_type=2,
                subsidy_month="2026-03",
                amount=1000,
                audit_status=0,
            ),
        )

        result = await StatsService(auth, db).reconcile("2026-03")
        check = _checks_by_key(result)["subsidy_vs_order"]

        assert (check.total, check.failed, check.ok) == (1, 1, False)
        [row] = [item for item in result.discrepancies if item.kind == "subsidy_vs_order"]
        assert row.order_id == "O1"
        assert (row.expected, row.actual) == (1080, 1000)

    async def test_consistent_data_passes_every_check(self, db, auth: AuthSchema) -> None:
        await _flush(
            db,
            _order("O1", plan_time=_local_ts(2026, 3, 1)),
            _bill("B1", "O1", pay_status=1),
            PaymentModel(
                bill_id="B1",
                pay_channel=2,
                pay_amt=720,
                trade_no="T1",
                pay_time=datetime(2026, 3, 2, 10, 0),
                status=1,
            ),
            SubsidyModel(
                elder_id="310101000001",
                order_id="O1",
                subsidy_type=2,
                subsidy_month="2026-03",
                amount=1080,
                audit_status=0,
            ),
        )

        result = await StatsService(auth, db).reconcile("2026-03")

        assert result.discrepancies == []
        assert all(check.ok for check in result.checks)
        assert {check.key: check.failed for check in result.checks} == {
            "order_amount": 0,
            "bill_vs_order": 0,
            "payment_vs_bill": 0,
            "subsidy_vs_order": 0,
        }
        assert _checks_by_key(result)["bill_vs_order"].total == 1
        assert _checks_by_key(result)["payment_vs_bill"].total == 1
        assert _checks_by_key(result)["subsidy_vs_order"].total == 1

    async def test_month_without_data_is_all_zero_and_ok(self, db, auth: AuthSchema) -> None:
        result = await StatsService(auth, db).reconcile("2020-02")

        assert result.discrepancies == []
        assert len(result.checks) == 4
        for check in result.checks:
            assert (check.total, check.passed, check.failed, check.ok) == (0, 0, 0, True)

    async def test_discrepancies_are_capped(self, db, auth: AuthSchema) -> None:
        """差异明细是定位入口而非导出通道，最多返回 50 条。"""
        await _flush(
            db,
            *[
                _order(
                    f"O{index:02d}",
                    plan_time=_local_ts(2026, 3, 1),
                    amount=1801,
                    subsidy_amount=1080,
                    self_amount=720,
                )
                for index in range(55)
            ],
        )

        result = await StatsService(auth, db).reconcile("2026-03")

        assert len(result.discrepancies) == 50
        assert _checks_by_key(result)["order_amount"].failed == 55
        assert {row.kind for row in result.discrepancies} == {"order_amount"}


# ══════════════════════════════════════════════════════════════════
# 四、区间报表
# ══════════════════════════════════════════════════════════════════


class TestReport:
    async def test_default_range_covers_current_month(self, db, auth: AuthSchema) -> None:
        today = StatsService._today()
        last_month_end = today.replace(day=1) - timedelta(days=1)
        await _flush(
            db,
            _order("O1", plan_time=_local_ts(today.year, today.month, today.day)),
            _order(
                "O2",
                plan_time=_local_ts(last_month_end.year, last_month_end.month, last_month_end.day),
            ),
        )

        result = await StatsService(auth, db).report()

        assert result.start == today.replace(day=1).isoformat()
        assert result.end == today.isoformat()
        assert result.order.total == 1
        assert [bucket.month for bucket in result.months] == [today.strftime("%Y-%m")]

    async def test_groups_by_six_categories(self, db, auth: AuthSchema) -> None:
        today = StatsService._today()
        plan = _local_ts(today.year, today.month, today.day)
        items = [
            ServiceItemModel(
                item_id=f"SI{index:06d}",
                item_name=f"项目{index}",
                category=index,
                unit="次",
                duration=60,
                price=1000,
                subsidy_ratio=Decimal("0.50"),
                status=0,
            )
            for index in range(1, 7)
        ]
        orders = [
            _order(f"O{index}", item_id=f"SI{index:06d}", provider_id=None, plan_time=plan, amount=1000, subsidy_amount=500, self_amount=500)
            for index in range(1, 7)
        ]
        await _flush(db, *items, *orders)

        result = await StatsService(auth, db).report()

        assert [row.category for row in result.order.by_category] == [1, 2, 3, 4, 5, 6]
        assert [row.label for row in result.order.by_category] == ["助餐", "助浴", "助洁", "助医", "助行", "助急"]
        assert all(row.count == 1 for row in result.order.by_category)
        assert result.order.total == 6
        assert result.order.amount == 6000

    async def test_avg_response_minutes_over_two_alerts(self, db, auth: AuthSchema) -> None:
        today = StatsService._today()
        trigger_a = _local_ts(today.year, today.month, today.day, 9)
        trigger_b = _local_ts(today.year, today.month, today.day, 10)
        await _flush(
            db,
            _alert("A1", level=1, trigger_time=trigger_a, resp_time=trigger_a + timedelta(minutes=2), status=1),
            _alert("A2", level=1, trigger_time=trigger_b, resp_time=trigger_b + timedelta(minutes=4), status=1),
            # 未响应不计入均值
            _alert("A3", level=1, trigger_time=trigger_b, status=0),
        )

        result = await StatsService(auth, db).report()

        assert result.alert.total == 3
        assert result.alert.avg_response_minutes == 3.0
        assert result.alert.overtime == 0

    async def test_provider_ranking_sorted_by_orders_then_score(self, db, auth: AuthSchema) -> None:
        today = StatsService._today()
        plan = _local_ts(today.year, today.month, today.day)
        await _flush(
            db,
            *[
                _order(f"O{index}", provider_id="P1", plan_time=plan)
                for index in range(1, 4)
            ],
            _order("O4", provider_id="P2", plan_time=plan),
            *[
                _provider_model(provider_id, score)
                for provider_id, score in (("P1", 80), ("P2", 99))
            ],
        )

        result = await StatsService(auth, db).report()

        assert [row.provider_id for row in result.provider] == ["P1", "P2"]
        assert result.provider[0].orders == 3
        assert result.provider[0].score == 80
        assert result.provider[1].score == 99

    async def test_start_after_end_is_rejected(self, db, auth: AuthSchema) -> None:
        with pytest.raises(CustomException, match="不能晚于"):
            await StatsService(auth, db).report(start=datetime(2026, 3, 10).date(), end=datetime(2026, 3, 1).date())


def _provider_model(provider_id: str, credit_score: int):
    """报表的服务商排行只需名称/信用分，直接构造行避免走完整的服务商校验链。"""
    from app.modules.eldercare.provider.model import ProviderModel

    return ProviderModel(
        provider_id=provider_id,
        provider_name=f"服务商{provider_id}",
        license_no=f"LIC-{provider_id}",
        service_scope="助餐、助浴、助洁",
        rating=Decimal("4.50"),
        credit_score=credit_score,
        status=0,
    )
