"""设备事件 —— 服务层。"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.core.exceptions import CustomException
from app.modules.eldercare.base.service import EldercareService, Reference
from app.modules.eldercare.device.model import DeviceModel

from .crud import DeviceEventCRUD
from .model import DeviceEventModel
from .schema import DeviceEventCreateSchema, DeviceEventOutSchema, DeviceEventUpdateSchema


class DeviceEventService(
    EldercareService[DeviceEventModel, DeviceEventCreateSchema, DeviceEventUpdateSchema, DeviceEventOutSchema]
):
    """设备事件服务。

    分页、关键字检索、编号唯一性与引用完整性校验都在 ``EldercareService``
    里完成，这里声明本表的业务码、可检索列与被引用的上游表。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=DeviceEventCRUD(auth, db),
            out_schema=DeviceEventOutSchema,
            code_field="id",
            search_columns=('device_id',),
            references=(
                Reference("device_id", DeviceModel, "设备"),
            ),
        )

    # ── 手写业务规则以下由开发者维护，生成器只追加、不覆盖 ──

    async def before_create(self, data: DeviceEventCreateSchema) -> None:
        """创建校验：设备存在且未报废、事件类型与报文自洽。

        事件表是分区表，MySQL 上无法建外键（设计文档 §2.2），「设备必须存在」
        只能靠这里兜底。报文 ``payload`` 必须是 JSON 对象：短信网关偶发把
        数组当对象上报，存进去不会报错，但下游解析会全部失败。
        """
        await super().before_create(data)
        device = await self.must_get(DeviceModel, label="设备", device_id=data.device_id)
        if device.status == 2:
            raise CustomException(msg=f"设备 {data.device_id} 已报废，不再接收事件")
        self._check_payload(data.event_type, data.payload)

    async def before_update(self, id: int, data: DeviceEventUpdateSchema, existing: DeviceEventModel) -> None:
        """更新校验：改事件类型或报文后仍须自洽。

        只判创建等于给更新留后门：把跌倒事件改成别的类型、顺手清空报文，
        事后复核时就再也拿不到现场数据了。
        """
        await super().before_update(id, data, existing)
        row = self.merged(existing, self.submitted(data), ("event_type", "payload"))
        self._check_payload(row["event_type"], row["payload"])

    @staticmethod
    def _check_payload(event_type: int, payload) -> None:
        """报文必须是 JSON 对象；跌倒事件必须带报文。"""
        if payload is not None and not isinstance(payload, dict):
            raise CustomException(msg="事件报文必须是 JSON 对象")
        if event_type == 3 and not payload:
            raise CustomException(msg="跌倒事件必须带报文（用于事后复核）")
