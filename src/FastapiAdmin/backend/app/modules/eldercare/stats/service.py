"""统计报表 —— 服务层。

为什么单独一个只读模块
======================
统计报表聚合的是**多张表**的数据（老人、工单、预警、护理员、服务商、账单、
支付、补贴），并不对应任何一张物理表。硬把它挂到某张表的 CRUD 上会得到
一个「既有 create/update、又只用来查报表」的四不像，也会让 MODELS 多出一个
不存在的模型。因此本模块不继承 ``EldercareService``：它没有 CRUD、没有业务码、
没有写入校验，只复用基类的 ``as_aware`` 处理时区安全的比较。

时区口径
========
库里统一存 UTC，而「今天」「本月」「近 7 天」都是运营人员按**本地日历**理解
的概念。因此所有日期边界先用 ``settings.TIMEZONE``（默认 Asia/Shanghai）算出
本地自然日，再换算成 UTC 去过滤；返回给前端的日期标签也按本地时区生成。
若直接用 UTC 日界，早上 8 点前录入的工单会被算到「昨天」，日终对账会凭空
差出一整个白班。
"""

import re
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.setting import settings
from app.core.base_schema import AuthSchema
from app.core.exceptions import CustomException
from app.modules.eldercare.alert.model import AlertModel
from app.modules.eldercare.alert.service import AlertService
from app.modules.eldercare.base.service import EldercareService
from app.modules.eldercare.bill.model import BillModel
from app.modules.eldercare.caregiver.model import CaregiverModel
from app.modules.eldercare.elder.model import ElderModel
from app.modules.eldercare.order.model import OrderModel
from app.modules.eldercare.payment.model import PaymentModel
from app.modules.eldercare.provider.model import ProviderModel
from app.modules.eldercare.service_item.model import ServiceItemModel
from app.modules.eldercare.subsidy.model import SubsidyModel

from .schema import (
    AlertOverviewSchema,
    CaregiverOverviewSchema,
    CategoryCountSchema,
    ElderOverviewSchema,
    OrderOverviewSchema,
    OverviewOutSchema,
    ProviderOverviewSchema,
    ReconcileCheckSchema,
    ReconcileDiscrepancySchema,
    ReconcileOutSchema,
    ReportAlertSchema,
    ReportMonthSchema,
    ReportOrderSchema,
    ReportOutSchema,
    ReportProviderSchema,
    SettleOutSchema,
    SettleRowSchema,
    SettleTotalsSchema,
    StatusCountSchema,
    WeekCountSchema,
)

_MONTH_RE = re.compile(r"\d{4}-(0[1-9]|1[0-2])")

#: 工单状态 → 中文名，与 ``OrderModel.status`` 注释逐值对应
ORDER_STATUS_LABELS: dict[int, str] = {
    0: "待派",
    1: "已派",
    2: "已接",
    3: "服务中",
    4: "完成",
    5: "已结算",
    9: "取消",
}

#: 六助分类 → 中文名，与 ``ServiceItemModel.category`` 注释逐值对应
CATEGORY_LABELS: dict[int, str] = {
    1: "助餐",
    2: "助浴",
    3: "助洁",
    4: "助医",
    5: "助行",
    6: "助急",
}

#: 对账差异明细的返回上限：差异可能成千上万条，接口是给运营定位问题用的，
#: 不是导出通道 —— 全量导出另有报表任务，这里只给「从哪条开始查」。
DISCREPANCY_LIMIT = 50


class StatsService:
    """统计报表服务。

    参数:
    - auth: 认证上下文（本模块只读，不参与数据权限过滤 —— 报表是全局口径）
    - db: 请求级异步会话
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        self.auth = auth
        self.db = db

    # ── 时区与日期边界 ────────────────────────────────────────────────

    @staticmethod
    def _tz() -> ZoneInfo:
        return ZoneInfo(settings.TIMEZONE)

    @classmethod
    def _today(cls) -> date:
        """本地日历上的今天。"""
        return datetime.now(cls._tz()).date()

    @classmethod
    def _local_bounds(cls, start: date, end: date) -> tuple[datetime, datetime]:
        """本地自然日区间 ``[start, end]``（含两端）→ naive UTC 的 ``[起, 止)``。

        返回 naive 值是有意为之：SQLite 按 naive 存储、MySQL 的 DATETIME 也不
        保存时区，绑定 aware 时间在两种库上都会引入偏移风险。统一成 naive UTC
        后，同一个条件在两档测试库里语义一致。
        """
        tz = cls._tz()
        lo = datetime.combine(start, time.min, tzinfo=tz).astimezone(UTC).replace(tzinfo=None)
        hi = datetime.combine(end + timedelta(days=1), time.min, tzinfo=tz).astimezone(UTC).replace(tzinfo=None)
        return lo, hi

    @classmethod
    def _month_bounds(cls, month: str) -> tuple[datetime, datetime]:
        """``yyyy-MM`` → 该自然月的 naive UTC ``[起, 止)``。"""
        year, mon = int(month[:4]), int(month[5:])
        first = date(year, mon, 1)
        next_first = date(year + 1, 1, 1) if mon == 12 else date(year, mon + 1, 1)
        return cls._local_bounds(first, next_first - timedelta(days=1))

    @classmethod
    def _local_date(cls, value: datetime) -> date:
        """库里的时间（naive 按 UTC 解释）→ 本地日期。"""
        return EldercareService.as_aware(value).astimezone(cls._tz()).date()

    # ── 通用小工具 ────────────────────────────────────────────────────

    async def _count(self, model: type, *conditions) -> int:
        stmt = select(func.count()).select_from(model).where(*conditions)
        return await self.db.scalar(stmt) or 0

    @staticmethod
    def _order_status_label(status: int) -> str:
        return ORDER_STATUS_LABELS.get(status, str(status))

    @staticmethod
    def _category_label(category: int) -> str:
        return CATEGORY_LABELS.get(category, str(category))

    @staticmethod
    def _check_month(month: str) -> None:
        """``yyyy-MM`` 必须按形状严格校验。

        ``strptime("%Y-%m")`` 也接受 ``"2026-1"``，而 ``"2026-1"`` 与 ``"2026-01"``
        是两个字面量不同的键 —— 同一个月能各查一次、各算一遍，对账口径就会
        出现两份互不相等的「一月」。因此先用正则卡形状，再用 strptime 拦日历上
        不存在的月份（与 ``SubsidyService._check_month`` 同一套理由）。
        """
        if not _MONTH_RE.fullmatch(month or ""):
            raise CustomException(msg="月份 month 必须为 yyyy-MM")
        try:
            datetime.strptime(month, "%Y-%m")
        except ValueError as e:
            raise CustomException(msg="月份 month 必须为 yyyy-MM") from e

    # ══════════════════════════════════════════════════════════════════
    # 一、总览
    # ══════════════════════════════════════════════════════════════════

    async def overview(self) -> OverviewOutSchema:
        """总览工作台：六类卡片 + 近 7 天工单量 + 待结算数。

        所有计数都用 ``count``/``group_by`` 在库里算完，避免把百万行工单拉进
        内存再数。唯一需要落到 Python 的是「近 7 天按本地日分桶」：SQLite 没有
        ``DATE_FORMAT``，MySQL 也没有 ``strftime``，用某个库专有的日期函数会让
        统计在另一档库上直接报错。这里只 select ``plan_time`` 一列，按本地日期
        分桶，代价是 7 天范围的一个窄列扫描。
        """
        today = self._today()
        not_deleted = OrderModel.is_deleted.is_(False)

        elder_total = await self._count(ElderModel, ElderModel.is_deleted.is_(False))
        elder_in_service = await self._count(
            ElderModel, ElderModel.is_deleted.is_(False), ElderModel.service_status == 1
        )

        order_total = await self._count(OrderModel, not_deleted)
        order_unpaid = await self._count(OrderModel, not_deleted, OrderModel.status == 4)
        status_rows = (
            await self.db.execute(
                select(OrderModel.status, func.count())
                .select_from(OrderModel)
                .where(not_deleted)
                .group_by(OrderModel.status)
                .order_by(OrderModel.status)
            )
        ).all()

        alert_not_deleted = AlertModel.is_deleted.is_(False)
        open_conditions = (alert_not_deleted, AlertModel.status.in_((0, 1)))
        alert_total = await self._count(AlertModel, alert_not_deleted)
        alert_open = await self._count(AlertModel, *open_conditions)
        # 超时判定按「等级 → 时限」逐档生成条件，时限值直接取自
        # ``AlertService.RESPONSE_SLA``：把数字抄一份到这里，改政策时必然漏改
        # 其中一处，考核报表就会和预警页面对不上。
        now_utc = datetime.now(UTC).replace(tzinfo=None)
        overtime_conditions = [
            and_(AlertModel.alert_level == level, AlertModel.trigger_time < now_utc - timedelta(minutes=minutes))
            for level, minutes in AlertService.RESPONSE_SLA.items()
        ]
        # 等级不在 SLA 表里（脏数据）不参与超时判定，而不是按最宽时限兜底。
        alert_overtime = await self._count(AlertModel, *open_conditions, or_(*overtime_conditions))

        caregiver_total = await self._count(CaregiverModel, CaregiverModel.is_deleted.is_(False))
        caregiver_on_duty = await self._count(
            CaregiverModel, CaregiverModel.is_deleted.is_(False), CaregiverModel.work_status.in_((0, 1))
        )

        provider_total = await self._count(ProviderModel, ProviderModel.is_deleted.is_(False))
        provider_active = await self._count(
            ProviderModel, ProviderModel.is_deleted.is_(False), ProviderModel.status == 0
        )

        days = [today - timedelta(days=offset) for offset in range(6, -1, -1)]
        week_counts = dict.fromkeys(days, 0)
        lo, _ = self._local_bounds(days[0], days[0])
        _, hi = self._local_bounds(days[-1], days[-1])
        plan_times = (
            await self.db.execute(
                select(OrderModel.plan_time).where(
                    not_deleted,
                    OrderModel.plan_time >= lo,
                    OrderModel.plan_time < hi,
                )
            )
        ).scalars()
        for plan_time in plan_times:
            day = self._local_date(plan_time)
            if day in week_counts:
                week_counts[day] += 1

        return OverviewOutSchema(
            today=today.isoformat(),
            elder=ElderOverviewSchema(total=elder_total, in_service=elder_in_service),
            order=OrderOverviewSchema(
                total=order_total,
                unpaid=order_unpaid,
                by_status=[
                    StatusCountSchema(status=status, label=self._order_status_label(status), count=count)
                    for status, count in status_rows
                ],
            ),
            alert=AlertOverviewSchema(total=alert_total, open=alert_open, overtime=alert_overtime),
            caregiver=CaregiverOverviewSchema(total=caregiver_total, on_duty=caregiver_on_duty),
            provider=ProviderOverviewSchema(total=provider_total, active=provider_active),
            week=WeekCountSchema(
                labels=[day.strftime("%m-%d") for day in days],
                counts=[week_counts[day] for day in days],
            ),
            pending_settle=order_unpaid,
        )

    # ══════════════════════════════════════════════════════════════════
    # 二、月度结算汇总
    # ══════════════════════════════════════════════════════════════════

    async def settle(self, month: str) -> SettleOutSchema:
        """按服务商汇总某月的工单金额与对账状态。

        对账状态的口径（优先级从高到低）：

        1. 该服务商有任意一张**已退款**账单（``pay_status=2``）→ ``差异挂起``：
           退款意味着钱和账已经不一致，必须先人工核清。这一条**不按月截断** ——
           上月退款、本月照常结算，差异只会被越推越远；
        2. 否则本月工单上还有**未付**账单（``pay_status=0``）→ ``待对账``：
           只数本月，别的月份的欠账不该拖住本月账期；
        3. 其余（全部已付或尚未出账）→ ``已对账``。

        已取消（9）与未派单（``provider_id`` 为空）的工单不参与结算：前者不计费，
        后者归属未定，任何一方都不该为它背账。
        """
        self._check_month(month)
        lo, hi = self._month_bounds(month)
        conditions = (
            OrderModel.is_deleted.is_(False),
            OrderModel.status != 9,
            OrderModel.provider_id.isnot(None),
            OrderModel.plan_time >= lo,
            OrderModel.plan_time < hi,
        )

        rows = (
            await self.db.execute(
                select(
                    OrderModel.provider_id,
                    func.count(),
                    func.coalesce(func.sum(OrderModel.amount), 0),
                    func.coalesce(func.sum(OrderModel.subsidy_amount), 0),
                    func.coalesce(func.sum(OrderModel.self_amount), 0),
                )
                .select_from(OrderModel)
                .where(*conditions)
                .group_by(OrderModel.provider_id)
            )
        ).all()

        provider_ids = [row[0] for row in rows]
        provider_names: dict[str, str] = {}
        if provider_ids:
            name_rows = await self.db.execute(
                select(ProviderModel.provider_id, ProviderModel.provider_name).where(
                    ProviderModel.provider_id.in_(provider_ids)
                )
            )
            provider_names = dict(name_rows.all())

        # 账单状态也在库里 group_by：只取「哪些服务商有本月未付账单」「哪些服务商
        # 有退款账单」两个 id 集合，而不是把当月账单全拉回来再在 Python 里 any()。
        #
        # 两条集合的取值范围刻意不同：
        # - 「未付」只看**本月工单**的账单 —— 别的月份的欠账不该拖住本月对账；
        # - 「已退款」看该服务商**全部**账单 —— 退款是账实不符的硬信号，一旦发生
        #   就说明钱和账已经对不上，无论退款发生在哪个月，都得先人工核清才能
        #   继续结算。把退款也按月份截断，等于让「上月退款、本月照常结算」通过。
        bill_flags: dict[str, tuple[int, int]] = {}
        if provider_ids:
            month_unpaid = (
                select(OrderModel.provider_id.label("provider_id"))
                .select_from(OrderModel)
                .join(BillModel, BillModel.order_id == OrderModel.order_id)
                .where(*conditions, BillModel.is_deleted.is_(False), BillModel.pay_status == 0)
                .group_by(OrderModel.provider_id)
            )
            all_refunded = (
                select(OrderModel.provider_id.label("provider_id"))
                .select_from(OrderModel)
                .join(BillModel, BillModel.order_id == OrderModel.order_id)
                .where(
                    OrderModel.is_deleted.is_(False),
                    OrderModel.provider_id.in_(provider_ids),
                    BillModel.is_deleted.is_(False),
                    BillModel.pay_status == 2,
                )
                .group_by(OrderModel.provider_id)
            )
            unpaid_ids = set((await self.db.scalars(month_unpaid)).all())
            refunded_ids = set((await self.db.scalars(all_refunded)).all())
            bill_flags = {
                provider_id: (int(provider_id in refunded_ids), int(provider_id in unpaid_ids))
                for provider_id in provider_ids
            }

        items: list[SettleRowSchema] = []
        for provider_id, orders, amount, subsidy, self_amount in rows:
            refunded, unpaid = bill_flags.get(provider_id, (0, 0))
            if refunded:
                status = "差异挂起"
            elif unpaid:
                status = "待对账"
            else:
                status = "已对账"
            items.append(
                SettleRowSchema(
                    provider_id=provider_id,
                    provider_name=provider_names.get(provider_id, provider_id),
                    orders=orders,
                    amount=int(amount),
                    subsidy=int(subsidy),
                    self=int(self_amount),
                    status=status,
                )
            )
        # 金额降序；同额时按服务商编号升序，保证分页/导出顺序稳定（可复现）。
        items.sort(key=lambda item: (-item.amount, item.provider_id))

        return SettleOutSchema(
            month=month,
            totals=SettleTotalsSchema(
                orders=sum(item.orders for item in items),
                amount=sum(item.amount for item in items),
                subsidy=sum(item.subsidy for item in items),
                self=sum(item.self for item in items),
            ),
            rows=items,
        )

    # ══════════════════════════════════════════════════════════════════
    # 三、月度对账
    # ══════════════════════════════════════════════════════════════════

    async def reconcile(self, month: str) -> ReconcileOutSchema:
        """四项跨表勾稽：工单内部、账单 vs 工单、支付 vs 账单、补贴 vs 工单。

        每项都先算出「参与行数」与「不一致行数」，只在有差异时才去查明细
        （最多 ``DISCREPANCY_LIMIT`` 条）。这样常规月份（无差异）只跑 2×4 条
        聚合 SQL，不会把整月账单/流水搬进内存。
        """
        self._check_month(month)
        lo, hi = self._month_bounds(month)
        order_scope = (
            OrderModel.is_deleted.is_(False),
            OrderModel.plan_time >= lo,
            OrderModel.plan_time < hi,
        )
        discrepancies: list[ReconcileDiscrepancySchema] = []
        checks = [
            await self._reconcile_order_amount(order_scope, discrepancies),
            await self._reconcile_bill_vs_order(order_scope, discrepancies),
            await self._reconcile_payment_vs_bill(order_scope, discrepancies),
            await self._reconcile_subsidy_vs_order(order_scope, discrepancies),
        ]
        return ReconcileOutSchema(month=month, checks=checks, discrepancies=discrepancies)

    @staticmethod
    def _check_row(key: str, label: str, total: int, failed: int) -> ReconcileCheckSchema:
        return ReconcileCheckSchema(
            key=key,
            label=label,
            total=total,
            passed=total - failed,
            failed=failed,
            ok=failed == 0,
        )

    @staticmethod
    def _remaining(discrepancies: list[ReconcileDiscrepancySchema]) -> int:
        return DISCREPANCY_LIMIT - len(discrepancies)

    async def _reconcile_order_amount(self, order_scope: tuple, discrepancies: list) -> ReconcileCheckSchema:
        """工单内部：``amount = subsidy_amount + self_amount``（库层 CHECK 的读数复核）。"""
        bad = OrderModel.amount != OrderModel.subsidy_amount + OrderModel.self_amount
        total = await self._count(OrderModel, *order_scope)
        failed = await self._count(OrderModel, *order_scope, bad)
        limit = self._remaining(discrepancies)
        if failed and limit > 0:
            rows = (
                await self.db.execute(
                    select(
                        OrderModel.order_id,
                        OrderModel.amount,
                        OrderModel.subsidy_amount,
                        OrderModel.self_amount,
                    )
                    .where(*order_scope, bad)
                    .limit(limit)
                )
            ).all()
            for order_id, amount, subsidy, self_amount in rows:
                discrepancies.append(
                    ReconcileDiscrepancySchema(
                        kind="order_amount",
                        order_id=order_id,
                        expected=subsidy + self_amount,
                        actual=amount,
                        detail=f"工单总额 {amount} ≠ 补贴 {subsidy} + 自费 {self_amount}",
                    )
                )
        return self._check_row("order_amount", "工单金额勾稽", total, failed)

    async def _reconcile_bill_vs_order(self, order_scope: tuple, discrepancies: list) -> ReconcileCheckSchema:
        """账单 vs 工单：``t_bill.total_amt = t_order.amount``（V03 的读数复核）。"""
        bad = BillModel.total_amt != OrderModel.amount
        scope = (*order_scope, BillModel.is_deleted.is_(False))
        join = BillModel.order_id == OrderModel.order_id
        total = (
            await self.db.scalar(select(func.count()).select_from(BillModel).join(OrderModel, join).where(*scope))
        ) or 0
        failed = (
            await self.db.scalar(
                select(func.count()).select_from(BillModel).join(OrderModel, join).where(*scope, bad)
            )
        ) or 0
        limit = self._remaining(discrepancies)
        if failed and limit > 0:
            rows = (
                await self.db.execute(
                    select(OrderModel.order_id, BillModel.bill_id, OrderModel.amount, BillModel.total_amt)
                    .select_from(BillModel)
                    .join(OrderModel, join)
                    .where(*scope, bad)
                    .limit(limit)
                )
            ).all()
            for order_id, bill_id, order_amount, bill_amount in rows:
                discrepancies.append(
                    ReconcileDiscrepancySchema(
                        kind="bill_vs_order",
                        order_id=order_id,
                        bill_id=bill_id,
                        expected=order_amount,
                        actual=bill_amount,
                        detail=f"账单总额 {bill_amount} 与工单总额 {order_amount} 不一致",
                    )
                )
        return self._check_row("bill_vs_order", "账单与工单一致", total, failed)

    async def _reconcile_payment_vs_bill(self, order_scope: tuple, discrepancies: list) -> ReconcileCheckSchema:
        """支付 vs 账单：已付账单的成功流水合计 = ``t_bill.self_amt``。

        支付与账单是 1:N（失败重试会产生多条流水），所以必须按 status=1 求和，
        不能按条数判断；没有成功流水的已付账单按 0 计（``coalesce``）。
        """
        paid = (
            select(
                PaymentModel.bill_id.label("bill_id"),
                func.sum(PaymentModel.pay_amt).label("paid"),
            )
            .where(PaymentModel.status == 1, PaymentModel.is_deleted.is_(False))
            .group_by(PaymentModel.bill_id)
            .subquery()
        )
        paid_amount = func.coalesce(paid.c.paid, 0)
        scope = (*order_scope, BillModel.is_deleted.is_(False), BillModel.pay_status == 1)
        join = BillModel.order_id == OrderModel.order_id
        base = (
            select(func.count())
            .select_from(BillModel)
            .join(OrderModel, join)
            .outerjoin(paid, paid.c.bill_id == BillModel.bill_id)
            .where(*scope)
        )
        total = (await self.db.scalar(base)) or 0
        failed = (await self.db.scalar(base.where(paid_amount != BillModel.self_amt))) or 0
        limit = self._remaining(discrepancies)
        if failed and limit > 0:
            rows = (
                await self.db.execute(
                    select(
                        BillModel.order_id,
                        BillModel.bill_id,
                        BillModel.self_amt,
                        paid_amount,
                    )
                    .select_from(BillModel)
                    .join(OrderModel, join)
                    .outerjoin(paid, paid.c.bill_id == BillModel.bill_id)
                    .where(*scope, paid_amount != BillModel.self_amt)
                    .limit(limit)
                )
            ).all()
            # 每条账单最多展开成一条差异；``payment_id`` 留空是因为这里定位到
            # 「账单与其流水合计」这一层，具体哪条流水错属于下一步人工排查。
            for order_id, bill_id, self_amt, paid_sum in rows:
                discrepancies.append(
                    ReconcileDiscrepancySchema(
                        kind="payment_vs_bill",
                        order_id=order_id,
                        bill_id=bill_id,
                        expected=self_amt,
                        actual=int(paid_sum),
                        detail=f"账单自费 {self_amt} 与成功流水合计 {int(paid_sum)} 不一致",
                    )
                )
        return self._check_row("payment_vs_bill", "支付与账单一致", total, failed)

    async def _reconcile_subsidy_vs_order(self, order_scope: tuple, discrepancies: list) -> ReconcileCheckSchema:
        """补贴 vs 工单：关联工单的补贴台账金额 = 工单补贴额（V05 的读数复核）。"""
        bad = SubsidyModel.amount != OrderModel.subsidy_amount
        scope = (*order_scope, SubsidyModel.is_deleted.is_(False), SubsidyModel.order_id.isnot(None))
        join = SubsidyModel.order_id == OrderModel.order_id
        total = (
            await self.db.scalar(select(func.count()).select_from(SubsidyModel).join(OrderModel, join).where(*scope))
        ) or 0
        failed = (
            await self.db.scalar(
                select(func.count()).select_from(SubsidyModel).join(OrderModel, join).where(*scope, bad)
            )
        ) or 0
        limit = self._remaining(discrepancies)
        if failed and limit > 0:
            rows = (
                await self.db.execute(
                    select(SubsidyModel.id, SubsidyModel.order_id, OrderModel.subsidy_amount, SubsidyModel.amount)
                    .select_from(SubsidyModel)
                    .join(OrderModel, join)
                    .where(*scope, bad)
                    .limit(limit)
                )
            ).all()
            for subsidy_id, order_id, order_subsidy, ledger_amount in rows:
                discrepancies.append(
                    ReconcileDiscrepancySchema(
                        kind="subsidy_vs_order",
                        order_id=order_id,
                        expected=order_subsidy,
                        actual=ledger_amount,
                        detail=f"补贴台账（id={subsidy_id}）{ledger_amount} 与工单补贴额 {order_subsidy} 不一致",
                    )
                )
        return self._check_row("subsidy_vs_order", "补贴与工单一致", total, failed)

    # ══════════════════════════════════════════════════════════════════
    # 四、区间报表
    # ══════════════════════════════════════════════════════════════════

    async def report(self, start: date | None = None, end: date | None = None) -> ReportOutSchema:
        """任意日期区间的工单 / 预警 / 服务商 / 月度趋势报表。

        ``start`` / ``end`` 缺省为「本自然月 1 日 .. 今天」（本地时区）。区间按
        ``t_order.plan_time`` 与 ``t_alert.trigger_time`` 过滤，两端都含。

        两处必须落到 Python：
        - **平均响应时长**：``resp_time - trigger_time`` 在 SQLite 上是对字符串
          做减法、在 MySQL 上是 ``TIMESTAMPDIFF``，没有两库通用的写法；这里只
          select 三个窄列（等级 + 两个时间）回来算均值与超时。
        - **按月分桶**：``DATE_FORMAT`` / ``strftime`` 各属于一个库，同样只能
          select ``plan_time``/``amount`` 两列后按本地月份聚合。
        """
        today = self._today()
        start = start or today.replace(day=1)
        end = end or today
        if start > end:
            raise CustomException(msg=f"起始日期 {start} 不能晚于截止日期 {end}")
        lo, hi = self._local_bounds(start, end)
        order_scope = (
            OrderModel.is_deleted.is_(False),
            OrderModel.plan_time >= lo,
            OrderModel.plan_time < hi,
        )

        order_row = (
            await self.db.execute(
                select(
                    func.count(),
                    func.coalesce(func.sum(OrderModel.amount), 0),
                    func.coalesce(func.sum(OrderModel.subsidy_amount), 0),
                    func.coalesce(func.sum(OrderModel.self_amount), 0),
                )
                .select_from(OrderModel)
                .where(*order_scope)
            )
        ).one()
        order_total, order_amount, order_subsidy, order_self = order_row

        status_rows = (
            await self.db.execute(
                select(OrderModel.status, func.count())
                .select_from(OrderModel)
                .where(*order_scope)
                .group_by(OrderModel.status)
                .order_by(OrderModel.status)
            )
        ).all()

        category_rows = (
            await self.db.execute(
                select(ServiceItemModel.category, func.count(), func.coalesce(func.sum(OrderModel.amount), 0))
                .select_from(OrderModel)
                .join(ServiceItemModel, ServiceItemModel.item_id == OrderModel.item_id)
                .where(*order_scope, ServiceItemModel.is_deleted.is_(False))
                .group_by(ServiceItemModel.category)
                .order_by(ServiceItemModel.category)
            )
        ).all()

        alert_scope = (
            AlertModel.is_deleted.is_(False),
            AlertModel.trigger_time >= lo,
            AlertModel.trigger_time < hi,
        )
        alert_total = await self._count(AlertModel, *alert_scope)
        responded = (
            await self.db.execute(
                select(AlertModel.alert_level, AlertModel.trigger_time, AlertModel.resp_time).where(
                    *alert_scope, AlertModel.resp_time.isnot(None)
                )
            )
        ).all()
        durations: list[float] = []
        alert_overtime = 0
        for level, trigger_time, resp_time in responded:
            minutes = (
                EldercareService.as_aware(resp_time) - EldercareService.as_aware(trigger_time)
            ).total_seconds() / 60
            durations.append(minutes)
            # 与 ``AlertService.is_overtime`` 同一口径：等级不在 SLA 表里时取 120 分钟兜底。
            if minutes > AlertService.RESPONSE_SLA.get(level, 120):
                alert_overtime += 1
        avg_response = round(sum(durations) / len(durations), 1) if durations else 0.0

        provider_rows = (
            await self.db.execute(
                select(
                    OrderModel.provider_id,
                    ProviderModel.provider_name,
                    ProviderModel.credit_score,
                    func.count(),
                    func.coalesce(func.sum(OrderModel.amount), 0),
                )
                .select_from(OrderModel)
                .join(ProviderModel, ProviderModel.provider_id == OrderModel.provider_id)
                .where(*order_scope, OrderModel.provider_id.isnot(None), ProviderModel.is_deleted.is_(False))
                .group_by(OrderModel.provider_id, ProviderModel.provider_name, ProviderModel.credit_score)
                .order_by(func.count().desc(), ProviderModel.credit_score.desc())
            )
        ).all()

        month_buckets: dict[str, list[int]] = {}
        plan_rows = (
            await self.db.execute(select(OrderModel.plan_time, OrderModel.amount).where(*order_scope))
        ).all()
        for plan_time, amount in plan_rows:
            key = self._local_date(plan_time).strftime("%Y-%m")
            bucket = month_buckets.setdefault(key, [0, 0])
            bucket[0] += 1
            bucket[1] += amount or 0

        return ReportOutSchema(
            start=start.isoformat(),
            end=end.isoformat(),
            order=ReportOrderSchema(
                total=order_total,
                amount=int(order_amount),
                subsidy=int(order_subsidy),
                self=int(order_self),
                by_category=[
                    CategoryCountSchema(
                        category=category,
                        label=self._category_label(category),
                        count=count,
                        amount=int(amount),
                    )
                    for category, count, amount in category_rows
                ],
                by_status=[
                    StatusCountSchema(status=status, label=self._order_status_label(status), count=count)
                    for status, count in status_rows
                ],
            ),
            alert=ReportAlertSchema(total=alert_total, avg_response_minutes=avg_response, overtime=alert_overtime),
            provider=[
                ReportProviderSchema(
                    provider_id=provider_id,
                    provider_name=provider_name,
                    score=score,
                    orders=orders,
                    amount=int(amount),
                )
                for provider_id, provider_name, score, orders, amount in provider_rows
            ],
            months=[
                ReportMonthSchema(month=month, orders=bucket[0], amount=bucket[1])
                for month, bucket in sorted(month_buckets.items())
            ],
        )
