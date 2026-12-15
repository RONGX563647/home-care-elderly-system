"""服务工单 —— 服务层。"""

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.core.exceptions import CustomException
from app.modules.eldercare.base.service import EldercareService, Reference
from app.modules.eldercare.caregiver.model import CaregiverModel
from app.modules.eldercare.elder.model import ElderModel
from app.modules.eldercare.order_log.model import OrderLogModel
from app.modules.eldercare.price_rule.model import PriceRuleModel
from app.modules.eldercare.provider.model import ProviderModel
from app.modules.eldercare.service_item.model import ServiceItemModel

from .crud import OrderCRUD
from .model import OrderModel
from .schema import OrderCreateSchema, OrderOutSchema, OrderUpdateSchema


class OrderService(
    EldercareService[OrderModel, OrderCreateSchema, OrderUpdateSchema, OrderOutSchema]
):
    """服务工单服务。

    分页、关键字检索、编号唯一性与引用完整性校验都在 ``EldercareService``
    里完成，这里声明本表的业务码、可检索列与被引用的上游表。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=OrderCRUD(auth, db),
            out_schema=OrderOutSchema,
            code_field="order_id",
            search_columns=('order_id', 'elder_id', 'creator'),
            references=(
                Reference("elder_id", ElderModel, "老人"),
                Reference("item_id", ServiceItemModel, "服务项目"),
                Reference("provider_id", ProviderModel, "服务商", required=False),
                Reference("caregiver_id", CaregiverModel, "护理员", required=False),
            ),
            unique_msg="工单编号已存在",
        )

    # ── 手写业务规则以下由开发者维护，生成器只追加、不覆盖 ──

    #: 状态机：状态 → 允许的后继状态。终态（5 已结算 / 9 取消）无后继。
    #: 与 ``docs/database/README.md`` §6.1 的表逐格对应。
    TRANSITIONS: dict[int, set[int]] = {
        0: {1, 9},
        1: {2, 9},
        2: {3, 9},
        3: {4, 9},
        4: {5},
        5: set(),
        9: set(),
    }

    #: 每个非初始状态要求的附属数据：状态 → (字段, 说明)
    #: 已结算(5) 同样要求签到/签退：结算依据里少了服务起止时间，事后无法复核工时。
    REQUIRED: dict[int, tuple[tuple[str, str], ...]] = {
        1: (("provider_id", "服务商"), ("caregiver_id", "护理员")),
        3: (("start_time", "签到时间"),),
        4: (("end_time", "签退时间"),),
        5: (("start_time", "签到时间"), ("end_time", "签退时间")),
    }

    #: 状态变更对应写进 ``t_order_log`` 的事件类型（§14 轨迹生成口径）
    EVENT_OF_STATUS: dict[int, int] = {0: 1, 1: 2, 2: 3, 3: 4, 4: 5, 5: 6, 9: 7}

    #: 更新时参与状态机校验的全部列 —— 部分更新下必须先在内存里拼出「整行」
    STATE_COLUMNS = ("status", "provider_id", "caregiver_id", "start_time", "end_time", "cancel_reason")

    #: 更新时参与金额勾稽的列 —— 只改其中一项也要拿旧值补齐其余两项再判
    AMOUNT_COLUMNS = ("amount", "subsidy_amount", "self_amount")

    #: 决定「按哪条规则计价」的列 —— 任何一列变了都要重跑规则校验
    PRICING_COLUMNS = ("elder_id", "item_id", "rule_version")

    # ── 创建 ──────────────────────────────────────────────────────────

    async def before_create(self, data: OrderCreateSchema) -> None:
        """创建校验：编号唯一、引用存在、金额勾稽、初始状态合法、计费与规则版本一致。

        新建工单只允许 0 待派 / 9 取消 两种初始状态 —— 直接插一条「已完成」
        的工单会绕过签到签退与轨迹，属于典型的「状态机被绕过」。
        """
        await super().before_create(data)
        self.check_amount(data.amount, data.subsidy_amount, data.self_amount, label="工单金额")

        if data.status not in (0, 9):
            raise CustomException(msg=f"新建工单只能为待派(0)或取消(9)，实际为 {data.status}")
        # 与更新路径共用同一条取消规则：新建就填取消原因、或新建取消却不填原因，
        # 都说明入参自相矛盾，不能只拦一半。
        self._check_cancel(data.status, data.cancel_reason)
        if data.start_time or data.end_time:
            raise CustomException(msg="新建工单不应带签到/签退时间")

        await self._check_assignee(data.provider_id, data.caregiver_id)
        await self._check_against_rule(
            elder_id=data.elder_id,
            item_id=data.item_id,
            amount=data.amount,
            subsidy_amount=data.subsidy_amount,
            rule_version=data.rule_version,
        )

    async def after_create(self, obj: OrderModel) -> None:
        """创建后补一条轨迹，保证每条工单的时间线都有起点。

        直接建单就取消（9）的，记「取消」而不是「创建」—— 否则时间线上会出现
        一条 to_status=9 的创建事件，排查时看不出它是何时被取消的。
        """
        await self._write_log(obj, event_type=self.EVENT_OF_STATUS[obj.status], from_status=None)

    # ── 更新 ──────────────────────────────────────────────────────────

    async def before_update(self, id: int, data: OrderUpdateSchema, existing: OrderModel) -> None:
        """更新校验：编号唯一、引用存在、金额勾稽，并把状态机与附属数据对齐。

        这里先把「提交的字段」叠到「库里的旧值」上，得到写库后的整行，再做
        判断 —— 部分更新下只提交 ``status=3`` 时，是否需要 ``start_time``
        取决于旧值，只看入参是判不出来的。
        """
        await super().before_update(id, data, existing)
        submitted = self.submitted(data)
        row = self.merged(existing, submitted, self.STATE_COLUMNS)
        # 金额三项必须一起补齐：只提交 ``amount`` 时，勾稽要拿库里的补贴/自费旧值
        # 参与计算，否则 ``row`` 里根本没有这三列（曾经在这里抛 KeyError）。
        row.update(self.merged(existing, submitted, self.AMOUNT_COLUMNS))
        row.update(self.merged(existing, submitted, self.PRICING_COLUMNS))
        self._from_status = None

        self._check_transition(existing.status, row["status"])
        self._check_required(row["status"], row)
        self._check_cancel(row["status"], row["cancel_reason"])

        if any(k in submitted for k in ("amount", "subsidy_amount", "self_amount")):
            self.check_amount(row["amount"], row["subsidy_amount"], row["self_amount"], label="工单金额")

        # 计价依据变了就要重跑规则校验：只在创建时查一遍的话，改金额就能绕过
        # 补贴上限 —— 库层 CHECK 只管三项相加，管不了「超过政策比例」。
        if any(k in submitted for k in (*self.AMOUNT_COLUMNS, *self.PRICING_COLUMNS)):
            await self._check_against_rule(
                elder_id=row["elder_id"],
                item_id=row["item_id"],
                amount=row["amount"],
                subsidy_amount=row["subsidy_amount"],
                rule_version=row["rule_version"],
            )

        if "provider_id" in submitted or "caregiver_id" in submitted:
            await self._check_assignee(row["provider_id"], row["caregiver_id"])

        # ``after_update`` 只能拿到写库后的行，记下旧状态才能判断「是否真的变了」——
        # 否则每次改备注都会往时间线上多写一个点。
        self._from_status = existing.status if row["status"] != existing.status else None

    async def after_update(self, obj: OrderModel) -> None:
        """只在状态真正变化时补一条轨迹。"""
        from_status = self._from_status
        self._from_status = None
        if from_status is None:
            return
        await self._write_log(obj, event_type=self.EVENT_OF_STATUS[obj.status], from_status=from_status)

    # ── 状态机 ────────────────────────────────────────────────────────

    def _check_transition(self, current: int, target: int) -> None:
        if target == current:
            return
        allowed = self.TRANSITIONS.get(current, set())
        if target not in allowed:
            raise CustomException(
                msg=f"工单状态不能从 {current} 直接变为 {target}（允许：{sorted(allowed) or '终态'}）"
            )

    @classmethod
    def _check_required(cls, status: int, row: dict) -> None:
        missing = [label for field, label in cls.REQUIRED.get(status, ()) if row.get(field) is None]
        if missing:
            raise CustomException(msg=f"状态 {status} 缺少：{'、'.join(missing)}")

    @staticmethod
    def _check_cancel(status: int, cancel_reason: str | None) -> None:
        if status == 9 and not cancel_reason:
            raise CustomException(msg="取消工单必须填写取消原因")
        if status != 9 and cancel_reason:
            raise CustomException(msg="只有取消的工单才能填写取消原因")

    async def _check_assignee(self, provider_id: str | None, caregiver_id: str | None) -> None:
        """派单校验：护理员必须属于该服务商，且处于可接单状态。

        这两条是跨表约束，无法用单列 CHECK 表达（见设计文档 §5.2 第 3 点）。
        护理员「休假/离职」时仍允许派单吗？不允许 —— 调度端应当先改工作状态，
        否则工单派下去也无人接单，只会拖到超时。
        """
        if not provider_id or not caregiver_id:
            return
        caregiver = await self.must_get(CaregiverModel, label="护理员", caregiver_id=caregiver_id)
        if caregiver.provider_id != provider_id:
            raise CustomException(
                msg=f"护理员 {caregiver_id} 不属于服务商 {provider_id}（实际属于 {caregiver.provider_id}）"
            )
        if caregiver.work_status == 3:
            raise CustomException(msg=f"护理员 {caregiver_id} 已离职，不能派单")

    async def _check_against_rule(
        self,
        *,
        elder_id: str,
        item_id: str,
        amount: int,
        subsidy_amount: int,
        rule_version: str | None,
    ) -> None:
        """校验引用的规则版本覆盖「项目 + 补贴类型」，且补贴不超过规则上限。

        ``rule_version`` 的意义是「这笔钱按哪一版规则算的」：版本选错或根本没
        这一行，事后就无法复算。因此版本是硬约束 —— 补贴结算单必须能追溯到
        定价依据，``null`` 不是「不校验」，而是「没有依据就拒绝」。

        补贴类型不在工单上，而是取自老人档案 —— 同一位老人在同一版本下只可能
        适用一个补贴类型，把它抄到工单上会多出一处可能与档案不一致的冗余。
        """
        if not rule_version:
            raise CustomException(msg="工单必须记录计费规则版本（rule_version），否则补贴无法复算")
        if not elder_id or not item_id:
            # 必填引用被置空时交给 ``check_write`` 报「老人/服务项目不能为空」，
            # 这里提前返回，避免把「没填」误报成「不存在」。
            return
        elder = await self.must_get(ElderModel, label="老人", elder_id=elder_id)
        subsidy_type = elder.subsidy_type
        rule = await self.db.scalar(
            select(PriceRuleModel).where(
                PriceRuleModel.rule_version == rule_version,
                PriceRuleModel.item_id == item_id,
                PriceRuleModel.subsidy_type == subsidy_type,
                PriceRuleModel.is_deleted.is_(False),
            )
        )
        if rule is None:
            raise CustomException(
                msg=f"计费规则 {rule_version} 未覆盖项目 {item_id} + 补贴类型 {subsidy_type}"
            )
        # 只校验补贴「不超过规则允许的上限」。规则行的 price 是执行价，而工单可能
        # 叠加时段折扣或项目打包，因此不要求逐分相等 —— 真正必须对上的勾稽是
        # 库层的 ``amount = subsidy_amount + self_amount``（已在 before_* 里校验），
        # 以及出账后账单与工单三项金额相等（由 ``BillService`` 校验）。
        if subsidy_amount > amount:
            raise CustomException(msg=f"补贴金额 {subsidy_amount} 不能超过工单总额 {amount}")
        # ``subsidy_ratio`` 是 DECIMAL(4,2)：用整数百分数算上限，避免
        # ``int(10000 * 0.57) == 5699`` 这类浮点/截断误差把恰好 57% 的补贴误判超标。
        percent = int((rule.subsidy_ratio * 100).to_integral_value())
        cap = amount * percent // 100
        if subsidy_amount > cap:
            raise CustomException(
                msg=f"补贴金额 {subsidy_amount} 超过规则上限 {cap}"
                f"（{rule_version} 比例 {float(rule.subsidy_ratio):.2f}）"
            )

    # ── 轨迹联动 ──────────────────────────────────────────────────────

    async def _write_log(self, obj: OrderModel, *, event_type: int, from_status: int | None) -> None:
        """写一条工单轨迹。工单状态每变一次，时间线就多一个点。

        直接构造 ORM 对象而不走 ``OrderLogService``：轨迹是被动产生的附属数据，
        不对应任何用户请求，也就不该再跑一遍入参校验与引用查询。
        """
        operator = self.auth.user.name or self.auth.user.username or "system"
        self.db.add(
            OrderLogModel(
                order_id=obj.order_id,
                event_time=datetime.now(UTC),
                event_type=event_type,
                operator=operator,
                from_status=from_status,
                to_status=obj.status,
            )
        )
        await self.db.flush()
