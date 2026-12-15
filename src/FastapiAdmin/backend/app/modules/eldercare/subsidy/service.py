"""补贴台账 —— 服务层。"""

import re
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.core.exceptions import CustomException
from app.modules.eldercare.base.service import EldercareService, Reference
from app.modules.eldercare.elder.model import ElderModel
from app.modules.eldercare.order.model import OrderModel

from .crud import SubsidyCRUD
from .model import SubsidyModel
from .schema import SubsidyCreateSchema, SubsidyOutSchema, SubsidyUpdateSchema

_MONTH_RE = re.compile(r"\d{4}-(0[1-9]|1[0-2])")


class SubsidyService(
    EldercareService[SubsidyModel, SubsidyCreateSchema, SubsidyUpdateSchema, SubsidyOutSchema]
):
    """补贴台账服务。

    分页、关键字检索、编号唯一性与引用完整性校验都在 ``EldercareService``
    里完成，这里声明本表的业务码、可检索列与被引用的上游表。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=SubsidyCRUD(auth, db),
            out_schema=SubsidyOutSchema,
            code_field="id",
            search_columns=('elder_id', 'order_id', 'auditor'),
            references=(
                Reference("elder_id", ElderModel, "老人"),
                Reference("order_id", OrderModel, "工单", required=False),
            ),
        )

    # ── 手写业务规则以下由开发者维护，生成器只追加、不覆盖 ──

    #: 补贴类型 → 中文名，仅用于报错信息
    TYPE_NAMES = {1: "高龄", 2: "失能护理", 3: "政府购买服务"}

    async def before_create(self, data: SubsidyCreateSchema) -> None:
        """创建校验：月份格式、金额非负、关联工单时与工单补贴额相等、审核字段自洽。

        补贴台账是财政出资的凭证，金额必须能追到工单上的 ``subsidy_amount``
        （V05）。整月定额补贴没有对应工单，此时 ``order_id`` 允许为空。
        """
        await super().before_create(data)
        self._check_month(data.subsidy_month)
        self._check_amount(data.amount)
        self._check_audit(data.audit_status, data.auditor, data.audit_time)

        if data.order_id:
            await self._check_against_order(data.order_id, data.amount, data.elder_id)
        if data.audit_status == 1:
            await self._check_monthly_duplicate(
                data.elder_id, data.subsidy_type, data.subsidy_month, amount=data.amount
            )

    async def before_update(self, id: int, data: SubsidyUpdateSchema, existing: SubsidyModel) -> None:
        """更新校验：已审核通过的补贴不许再改金额，避免「审完再改」。

        月度唯一、金额非负这些规则在更新路径上同样要跑：只把待审核改成已审核，
        就等于凭空多出一笔重复拨付；只改金额为负数，就等于让台账冲抵财政款。
        """
        await super().before_update(id, data, existing)
        submitted = self.submitted(data)
        row = self.merged(
            existing,
            submitted,
            ("order_id", "amount", "elder_id", "subsidy_type", "subsidy_month", "audit_status", "auditor", "audit_time"),
        )

        self._check_month(row["subsidy_month"])
        self._check_amount(row["amount"])
        self._check_audit(row["audit_status"], row["auditor"], row["audit_time"])
        if any(k in submitted for k in ("amount", "order_id", "elder_id")):
            await self._check_against_order(row["order_id"], row["amount"], row["elder_id"])
        if existing.audit_status == 1 and row["amount"] != existing.amount:
            raise CustomException(msg="已审核通过的补贴不能修改金额，请作废后重建")
        # 变成已审核的那一刻才是「拨付」：重复申报在这里也要拦一次，
        # 否则「先存待审核、再 PATCH 成已审核」可以绕过创建时的月度判重。
        if row["audit_status"] == 1 and (existing.audit_status != 1 or "amount" in submitted):
            await self._check_monthly_duplicate(
                row["elder_id"], row["subsidy_type"], row["subsidy_month"], amount=row["amount"], exclude_id=id
            )

    # ── 规则 ──────────────────────────────────────────────────────────

    @staticmethod
    def _check_month(month: str) -> None:
        """``subsidy_month`` 存 ``yyyy-MM``：月度账期是标识，不是时点。

        必须按形状严格校验：``strptime("%Y-%m")`` 也接受 ``"2026-1"``，
        而 ``"2026-1"`` 与 ``"2026-01"`` 是两个字面量不同的键，同一个月
        能各记一笔，月度唯一就形同虚设。
        """
        if not _MONTH_RE.fullmatch(month or ""):
            raise CustomException(msg=f"补贴月份 {month} 不是合法的 yyyy-MM")
        try:
            datetime.strptime(month, "%Y-%m")
        except ValueError as e:
            raise CustomException(msg=f"补贴月份 {month} 不是合法的 yyyy-MM") from e

    @staticmethod
    def _check_amount(amount: int) -> None:
        if amount < 0:
            raise CustomException(msg="补贴金额不能为负数")

    @staticmethod
    def _check_audit(status: int, auditor: str | None, audit_time: datetime | None) -> None:
        if status == 1 and (auditor is None or audit_time is None):
            raise CustomException(msg="审核通过的补贴必须有审核人与审核时间")
        if status == 0 and (auditor is not None or audit_time is not None):
            raise CustomException(msg="待审核的补贴不应有审核人与审核时间")

    async def _check_against_order(self, order_id: str | None, amount: int, elder_id: str | None) -> None:
        """V05：关联工单时，补贴金额与工单补贴额相等，且不能跨老人。"""
        if not order_id:
            return
        order = await self.must_get(OrderModel, label="工单", order_id=order_id)
        if elder_id and elder_id != order.elder_id:
            raise CustomException(msg=f"补贴老人 {elder_id} 与工单老人 {order.elder_id} 不一致")
        if amount != order.subsidy_amount:
            raise CustomException(
                msg=f"补贴金额 {amount} 与工单补贴额 {order.subsidy_amount} 不一致（{order_id}）"
            )

    async def _check_monthly_duplicate(
        self, elder_id: str, subsidy_type: int, month: str, amount: int, *, exclude_id: int | None = None
    ) -> None:
        """资格性补贴「人 + 月 + 类型」唯一；失能护理按次发放，允许同月多笔。

        设计文档 §5.4 第 3 点：这条规则没有建库层唯一键，因为失能护理补贴
        同一月内可能有多笔（每次服务各一笔）。这里只对「同月同类型同金额」判重
        —— 同月同额两笔属于重复申报，同月不同额则是两次不同服务。
        """
        if subsidy_type == 2:
            return
        stmt = select(SubsidyModel).where(
            SubsidyModel.elder_id == elder_id,
            SubsidyModel.subsidy_type == subsidy_type,
            SubsidyModel.subsidy_month == month,
            SubsidyModel.amount == amount,
            SubsidyModel.is_deleted.is_(False),
        )
        if exclude_id is not None:
            stmt = stmt.where(SubsidyModel.id != exclude_id)
        dup = await self.db.scalar(stmt)
        if dup:
            raise CustomException(
                msg=f"{month} {self.TYPE_NAMES.get(subsidy_type, subsidy_type)}补贴已存在（{amount} 分）"
            )
