"""居家养老业务域 —— 路由与模型导出注册表。

本文件由 ``gen_modules.py`` 生成，只做两件事：

1. 汇总 21 个模块的 ``*Router`` 与 1 个只读统计路由，供 ``app/api/v1/routers.py`` 挂到 ``/eldercare`` 前缀下；
2. 汇总 21 个 ``*Model``，让 ``from app.modules.eldercare import MODELS`` 能一次拿到全部映射类。

统计模块没有物理表，因此只进 ``ELDERCARE_ROUTERS``、不进 ``MODELS``。

新增模块时改 ``gen_modules.py`` 的 MODULES 规格再重跑，不需要手工维护本文件。
"""

from app.modules.eldercare.address.controller import AddressRouter
from app.modules.eldercare.address.model import AddressModel
from app.modules.eldercare.alert.controller import AlertRouter
from app.modules.eldercare.alert.model import AlertModel
from app.modules.eldercare.assessment.controller import AssessmentRouter
from app.modules.eldercare.assessment.model import AssessmentModel
from app.modules.eldercare.bill.controller import BillRouter
from app.modules.eldercare.bill.model import BillModel
from app.modules.eldercare.caregiver.controller import CaregiverRouter
from app.modules.eldercare.caregiver.model import CaregiverModel
from app.modules.eldercare.community.controller import CommunityRouter
from app.modules.eldercare.community.model import CommunityModel
from app.modules.eldercare.complaint.controller import ComplaintRouter
from app.modules.eldercare.complaint.model import ComplaintModel
from app.modules.eldercare.credit.controller import CreditRouter
from app.modules.eldercare.credit.model import CreditModel
from app.modules.eldercare.device.controller import DeviceRouter
from app.modules.eldercare.device.model import DeviceModel
from app.modules.eldercare.deviceevt.controller import DeviceEventRouter
from app.modules.eldercare.deviceevt.model import DeviceEventModel
from app.modules.eldercare.elder.controller import ElderRouter
from app.modules.eldercare.elder.model import ElderModel
from app.modules.eldercare.family.controller import FamilyRouter
from app.modules.eldercare.family.model import FamilyModel
from app.modules.eldercare.order.controller import OrderRouter
from app.modules.eldercare.order.model import OrderModel
from app.modules.eldercare.order_log.controller import OrderLogRouter
from app.modules.eldercare.order_log.model import OrderLogModel
from app.modules.eldercare.payment.controller import PaymentRouter
from app.modules.eldercare.payment.model import PaymentModel
from app.modules.eldercare.price_rule.controller import PriceRuleRouter
from app.modules.eldercare.price_rule.model import PriceRuleModel
from app.modules.eldercare.provider.controller import ProviderRouter
from app.modules.eldercare.provider.model import ProviderModel
from app.modules.eldercare.service_item.controller import ServiceItemRouter
from app.modules.eldercare.service_item.model import ServiceItemModel
from app.modules.eldercare.stats.controller import StatsRouter
from app.modules.eldercare.subsidy.controller import SubsidyRouter
from app.modules.eldercare.subsidy.model import SubsidyModel
from app.modules.eldercare.supervision.controller import SupervisionRouter
from app.modules.eldercare.supervision.model import SupervisionModel
from app.modules.eldercare.visit.controller import VisitRouter
from app.modules.eldercare.visit.model import VisitModel

ELDERCARE_ROUTERS = [
    CommunityRouter,
    ElderRouter,
    FamilyRouter,
    AddressRouter,
    AssessmentRouter,
    DeviceRouter,
    DeviceEventRouter,
    AlertRouter,
    ProviderRouter,
    CaregiverRouter,
    ServiceItemRouter,
    PriceRuleRouter,
    OrderRouter,
    OrderLogRouter,
    BillRouter,
    PaymentRouter,
    SubsidyRouter,
    ComplaintRouter,
    VisitRouter,
    CreditRouter,
    SupervisionRouter,
    StatsRouter,
]

MODELS = [
    CommunityModel,
    ElderModel,
    FamilyModel,
    AddressModel,
    AssessmentModel,
    DeviceModel,
    DeviceEventModel,
    AlertModel,
    ProviderModel,
    CaregiverModel,
    ServiceItemModel,
    PriceRuleModel,
    OrderModel,
    OrderLogModel,
    BillModel,
    PaymentModel,
    SubsidyModel,
    ComplaintModel,
    VisitModel,
    CreditModel,
    SupervisionModel,
]

__all__ = ["ELDERCARE_ROUTERS", "MODELS"]
