"""账单 —— 服务层。"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.core.exceptions import CustomException
from app.modules.eldercare.base.service import EldercareService, Reference
from app.modules.eldercare.elder.model import ElderModel
from app.modules.eldercare.order.model import OrderModel

from .crud import BillCRUD
from .model import BillModel
from .schema import BillCreateSchema, BillOutSchema, BillUpdateSchema


class BillService(
    EldercareService[BillModel, BillCreateSchema, BillUpdateSchema, BillOutSchema]
):
    """账单服务。

    分页、关键字检索、编号唯一性与引用完整性校验都在 ``EldercareService``
    里完成，这里声明本表的业务码、可检索列与被引用的上游表。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=BillCRUD(auth, db),
            out_schema=BillOutSchema,
            code_field="bill_id",
            search_columns=('bill_id', 'order_id', 'elder_id'),
            references=(
                Reference("order_id", OrderModel, "工单"),
                Reference("elder_id", ElderModel, "老人"),
            ),
            unique_msg="账单编号已存在",
        )

    # ── 手写业务规则以下由开发者维护，生成器只追加、不覆盖 ──

    async def before_create(self, data: BillCreateSchema) -> None:
        """创建校验：编号唯一、引用存在、金额三列自洽、与工单逐项勾稽、一单一账。

        出账是本域最容易出错的一步：账单金额必须与工单金额逐项相等（V03），
        否则财政按账单付款、按工单统计，两边的数永远对不上。这里三道检查：
        账单内部 ``total = subsidy + self``、与工单三项相等、工单状态允许出账。
        """
        await super().before_create(data)
        self.check_amount(data.total_amt, data.subsidy_amt, data.self_amt, label="账单金额")

        order = await self.must_get(OrderModel, label="工单", order_id=data.order_id)
        self._check_against_order(data.total_amt, data.subsidy_amt, data.self_amt, data.elder_id, order)
        self._check_order_status(order.status)

        if await self.crud.get(order_id=data.order_id):
            raise CustomException(msg=f"工单 {data.order_id} 已有账单，一单一账")

        if data.pay_status == 1 and data.pay_time is None:
            raise CustomException(msg="已支付的账单必须填写支付时间")

    async def before_update(self, id: int, data: BillUpdateSchema, existing: BillModel) -> None:
        """更新校验：金额改动后仍须与工单逐项相等；支付状态与支付时间自洽。

        账单一旦出账，金额就不该再动 —— 改金额等于改账。唯一允许动金额的场景
        是「红冲后重新出账」，那应该是新账单而不是就地改。这里不禁止改，但要求
        改完仍然与工单相等，把责任交回给调用方：要么同步改工单，要么别改。
        """
        await super().before_update(id, data, existing)
        submitted = self.submitted(data)
        row = self.merged(
            existing,
            submitted,
            ("total_amt", "subsidy_amt", "self_amt", "pay_status", "pay_time", "order_id", "elder_id"),
        )

        self.check_amount(row["total_amt"], row["subsidy_amt"], row["self_amt"], label="账单金额")
        order = await self.must_get(OrderModel, label="工单", order_id=row["order_id"])
        # ``elder_id`` 也可能被改：拿**改之后**的老人去比对，否则「把账单改挂到
        # 另一个老人名下」能过——原老人与工单确实一致，改完却不一致。
        self._check_against_order(
            row["total_amt"], row["subsidy_amt"], row["self_amt"], row["elder_id"], order
        )
        # 换单 / 换人时同样要守 V08 与一单一账，这两条只在创建时查等于没查。
        if "order_id" in submitted:
            self._check_order_status(order.status)
            dup = await self.crud.get(order_id=row["order_id"])
            if dup is not None and dup.id != id:
                raise CustomException(msg=f"工单 {row['order_id']} 已有账单，一单一账")

        if row["pay_status"] == 1 and row["pay_time"] is None:
            raise CustomException(msg="已支付的账单必须填写支付时间")
        if row["pay_status"] == 0 and row["pay_time"] is not None:
            raise CustomException(msg="未支付的账单不应有支付时间")

    # ── 勾稽规则 ──────────────────────────────────────────────────────

    @staticmethod
    def _check_against_order(
        total: int, subsidy: int, self_amt: int, elder_id: str, order: OrderModel
    ) -> None:
        """V03：账单三项金额与工单逐项相等，且账单不能跨老人。"""
        if elder_id != order.elder_id:
            raise CustomException(msg=f"账单老人 {elder_id} 与工单老人 {order.elder_id} 不一致")
        diffs = [
            f"{label} {bill}≠{order_value}"
            for label, bill, order_value in (
                ("总额", total, order.amount),
                ("补贴", subsidy, order.subsidy_amount),
                ("自费", self_amt, order.self_amount),
            )
            if bill != order_value
        ]
        if diffs:
            raise CustomException(msg="账单与工单金额不一致：" + "、".join(diffs))

    @staticmethod
    def _check_order_status(status: int) -> None:
        """V08：只有完成(4)或已结算(5)的工单才能出账。

        服务中的工单还在变动（可能追加时长、改项目），提前出账等于按半成品
        收钱；待派/已派的工单更是连服务都还没开始。
        """
        if status not in (4, 5):
            raise CustomException(msg=f"工单状态 {status} 不允许出账（需为完成(4)或已结算(5)）")
