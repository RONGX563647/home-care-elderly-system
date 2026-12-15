"""预警记录 —— 服务层。"""

from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.core.exceptions import CustomException
from app.modules.eldercare.base.service import EldercareService, Reference
from app.modules.eldercare.device.model import DeviceModel
from app.modules.eldercare.elder.model import ElderModel

from .crud import AlertCRUD
from .model import AlertModel
from .schema import AlertCreateSchema, AlertOutSchema, AlertUpdateSchema


class AlertService(
    EldercareService[AlertModel, AlertCreateSchema, AlertUpdateSchema, AlertOutSchema]
):
    """预警记录服务。

    分页、关键字检索、编号唯一性与引用完整性校验都在 ``EldercareService``
    里完成，这里声明本表的业务码、可检索列与被引用的上游表。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=AlertCRUD(auth, db),
            out_schema=AlertOutSchema,
            code_field="alert_id",
            search_columns=('alert_id', 'elder_id', 'handler'),
            references=(
                Reference("elder_id", ElderModel, "老人"),
                Reference("device_id", DeviceModel, "设备", required=False),
            ),
            unique_msg="预警编号已存在",
        )

    # ── 手写业务规则以下由开发者维护，生成器只追加、不覆盖 ──

    #: 响应时限（分钟）：等级越高要求越快。超时即纳入考核。
    RESPONSE_SLA: dict[int, int] = {1: 120, 2: 60, 3: 15, 4: 5}

    async def before_create(self, data: AlertCreateSchema) -> None:
        """创建校验：编号唯一、关联设备确属该老人、响应时间不早于触发时间。"""
        await super().before_create(data)
        self._check_time(data.trigger_time, data.resp_time)
        await self._check_device_owner(data.device_id, data.elder_id)
        self._check_status_fields(data.status, data.resp_time, data.handler)

    async def before_update(self, id: int, data: AlertUpdateSchema, existing: AlertModel) -> None:
        """更新校验：响应时间不能回溯改动，处置完成必须有处置结果。

        ``resp_time`` 决定响应时长，是考核指标。允许事后修改它等于允许改分数，
        因此一旦写入就不再接受变更。
        """
        await super().before_update(id, data, existing)
        submitted = self.submitted(data)
        # ``elder_id`` / ``device_id`` 也在合并范围内：设备归属要拿更新**之后**的老人
        # 去比对，否则「把预警改派给另一个老人、设备却还挂在原老人名下」能通过。
        row = self.merged(
            existing,
            submitted,
            ("elder_id", "device_id", "trigger_time", "resp_time", "handler", "result", "status"),
        )

        self._check_time(row["trigger_time"], row["resp_time"])
        self._check_status_fields(row["status"], row["resp_time"], row["handler"])

        if existing.resp_time is not None and row["resp_time"] != existing.resp_time:
            raise CustomException(msg="响应时间一旦记录不可修改（考核指标）")
        if row["status"] == 2 and not row["result"]:
            raise CustomException(msg="已处置的预警必须填写处置结果")
        if "device_id" in submitted or "elder_id" in submitted:
            await self._check_device_owner(row["device_id"], row["elder_id"])

    # ── 规则 ──────────────────────────────────────────────────────────

    @staticmethod
    def _check_time(trigger_time: datetime, resp_time: datetime | None) -> None:
        if resp_time is None:
            return
        # 部分更新时一边来自库（SQLite 下是 naive）、一边来自入参（可能带时区），
        # 统一后再比，否则会抛 offset-naive and offset-aware 的 TypeError。
        if EldercareService.as_aware(resp_time) < EldercareService.as_aware(trigger_time):
            raise CustomException(msg=f"响应时间 {resp_time} 早于触发时间 {trigger_time}")

    @staticmethod
    def _check_status_fields(status: int, resp_time: datetime | None, handler: str | None) -> None:
        if status == 0 and (resp_time is not None or handler is not None):
            raise CustomException(msg="待响应的预警不应有响应时间与响应人")
        if status in (1, 2) and (resp_time is None or handler is None):
            raise CustomException(msg=f"状态 {status} 的预警必须有响应时间与响应人")

    async def _check_device_owner(self, device_id: str | None, elder_id: str) -> None:
        """设备必须绑定在该老人名下 —— 否则告警会派到错误的人身上。

        电话报警、家属报警等人工来源没有设备，``device_id`` 为空时跳过。
        """
        if not device_id:
            return
        device = await self.must_get(DeviceModel, label="设备", device_id=device_id)
        if device.elder_id and device.elder_id != elder_id:
            raise CustomException(
                msg=f"设备 {device_id} 绑定的是老人 {device.elder_id}，与预警老人 {elder_id} 不符"
            )

    def response_minutes(self, alert: AlertModel) -> float | None:
        """响应时长（分钟），未响应返回 ``None``。"""
        if alert.resp_time is None:
            return None
        delta = self.as_aware(alert.resp_time) - self.as_aware(alert.trigger_time)
        return round(delta.total_seconds() / 60, 1)

    def is_overtime(self, alert: AlertModel) -> bool:
        """是否超出该等级的响应时限。"""
        minutes = self.response_minutes(alert)
        return minutes is not None and minutes > self.RESPONSE_SLA.get(alert.alert_level, 120)
