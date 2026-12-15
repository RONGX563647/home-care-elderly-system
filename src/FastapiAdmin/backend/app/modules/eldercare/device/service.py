"""智能设备 —— 服务层。"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.core.exceptions import CustomException
from app.modules.eldercare.base.service import EldercareService, Reference
from app.modules.eldercare.elder.model import ElderModel

from .crud import DeviceCRUD
from .model import DeviceModel
from .schema import DeviceCreateSchema, DeviceOutSchema, DeviceUpdateSchema


class DeviceService(
    EldercareService[DeviceModel, DeviceCreateSchema, DeviceUpdateSchema, DeviceOutSchema]
):
    """智能设备服务。

    分页、关键字检索、编号唯一性与引用完整性校验都在 ``EldercareService``
    里完成，这里声明本表的业务码、可检索列与被引用的上游表。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=DeviceCRUD(auth, db),
            out_schema=DeviceOutSchema,
            code_field="device_id",
            search_columns=('device_id', 'device_sn', 'elder_id'),
            references=(
                Reference("elder_id", ElderModel, "老人", required=False),
            ),
            unique_msg="设备编号已存在",
        )

    # ── 手写业务规则以下由开发者维护，生成器只追加、不覆盖 ──

    async def before_create(self, data: DeviceCreateSchema) -> None:
        """创建校验：编号与序列号唯一、电量在 0—100、绑定老人时必须为「在服务」。

        「报废设备不得绑定老人」在创建路径上同样要拦：直接以 ``status=2`` 且
        带 ``elder_id`` 入库，等于绕过更新路径的那道检查造出一台「已报废却
        属于某位老人」的设备，之后它照样能被预警挂上、被事件写入。
        """
        await super().before_create(data)
        self._check_battery(data.battery)
        if await self.crud.get(device_sn=data.device_sn):
            raise CustomException(msg=f"设备序列号 {data.device_sn} 已存在")
        await self._check_bindable(data.elder_id)
        if data.status == 2 and data.elder_id:
            raise CustomException(msg="已报废的设备不能继续绑定老人，请先解绑")
        if data.elder_id:
            await self._check_single_device(data.elder_id, data.device_type)

    async def before_update(self, id: int, data: DeviceUpdateSchema, existing: DeviceModel) -> None:
        """更新校验：换绑老人要校验资格；报废设备不得再绑定在线老人。"""
        await super().before_update(id, data, existing)
        submitted = self.submitted(data)
        row = self.merged(
            existing, submitted, ("device_sn", "battery", "elder_id", "status", "device_type")
        )

        self._check_battery(row["battery"])
        if "device_sn" in submitted and row["device_sn"] != existing.device_sn:
            dup = await self.crud.get(device_sn=row["device_sn"])
            if dup and dup.id != id:
                raise CustomException(msg=f"设备序列号 {row['device_sn']} 已存在")
        if "elder_id" in submitted or "device_type" in submitted:
            await self._check_bindable(row["elder_id"])
            if row["elder_id"]:
                await self._check_single_device(
                    row["elder_id"], row["device_type"], exclude_id=id
                )
        if row["status"] == 2 and row["elder_id"]:
            raise CustomException(msg="已报废的设备不能继续绑定老人，请先解绑")

    @staticmethod
    def _check_battery(battery: int | None) -> None:
        if battery is not None and not 0 <= battery <= 100:
            raise CustomException(msg=f"电量 {battery} 超出 0—100")

    async def _check_bindable(self, elder_id: str | None) -> None:
        """只能给「在服务」的老人装设备：待建档/终止的老人装了也没人用。"""
        if not elder_id:
            return
        elder = await self.must_get(ElderModel, label="老人", elder_id=elder_id)
        if elder.service_status not in (1, 2):
            raise CustomException(
                msg=f"老人 {elder_id} 服务状态为 {elder.service_status}，只有「在服务/暂停」可以绑定设备"
            )

    async def _check_single_device(
        self, elder_id: str, device_type: int | None, *, exclude_id: int | None = None
    ) -> None:
        """同类型设备每人一台：一个老人身上挂两块 SOS 按钮只会产生重复告警。"""
        if device_type is None:
            return
        stmt = select(DeviceModel).where(
            DeviceModel.elder_id == elder_id,
            DeviceModel.device_type == device_type,
            DeviceModel.is_deleted.is_(False),
            DeviceModel.status != 2,
        )
        if exclude_id is not None:
            stmt = stmt.where(DeviceModel.id != exclude_id)
        dup = await self.db.scalar(stmt)
        if dup is not None:
            raise CustomException(
                msg=f"老人 {elder_id} 已有同类设备 {dup.device_id}（类型 {device_type}）"
            )
