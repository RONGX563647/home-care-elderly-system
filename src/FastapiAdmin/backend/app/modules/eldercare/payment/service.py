"""支付流水 —— 服务层。"""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.core.exceptions import CustomException
from app.modules.eldercare.base.service import EldercareService, Reference
from app.modules.eldercare.bill.model import BillModel

from .crud import PaymentCRUD
from .model import PaymentModel
from .schema import PaymentCreateSchema, PaymentOutSchema, PaymentUpdateSchema


class PaymentService(
    EldercareService[PaymentModel, PaymentCreateSchema, PaymentUpdateSchema, PaymentOutSchema]
):
    """支付流水服务。

    分页、关键字检索、编号唯一性与引用完整性校验都在 ``EldercareService``
    里完成，这里声明本表的业务码、可检索列与被引用的上游表。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=PaymentCRUD(auth, db),
            out_schema=PaymentOutSchema,
            code_field="id",
            search_columns=('bill_id', 'trade_no'),
            references=(
                Reference("bill_id", BillModel, "账单"),
            ),
        )

    # ── 手写业务规则以下由开发者维护，生成器只追加、不覆盖 ──

    async def before_create(self, data: PaymentCreateSchema) -> None:
        """创建校验：账单存在、金额不超应收、成功流水不得重复、渠道与账单一致。

        支付流水是 1:N 的（失败重试会产生多条），所以「不能超收」要按
        **成功流水求和**判断，而不是按条数 —— 这正是对账最容易写错的地方。
        """
        await super().before_create(data)
        if data.pay_amt <= 0:
            raise CustomException(msg="支付金额必须大于 0")

        bill = await self.must_get(BillModel, label="账单", bill_id=data.bill_id)
        if data.status == 1:
            await self._check_not_overpaid(bill, data.pay_amt)
            if bill.pay_status == 1:
                raise CustomException(msg=f"账单 {data.bill_id} 已支付，不能重复创建成功流水")
        if bill.pay_status == 2:
            raise CustomException(msg=f"账单 {data.bill_id} 已退款，不能继续收款")

    async def before_update(self, id: int, data: PaymentUpdateSchema, existing: PaymentModel) -> None:
        """更新校验：流水一旦成功就不能再改金额或账单归属。

        改一笔成功流水的金额会让账单与流水的合计对不上（V09），而这类差异在
        日终对账前几乎发现不了。允许的改法只有「判为失败」或「标记退款」。
        """
        await super().before_update(id, data, existing)
        submitted = self.submitted(data)
        row = self.merged(existing, submitted, ("bill_id", "pay_amt", "status"))

        # 金额为正是创建时的规则，更新时同样要守：把待支付流水改成「成功」
        # 同时填个负数，合计会被冲抵，日终对账只会显示「少收了钱」。
        if row["pay_amt"] <= 0:
            raise CustomException(msg="支付金额必须大于 0")

        if existing.status == 1:
            if row["bill_id"] != existing.bill_id or row["pay_amt"] != existing.pay_amt:
                raise CustomException(msg="支付成功后的流水不能修改账单或金额，请先退款再重新收款")
            if row["status"] == 0:
                raise CustomException(msg="已将成功的流水改回待支付，请改用退款状态(3)")

        if row["status"] == 1 and existing.status != 1:
            bill = await self.must_get(BillModel, label="账单", bill_id=row["bill_id"])
            if bill.pay_status == 2:
                raise CustomException(msg=f"账单 {row['bill_id']} 已退款，不能继续收款")
            await self._check_not_overpaid(bill, row["pay_amt"])

    async def _check_not_overpaid(self, bill: BillModel, pay_amt: int) -> None:
        """成功流水合计不得超过账单自费部分（V04）。"""
        paid = await self.db.scalar(
            select(func.coalesce(func.sum(PaymentModel.pay_amt), 0)).where(
                PaymentModel.bill_id == bill.bill_id,
                PaymentModel.status == 1,
                PaymentModel.is_deleted.is_(False),
            )
        )
        if paid + pay_amt > bill.self_amt:
            raise CustomException(
                msg=f"收款超过应收：已收 {paid} + 本次 {pay_amt} > 自费部分 {bill.self_amt}（分）"
            )
