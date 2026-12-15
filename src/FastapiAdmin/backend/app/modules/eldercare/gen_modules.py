"""生成 eldercare 各模块的 schema.py / crud.py / service.py / controller.py。

为什么用生成器
==============
21 个模块的这四层是同一套骨架的重复（字段声明除外）。手写 84 个文件既容易
在某张表上漏掉一个 `index=True` 或一个 `json_schema_extra`，也让「新增一张表」
变成一件需要 8 次复制粘贴的事。本脚本把字段规格集中在一处，输出仍保持
可以直接阅读、手工修改的常规 Python 代码 —— 生成只是起点，不是黑盒。

字段类型映射
============
    str:N       → VARCHAR(N)          → str
    text        → TEXT                → str
    int         → INT                 → int
    dec:P,S     → NUMERIC(P,S)        → Decimal
    date        → DATE                → date
    dt          → DATETIME(3)         → datetime
    json        → JSON                → dict

用法： python -I gen_modules.py
"""

from __future__ import annotations

import re
from collections import namedtuple
from pathlib import Path

ROOT = Path(__file__).parent

F = namedtuple("F", "name label kind nullable enum index")
# kind: str:N | text | int | dec:P,S | date | dt | json
# enum: dict {值: 文案} 时输出成 Literal 校验 + 注释
# index: True 表示建索引

MODULES: dict[str, dict] = {}

# 包名 → ORM 类名。注意 deviceevt 的业务类是 DeviceEventModel（事件），
# 与 device/DeviceModel（设备台账）区分；包名不用 device_event 是为了避开
# ImportUtil 按目录前缀去重时与 device/ 冲突。
MODEL_CLASS = {
    "deviceevt": "DeviceEventModel",
    "order_log": "OrderLogModel",
    "service_item": "ServiceItemModel",
    "price_rule": "PriceRuleModel",
}


#: 只读聚合模块：有 controller、无 model（不对应任何物理表）。它们不进 MODULES，
#: 否则 ``main()`` 会按「21 张表的四层骨架」生成 schema/crud/service 并去找 model.py；
#: 但注册表必须带上，且必须由生成器维护 —— 只改生成产物的话，下次新增一张表再
#: 重跑生成器，统计接口就会从 ``ELDERCARE_ROUTERS`` 里静默消失。
EXTRA_ROUTERS: tuple[tuple[str, str], ...] = (("stats", "StatsRouter"),)


def stem(pkg: str) -> str:
    """包名 → 类名词干。deviceevt 的历史包袱单独映射到 DeviceEvent。"""
    if pkg == "deviceevt":
        return "DeviceEvent"
    return pkg.title().replace("_", "")


def mod(
    pkg: str,
    *,
    table_comment: str,
    title: str,
    code_field: str,
    fields: list[F],
    search: tuple[str, ...] = (),
    perm: str | None = None,
    unique_msg: str | None = None,
    order_field: str = "id",
    references: tuple[tuple[str, str, str, bool], ...] = (),
) -> None:
    """登记一个模块的规格。

    ``references`` 每项为 ``(字段, 被引用 ORM 类名, 中文标签, 是否必填)``，
    生成到 ``service.py`` 的 ``references=(...)`` 里，由服务基类统一校验
    引用完整性（ORM 未声明外键，SQLite 档测试也没有库层约束）。
    """
    MODULES[pkg] = {
        "table_comment": table_comment,
        "title": title,
        "code_field": code_field,
        "fields": fields,
        "search": search,
        "perm": perm or f"module_eldercare:{pkg}",
        "unique_msg": unique_msg or "编号已存在",
        "order_field": order_field,
        "references": references,
    }


# ───────────────────────────────────────────────────────────── 社区
mod(
    "community",
    table_comment="社区网格表",
    title="社区网格",
    code_field="community_id",
    fields=[
        F("community_id", "社区ID", "str:12", False, None, True),
        F("community_name", "社区名称", "str:64", False, None, False),
        F("street_code", "所属街道行政区划码", "str:9", False, None, True),
        F("grid_code", "网格编号", "str:16", False, None, False),
        F("lng", "中心点经度", "float", True, None, False),
        F("lat", "中心点纬度", "float", True, None, False),
        F("elder_count", "在册老人数（冗余统计）", "int", False, None, False),
        F("status", "状态", "int", False, {0: "启用", 1: "停用"}, False),
    ],
    search=("community_name", "community_id", "grid_code"),
    unique_msg="社区编号已存在",
)

# ───────────────────────────────────────────────────────────── 老人
mod(
    "elder",
    table_comment="老人主档表",
    title="老人档案",
    code_field="elder_id",
    fields=[
        F("elder_id", "老人ID（区划 6 位 + 序号 6 位）", "str:12", False, None, True),
        F("name", "姓名", "str:20", False, None, True),
        F("gender", "性别", "str:1", False, {"M": "男", "F": "女"}, True),
        F("birth_date", "出生日期", "date", False, None, True),
        F("id_card", "身份证号", "str:18", False, None, False),
        F("phone", "联系电话", "str:20", True, None, True),
        F("ability_level", "能力等级", "int", False,
          {0: "自理", 1: "轻度失能", 2: "中度失能", 3: "重度失能"}, True),
        F("subsidy_type", "补贴类型", "int", False,
          {0: "无", 1: "高龄", 2: "失能护理", 3: "政府购买服务"}, False),
        F("living_arrange", "居住安排", "int", False,
          {0: "独居", 1: "与配偶同住", 2: "与子女同住", 3: "子女异地", 4: "机构居住"}, False),
        F("main_supporter", "主要赡养人", "int", False,
          {0: "子女", 1: "配偶", 2: "社会供养"}, False),
        F("community_id", "所属社区ID", "str:12", True, None, True),
        F("service_status", "服务状态", "int", False,
          {0: "待建档", 1: "在服务", 2: "暂停", 3: "终止"}, True),
        F("archive_date", "建档日期", "date", True, None, False),
        F("remark", "备注", "text", True, None, False),
    ],
    search=("name", "elder_id", "id_card", "phone"),
    unique_msg="老人编号已存在",
    references=(
        ("community_id", "CommunityModel", "社区", False),
    ),
)

# ───────────────────────────────────────────────────────────── 家属
mod(
    "family",
    table_comment="家属与监护人表",
    title="家属联系人",
    code_field="id",
    fields=[
        F("elder_id", "老人ID", "str:12", False, None, True),
        F("name", "家属姓名", "str:20", False, None, False),
        F("relation", "关系", "int", False,
          {0: "子女", 1: "配偶", 2: "其他亲属", 3: "监护人", 4: "邻里"}, False),
        F("phone", "联系电话", "str:20", False, None, True),
        F("is_guardian", "是否监护人", "int", False, {0: "否", 1: "是"}, False),
        F("is_emergency", "是否紧急联系人", "int", False, {0: "否", 1: "是"}, False),
        F("address", "居住地址", "str:128", True, None, False),
    ],
    search=("name", "phone"),
    references=(
        ("elder_id", "ElderModel", "老人", True),
    ),
)

# ───────────────────────────────────────────────────────────── 住址
mod(
    "address",
    table_comment="住址与空间网格表",
    title="住址网格",
    code_field="address_id",
    fields=[
        F("address_id", "地址ID", "str:14", False, None, True),
        F("elder_id", "老人ID（1:1）", "str:12", False, None, True),
        F("community_id", "社区ID", "str:12", False, None, True),
        F("grid_code", "网格编号", "str:16", False, None, False),
        F("building", "楼栋", "str:32", True, None, False),
        F("unit_no", "单元", "str:16", True, None, False),
        F("room_no", "门牌号", "str:16", True, None, False),
        F("lng", "经度", "float", True, None, False),
        F("lat", "纬度", "float", True, None, False),
    ],
    search=("address_id", "grid_code"),
    unique_msg="地址编号已存在",
    references=(
        ("elder_id", "ElderModel", "老人", True),
        ("community_id", "CommunityModel", "社区", True),
    ),
)

# ───────────────────────────────────────────────────────────── 评估
mod(
    "assessment",
    table_comment="能力评估记录表",
    title="能力评估",
    code_field="assess_id",
    fields=[
        F("assess_id", "评估流水号", "str:14", False, None, True),
        F("elder_id", "老人ID", "str:12", False, None, True),
        F("assess_date", "评估日期", "date", False, None, True),
        F("next_date", "复评到期日", "date", True, None, True),
        F("adl_score", "ADL 量表原始分", "int", False, None, False),
        F("iadl_score", "IADL 量表原始分", "int", False, None, False),
        F("level", "评定等级", "int", False,
          {0: "自理", 1: "轻度失能", 2: "中度失能", 3: "重度失能"}, True),
        F("assessor", "评估员", "str:20", False, None, False),
        F("assess_org", "评估机构", "str:64", True, None, False),
        F("status", "状态", "int", False,
          {0: "草稿", 1: "待复核", 2: "已公示", 3: "已确认", 9: "作废"}, False),
        F("remark", "评估说明", "str:255", True, None, False),
    ],
    search=("assess_id", "elder_id", "assessor"),
    unique_msg="评估流水号已存在",
    references=(
        ("elder_id", "ElderModel", "老人", True),
    ),
)

# ───────────────────────────────────────────────────────────── 设备
mod(
    "device",
    table_comment="智能设备台账表",
    title="智能设备",
    code_field="device_id",
    fields=[
        F("device_id", "设备ID", "str:12", False, None, True),
        F("elder_id", "绑定老人ID", "str:12", True, None, True),
        F("device_type", "设备类型", "int", False,
          {1: "SOS按钮", 2: "手环", 3: "门磁", 4: "烟感", 5: "红外"}, True),
        F("device_sn", "设备序列号", "str:40", False, None, True),
        F("vendor", "厂商", "str:64", True, None, False),
        F("install_date", "安装日期", "date", True, None, False),
        F("online_status", "在线状态", "int", False, {0: "离线", 1: "在线"}, True),
        F("last_online", "最后在线时间", "dt", True, None, False),
        F("battery", "电量百分比", "int", True, None, False),
        F("status", "状态", "int", False, {0: "正常", 1: "停用", 2: "报废"}, True),
    ],
    search=("device_id", "device_sn", "elder_id"),
    unique_msg="设备编号已存在",
    references=(
        ("elder_id", "ElderModel", "老人", False),
    ),
)

# ───────────────────────────────────────────────────────────── 设备事件
mod(
    "deviceevt",
    table_comment="设备事件表（按月分区）",
    title="设备事件",
    code_field="id",
    fields=[
        F("device_id", "设备ID", "str:12", False, None, True),
        F("event_time", "事件时间", "dt", False, None, True),
        F("event_type", "事件类型", "int", False,
          {1: "心跳", 2: "SOS", 3: "跌倒", 4: "离线", 5: "低电", 6: "开门"}, True),
        F("payload", "原始报文", "json", True, None, False),
    ],
    search=("device_id",),
    order_field="event_time",
    references=(
        ("device_id", "DeviceModel", "设备", True),
    ),
)

# ───────────────────────────────────────────────────────────── 预警
mod(
    "alert",
    table_comment="预警记录表",
    title="预警记录",
    code_field="alert_id",
    fields=[
        F("alert_id", "预警ID", "str:16", False, None, True),
        F("elder_id", "老人ID", "str:12", False, None, True),
        F("device_id", "设备ID", "str:12", True, None, True),
        F("alert_type", "类型", "int", False,
          {1: "SOS", 2: "跌倒", 3: "体征异常", 4: "设备离线"}, True),
        F("alert_level", "等级", "int", False,
          {1: "一般", 2: "较重", 3: "紧急", 4: "危急"}, True),
        F("trigger_time", "触发时间", "dt", False, None, True),
        F("resp_time", "响应时间", "dt", True, None, False),
        F("handler", "响应人", "str:20", True, None, False),
        F("result", "处置结果", "str:100", True, None, False),
        F("status", "状态", "int", False,
          {0: "待响应", 1: "已响应", 2: "已处置", 3: "误报"}, True),
    ],
    search=("alert_id", "elder_id", "handler"),
    unique_msg="预警编号已存在",
    order_field="trigger_time",
    references=(
        ("elder_id", "ElderModel", "老人", True),
        ("device_id", "DeviceModel", "设备", False),
    ),
)

# ───────────────────────────────────────────────────────────── 服务商
mod(
    "provider",
    table_comment="服务商表",
    title="服务商",
    code_field="provider_id",
    fields=[
        F("provider_id", "服务商ID", "str:10", False, None, True),
        F("provider_name", "服务商名称", "str:64", False, None, True),
        F("license_no", "资质编号", "str:40", False, None, True),
        F("service_scope", "服务范围", "str:100", False, None, False),
        F("contact_name", "联系人", "str:20", True, None, False),
        F("contact_phone", "联系电话", "str:20", True, None, False),
        F("address", "地址", "str:128", True, None, False),
        F("rating", "评级", "dec:3,2", False, None, False),
        F("credit_score", "信用分", "int", False, None, True),
        F("status", "状态", "int", False, {0: "正常", 1: "暂停", 2: "退出"}, True),
    ],
    search=("provider_name", "provider_id", "license_no"),
    unique_msg="服务商编号已存在",
)

# ───────────────────────────────────────────────────────────── 护理员
mod(
    "caregiver",
    table_comment="服务人员表",
    title="服务人员",
    code_field="caregiver_id",
    fields=[
        F("caregiver_id", "护理员ID", "str:10", False, None, True),
        F("provider_id", "所属服务商ID", "str:10", False, None, True),
        F("name", "姓名", "str:20", False, None, True),
        F("gender", "性别", "str:1", False, {"M": "男", "F": "女"}, False),
        F("phone", "联系电话", "str:20", False, None, True),
        F("cert_no", "护理员证书编号", "str:40", True, None, False),
        F("cert_level", "证书等级", "int", False,
          {1: "初级", 2: "中级", 3: "高级", 4: "技师"}, False),
        F("skill_tags", "技能标签", "str:100", True, None, False),
        F("work_status", "工作状态", "int", False,
          {0: "空闲", 1: "服务中", 2: "休假", 3: "离职"}, True),
    ],
    search=("name", "caregiver_id", "phone"),
    unique_msg="护理员编号已存在",
    references=(
        ("provider_id", "ProviderModel", "服务商", True),
    ),
)

# ───────────────────────────────────────────────────────────── 服务项目
mod(
    "service_item",
    table_comment="服务项目表",
    title="服务项目",
    code_field="item_id",
    fields=[
        F("item_id", "服务项目ID", "str:8", False, None, True),
        F("item_name", "项目名称", "str:64", False, None, True),
        F("category", "六助分类", "int", False,
          {1: "助餐", 2: "助浴", 3: "助洁", 4: "助医", 5: "助行", 6: "助急"}, True),
        F("unit", "计量单位", "str:16", False, None, False),
        F("duration", "标准时长（分钟）", "int", False, None, False),
        F("price", "标准价（分）", "int", False, None, False),
        F("subsidy_ratio", "补贴比例", "dec:4,2", False, None, False),
        F("status", "状态", "int", False, {0: "上架", 1: "下架"}, True),
    ],
    search=("item_name", "item_id"),
    unique_msg="项目编号已存在",
)

# ───────────────────────────────────────────────────────────── 计费规则
mod(
    "price_rule",
    table_comment="计费规则表（版本化）",
    title="计费规则",
    code_field="rule_version",
    fields=[
        F("rule_version", "规则版本号", "str:12", False, None, True),
        F("item_id", "服务项目ID", "str:8", False, None, True),
        F("subsidy_type", "适用补贴类型", "int", False,
          {0: "无", 1: "高龄", 2: "失能护理", 3: "政府购买服务"}, True),
        F("price", "价格（分）", "int", False, None, False),
        F("subsidy_ratio", "补贴比例", "dec:4,2", False, None, False),
        F("effective_date", "生效日期", "date", False, None, True),
        F("expire_date", "失效日期", "date", True, None, False),
        F("status", "状态", "int", False, {0: "生效", 1: "停用"}, True),
    ],
    search=("rule_version", "item_id"),
    unique_msg="规则版本已存在",
    references=(
        ("item_id", "ServiceItemModel", "服务项目", True),
    ),
)
# 规则版本的唯一键是 (rule_version, item_id, subsidy_type) 三元组，
# 单列不唯一，因此不带业务码校验，交给数据库唯一索引兜底。
MODULES["price_rule"]["code_field"] = "id"

# ───────────────────────────────────────────────────────────── 工单
mod(
    "order",
    table_comment="服务工单主表",
    title="服务工单",
    code_field="order_id",
    fields=[
        F("order_id", "工单ID（日期 8 位 + 序号 8 位）", "str:16", False, None, True),
        F("elder_id", "老人ID", "str:12", False, None, True),
        F("item_id", "服务项目ID", "str:8", False, None, True),
        F("provider_id", "服务商ID", "str:10", True, None, True),
        F("caregiver_id", "护理员ID", "str:10", True, None, True),
        F("plan_time", "计划服务时间", "dt", False, None, True),
        F("start_time", "签到时间", "dt", True, None, False),
        F("end_time", "签退时间", "dt", True, None, False),
        F("status", "状态", "int", False,
          {0: "待派", 1: "已派", 2: "已接", 3: "服务中", 4: "完成", 5: "已结算", 9: "取消"}, True),
        F("amount", "工单总额（分）", "int", False, None, False),
        F("subsidy_amount", "补贴金额（分）", "int", False, None, False),
        F("self_amount", "自费金额（分）", "int", False, None, False),
        F("rule_version", "计费规则版本", "str:12", True, None, False),
        F("source", "来源", "int", False,
          {1: "小程序", 2: "电话", 3: "网格员代办", 4: "一键呼叫"}, False),
        F("creator", "受理人", "str:20", True, None, False),
        F("cancel_reason", "取消原因", "str:100", True, None, False),
    ],
    search=("order_id", "elder_id", "creator"),
    unique_msg="工单编号已存在",
    order_field="plan_time",
    references=(
        ("elder_id", "ElderModel", "老人", True),
        ("item_id", "ServiceItemModel", "服务项目", True),
        ("provider_id", "ProviderModel", "服务商", False),
        ("caregiver_id", "CaregiverModel", "护理员", False),
    ),
)

# ───────────────────────────────────────────────────────────── 工单轨迹
mod(
    "order_log",
    table_comment="工单轨迹明细表（按月分区）",
    title="工单轨迹",
    code_field="id",
    fields=[
        F("order_id", "工单ID", "str:16", False, None, True),
        F("event_time", "事件时间", "dt", False, None, True),
        F("event_type", "事件类型", "int", False,
          {1: "创建", 2: "派单", 3: "接单", 4: "签到", 5: "签退", 6: "完成", 7: "取消", 8: "改派"}, True),
        F("operator", "操作人", "str:20", True, None, False),
        F("from_status", "变更前状态", "int", True, None, False),
        F("to_status", "变更后状态", "int", True, None, False),
        F("lng", "签到经度", "float", True, None, False),
        F("lat", "签到纬度", "float", True, None, False),
        F("photo_url", "现场照片地址", "str:255", True, None, False),
        F("remark", "备注", "str:255", True, None, False),
    ],
    search=("order_id", "operator"),
    order_field="event_time",
    references=(
        ("order_id", "OrderModel", "工单", True),
    ),
)

# ───────────────────────────────────────────────────────────── 账单
mod(
    "bill",
    table_comment="账单表",
    title="账单",
    code_field="bill_id",
    fields=[
        F("bill_id", "账单ID", "str:16", False, None, True),
        F("order_id", "工单ID（唯一）", "str:16", False, None, True),
        F("elder_id", "老人ID", "str:12", False, None, True),
        F("total_amt", "账单总额（分）", "int", False, None, False),
        F("subsidy_amt", "补贴金额（分）", "int", False, None, False),
        F("self_amt", "自费金额（分）", "int", False, None, False),
        F("pay_status", "支付状态", "int", False, {0: "未付", 1: "已付", 2: "已退"}, True),
        F("pay_time", "支付时间", "dt", True, None, False),
        F("pay_channel", "支付渠道", "int", True,
          {1: "微信", 2: "支付宝", 3: "现金", 4: "银行卡"}, False),
        F("settle_date", "结算日期", "date", True, None, True),
    ],
    search=("bill_id", "order_id", "elder_id"),
    unique_msg="账单编号已存在",
    references=(
        ("order_id", "OrderModel", "工单", True),
        ("elder_id", "ElderModel", "老人", True),
    ),
)

# ───────────────────────────────────────────────────────────── 支付
mod(
    "payment",
    table_comment="支付流水表",
    title="支付流水",
    code_field="id",
    fields=[
        F("bill_id", "账单ID", "str:16", False, None, True),
        F("pay_channel", "渠道", "int", False,
          {1: "微信", 2: "支付宝", 3: "现金", 4: "银行卡"}, True),
        F("pay_amt", "实付金额（分）", "int", False, None, False),
        F("trade_no", "第三方交易号", "str:64", True, None, True),
        F("pay_time", "支付时间", "dt", False, None, True),
        F("status", "状态", "int", False,
          {0: "待支付", 1: "成功", 2: "失败", 3: "已退款"}, True),
    ],
    search=("bill_id", "trade_no"),
    order_field="pay_time",
    references=(
        ("bill_id", "BillModel", "账单", True),
    ),
)

# ───────────────────────────────────────────────────────────── 补贴
mod(
    "subsidy",
    table_comment="补贴台账表",
    title="补贴台账",
    code_field="id",
    fields=[
        F("elder_id", "老人ID", "str:12", False, None, True),
        F("order_id", "关联工单ID", "str:16", True, None, True),
        F("subsidy_type", "补贴类型", "int", False,
          {1: "高龄", 2: "失能护理", 3: "政府购买服务"}, True),
        F("subsidy_month", "补贴月份 yyyy-MM", "str:7", False, None, True),
        F("amount", "补贴金额（分）", "int", False, None, False),
        F("audit_status", "审核状态", "int", False, {0: "待审", 1: "通过", 2: "驳回"}, True),
        F("auditor", "审核人", "str:20", True, None, False),
        F("audit_time", "审核时间", "dt", True, None, False),
    ],
    search=("elder_id", "order_id", "auditor"),
    references=(
        ("elder_id", "ElderModel", "老人", True),
        ("order_id", "OrderModel", "工单", False),
    ),
)

# ───────────────────────────────────────────────────────────── 投诉
mod(
    "complaint",
    table_comment="投诉表",
    title="投诉工单",
    code_field="complaint_id",
    fields=[
        F("complaint_id", "投诉ID", "str:16", False, None, True),
        F("order_id", "关联工单ID", "str:16", True, None, True),
        F("elder_id", "老人ID", "str:12", False, None, True),
        F("complaint_type", "类型", "int", False,
          {1: "服务态度", 2: "服务质量", 3: "超时", 4: "收费", 5: "其他"}, True),
        F("content", "投诉内容", "str:500", False, None, False),
        F("channel", "渠道", "int", False,
          {1: "电话", 2: "小程序", 3: "来访", 4: "12345"}, False),
        F("status", "状态", "int", False,
          {0: "待受理", 1: "处理中", 2: "已办结", 3: "已回退"}, True),
        F("handler", "处理人", "str:20", True, None, False),
        F("handle_result", "处理结果", "str:500", True, None, False),
        F("handle_time", "处理时间", "dt", True, None, False),
    ],
    search=("complaint_id", "elder_id", "content", "handler"),
    unique_msg="投诉编号已存在",
    references=(
        ("elder_id", "ElderModel", "老人", True),
        ("order_id", "OrderModel", "工单", False),
    ),
)

# ───────────────────────────────────────────────────────────── 回访
mod(
    "visit",
    table_comment="回访记录表",
    title="回访记录",
    code_field="id",
    fields=[
        F("order_id", "工单ID", "str:16", False, None, True),
        F("elder_id", "老人ID", "str:12", False, None, True),
        F("visit_type", "类型", "int", False,
          {1: "服务回访", 2: "投诉回访", 3: "例行关怀"}, True),
        F("visit_time", "回访时间", "dt", False, None, True),
        F("visitor", "回访人", "str:20", True, None, False),
        F("satisfaction", "满意度 1—5", "int", True, None, True),
        F("visit_result", "回访记录", "str:255", True, None, False),
    ],
    search=("order_id", "elder_id", "visitor"),
    order_field="visit_time",
    references=(
        ("order_id", "OrderModel", "工单", True),
        ("elder_id", "ElderModel", "老人", True),
    ),
)

# ───────────────────────────────────────────────────────────── 信用
mod(
    "credit",
    table_comment="信用记录表",
    title="信用评分",
    code_field="id",
    fields=[
        F("provider_id", "服务商ID", "str:10", False, None, True),
        F("quarter", "季度标识 yyyyQq", "str:6", False, None, True),
        F("score", "信用分", "int", False, None, False),
        F("order_count", "本季度完成工单数", "int", False, None, False),
        F("complaint_count", "本季度投诉数", "int", False, None, False),
        F("on_time_rate", "准时率（%）", "dec:5,2", False, None, False),
        F("deduct_reason", "扣分原因", "str:255", True, None, False),
        F("rank_no", "区级排名", "int", True, None, True),
    ],
    search=("provider_id", "quarter"),
    references=(
        ("provider_id", "ProviderModel", "服务商", True),
    ),
)

# ───────────────────────────────────────────────────────────── 监管
mod(
    "supervision",
    table_comment="监管检查记录表",
    title="监管检查",
    code_field="id",
    fields=[
        F("provider_id", "服务商ID", "str:10", False, None, True),
        F("check_type", "检查类型", "int", False,
          {1: "例行检查", 2: "专项检查", 3: "投诉核查", 4: "飞行检查"}, True),
        F("check_date", "检查日期", "date", False, None, True),
        F("inspector", "检查人", "str:20", False, None, False),
        F("result", "结论", "int", False, {0: "合格", 1: "基本合格", 2: "不合格"}, True),
        F("issue_desc", "问题描述", "str:500", True, None, False),
        F("rectify_date", "整改期限", "date", True, None, False),
        F("status", "状态", "int", False,
          {0: "待整改", 1: "整改中", 2: "已闭环"}, True),
    ],
    search=("provider_id", "inspector"),
    references=(
        ("provider_id", "ProviderModel", "服务商", True),
    ),
)


# ══════════════════════════════════════════════════════════ 代码生成
def py_type(kind: str) -> str:
    if kind in ("int",):
        return "int"
    if kind.startswith("str:"):
        return "str"
    if kind == "text":
        return "str"
    if kind.startswith("dec:"):
        return "Decimal"
    if kind == "date":
        return "date"
    if kind == "dt":
        return "datetime"
    if kind == "json":
        return "dict"
    if kind == "float":
        return "float"
    raise ValueError(kind)


def max_len(kind: str) -> int | None:
    if kind.startswith("str:"):
        return int(kind.split(":")[1])
    return None


def route_prefix(pkg: str) -> str:
    """包名 → URL 前缀片段。deviceevt 暴露为 /device-event，语义更清楚。"""
    if pkg == "deviceevt":
        return "device-event"
    return pkg.replace("_", "-")


def is_str_enum(f: F) -> bool:
    return f.enum is not None and all(isinstance(k, str) for k in f.enum)


def field_line(f: F, *, optional: bool) -> str:
    pt = py_type(f.kind)
    ann = f"{pt} | None" if (optional or f.nullable) else pt
    extras: list[str] = []
    ml = max_len(f.kind)
    if ml:
        extras.append(f"max_length={ml}")
    if f.kind == "text":
        extras.append("max_length=65535")
    if f.kind.startswith("dec:"):
        p, s = f.kind.split(":")[1].split(",")
        extras.append(f"max_digits={p}")
        extras.append(f"decimal_places={s}")
    if f.enum is not None and all(isinstance(k, int) for k in f.enum):
        values = sorted(f.enum)
        if values == list(range(min(values), max(values) + 1)):
            extras.append(f"ge={min(values)}")
            extras.append(f"le={max(values)}")
        extras.append("description=" + repr(f.label + "：" + " / ".join(f"{v}={t}" for v, t in sorted(f.enum.items()))))
    elif f.enum is not None:
        extras.append(
            "description=" + repr(f.label + "：" + " / ".join(f"{v}={t}" for v, t in sorted(f.enum.items())))
        )
    else:
        extras.append(f"description={f.label!r}")
    body = ", ".join(extras)
    default = "None" if optional or f.nullable else "..."
    return f"    {f.name}: {ann} = Field({default}, {body})"


def query_line(f: F) -> str:
    pt = py_type(f.kind)
    extras = [f"description={f.label!r}"]
    if f.kind == "dt":
        # 时间列必须声明成**区间** ``list[datetime]``：``between`` 需要两个端点，
        # 标量 ``datetime`` 只能从 query string 收到一个值，``search_to_dict``
        # 发出 ``("between", <单个时间>)``，而 ``_resolve_condition`` 只在值是
        # 二元组时才生成条件，其余分支一律返回 ``[]`` —— 过滤器会被静默忽略。
        # 这与 ``BaseQueryParam.created_time: list[DateTimeStr]`` 保持同一形状。
        ann = "list[datetime] | None"
        extras.append("json_schema_extra={'q': 'between'}")
    else:
        ann = f"{pt} | None"
        if f.kind in ("int", "float") or f.enum is not None or f.kind.startswith("str:") or f.kind == "date":
            extras.append("json_schema_extra={'q': 'eq'}")
    return f"    {f.name}: {ann} = Field(None, {', '.join(extras)})"


def gen_schema(pkg: str, spec: dict) -> str:
    fields: list[F] = spec["fields"]
    out_imports = ["from app.modules.eldercare.base.schema import EldercareOutSchema, EldercareQueryBase"]
    need = {py_type(f.kind) for f in fields}
    typing_imports = sorted(t for t in need if t in {"datetime", "date", "Decimal"})
    cls = stem(pkg)

    create_lines = [field_line(f, optional=False) for f in fields]
    update_lines = [field_line(f, optional=True) for f in fields]
    out_lines = [field_line(f, optional=False) for f in fields]
    query_lines = [query_line(f) for f in fields]

    parts = [f'"""{spec["title"]} —— 数据契约（创建 / 更新 / 输出 / 查询）。\n\n'
             f'对应物理表 ``{spec["table_comment"]}``。金额字段单位一律为「分」。\n"""',
             ""]
    std = []
    # 同一模块的多个名字合成一行（``from datetime import date, datetime``）：
    # 拆成两行 ruff/isort 会报 I001，而这里每行只放一个名字的话，只要某张表
    # 同时有 date 和 datetime 列就必然踩到。
    dt_names = [n for n in ("date", "datetime") if n in typing_imports]
    if dt_names:
        std.append(f"from datetime import {', '.join(dt_names)}")
    if "Decimal" in typing_imports:
        std.append("from decimal import Decimal")
    if std:
        parts.append("\n".join(sorted(set(std))))
        parts.append("")
    parts.append("from pydantic import BaseModel, Field")
    parts.append("")
    parts.append("\n".join(out_imports))
    parts.append("")
    parts.append("")

    parts.append(f"class {cls}CreateSchema(BaseModel):")
    parts.append(f'    """创建{spec["title"]}。"""')
    parts.append("")
    parts.extend(create_lines)
    parts.append("")
    parts.append("")

    parts.append(f"class {cls}UpdateSchema(BaseModel):")
    parts.append(f'    """更新{spec["title"]}。\n\n'
                 f'    全字段可选：``CRUDBase.update`` 用 ``exclude_unset=True`` 取差异，\n'
                 f'    只有调用方显式提交的键才会被写库。显式传 ``null`` 表示清空该字段。')
    parts.append('    """')
    parts.append("")
    parts.extend(update_lines)
    parts.append("")
    parts.append("")

    parts.append(f"class {cls}OutSchema(EldercareOutSchema):")
    parts.append(f'    """{spec["title"]}输出。\n\n'
                 f'    继承 ``EldercareOutSchema`` 获得 id 与审计字段；\n'
                 f'    ``model_config`` 沿用基类的 ``from_attributes=True``，可直接由 ORM 对象构造。')
    parts.append('    """')
    parts.append("")
    parts.extend(out_lines)
    parts.append("")
    parts.append("")

    parts.append(f"class {cls}QueryParam(EldercareQueryBase):")
    parts.append(f'    """{spec["title"]}查询参数。\n\n'
                 f'    字段上的 ``json_schema_extra={{"q": ...}}`` 由 ``search_to_dict`` 读取，\n'
                 f'    翻译成 ``(操作符, 值)`` 元组交给 ``CRUDBase._resolve_condition``。')
    parts.append('    """')
    parts.append("")
    parts.extend(query_lines)
    parts.append("")
    return "\n".join(parts)


def gen_crud(pkg: str, spec: dict) -> str:
    cls = stem(pkg)
    return f'''"""{spec["title"]} —— 数据访问层。"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.modules.eldercare.base.crud import EldercareCRUD

from .model import {cls}Model
from .schema import {cls}CreateSchema, {cls}UpdateSchema


class {cls}CRUD(EldercareCRUD[{cls}Model, {cls}CreateSchema, {cls}UpdateSchema]):
    """{spec["title"]}数据层。

    泛型参数让 ``page(out_schema=...)`` / ``create(data=...)`` 在静态检查期就有类型，
    运行时行为全部继承自 ``EldercareCRUD`` —— 包括本域定制的软删除语义。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(model={cls}Model, auth=auth, db=db)
'''


def _model_module(model_cls: str) -> str:
    """ORM 类名 → 所在包名（与 ``MODEL_CLASS`` 反向对应）。"""
    for pkg, cls in MODEL_CLASS.items():
        if cls == model_cls:
            return pkg
    return re.sub(r"(?<!^)(?=[A-Z])", "_", model_cls.removesuffix("Model")).lower()


#: 手写段可能会用到的公共名字 → 所属模块。生成段与手写段合并后按「实际出现过」
#: 决定写哪几条 —— 少写会让重跑生成器把手写规则的依赖悄悄删掉，多写则过不了
#: ``ruff --select F401``（项目开了 ``fix = true``，它会直接把 import 删掉）。
_OPTIONAL_IMPORTS: dict[str, tuple[str, ...]] = {
    "datetime": ("UTC", "date", "datetime", "timedelta"),
    "re": ("re",),
    "json": ("json",),
    "sqlalchemy": ("and_", "func", "or_", "select", "update"),
}


def _used(name: str, *sources: str) -> bool:
    """``name`` 是否作为独立标识符出现在任一来源里。

    注释先被剥掉再匹配：手写段的注释里出现 ``# update 能过…`` 这种叙述，
    会让 ``update`` 被误判为「用到了」而多导一个未使用的名字（F401）。
    """
    for s in sources:
        stripped = "\n".join(line.split("#", 1)[0] for line in s.splitlines())
        if re.search(rf"(?<![\w.]){name}(?![\w])", stripped):
            return True
    return False


def _import_block(pkg: str, cls: str, refs: tuple, generated: str, tail: str, header: str = "") -> str:
    """按「生成段 + 手写段」实际用到的名字组装导入区。"""
    sources = (generated, header, tail)

    stdlib: list[str] = []
    for module, names in _OPTIONAL_IMPORTS.items():
        hit = sorted(n for n in names if _used(n, *sources))
        if not hit:
            continue
        if module == "sqlalchemy":
            continue
        # datetime 恒用 ``from datetime import datetime``：模块形式拿不到类，
        # 而手写段的类型标注（``datetime | None``）需要类本身。
        line = f"import {module}" if hit == [module] and module != "datetime" else f"from {module} import {', '.join(hit)}"
        stdlib.append(line)
    # ruff 的 isort 在同一个「标准库」块内把裸 ``import re`` 排在
    # ``from datetime import ...`` 之前（force-sort-within-sections 默认关闭）。
    stdlib.sort(key=lambda s: (1 if s.startswith("from ") else 0, s))

    sa_names = sorted(n for n in _OPTIONAL_IMPORTS["sqlalchemy"] if _used(n, *sources))
    sqlalchemy = f"from sqlalchemy import {', '.join(sa_names)}" if sa_names else ""

    # 被引用的上游模型：声明里的 + 手写段里按类名直接用到的
    models = {r[1] for r in refs}
    models |= set(re.findall(r"\b([A-Z]\w+Model)\b", header + tail)) - {f"{cls}Model"}
    model_imports = "".join(
        f"from app.modules.eldercare.{_model_module(m)}.model import {m}\n" for m in sorted(models)
    )
    base_import = "from app.modules.eldercare.base.service import EldercareService"
    if refs:
        base_import += ", Reference"
    exc_import = "from app.core.exceptions import CustomException\n" if _used("CustomException", *sources) else ""

    blocks = [
        "\n".join(stdlib),
        "\n".join(x for x in (sqlalchemy, "from sqlalchemy.ext.asyncio import AsyncSession") if x),
        # 绝对导入与相对导入必须分开成两块，且绝对块在前 —— 混在一块 isort
        # （ruff 的 I001）会把 ``from .crud`` 排到 ``from app.*`` 前面。
        "from app.core.base_schema import AuthSchema\n"
        f"{exc_import}"
        f"{base_import}\n"
        f"{model_imports}".rstrip("\n"),
        f"from .crud import {cls}CRUD\n"
        f"from .model import {cls}Model\n"
        f"from .schema import {cls}CreateSchema, {cls}OutSchema, {cls}UpdateSchema",
    ]
    return "\n\n".join(b for b in blocks if b.strip()) + "\n\n\n"


def gen_service(pkg: str, spec: dict, tail: str = "", header: str = "") -> str:
    """生成 service.py。

    生成的只是「声明 + 通用校验」这一层：业务码唯一性与引用完整性由基类
    ``check_write`` 统一执行，各表在 ``__init__`` 里用 ``code_field`` /
    ``references`` 声明即可。真正的业务规则（状态机、跨表勾稽、轨迹联动）
    手写在生成物之后，见 ``split_handwritten``。
    """
    cls = stem(pkg)
    code_field = spec["code_field"]
    search = spec["search"]
    refs: tuple = spec["references"]

    if refs:
        ref_lines = "".join(
            f'                Reference("{f}", {m}, "{label}"'
            + ("" if required else ", required=False")
            + "),\n"
            for f, m, label, required in refs
        )
        ref_arg = f"            references=(\n{ref_lines}            ),\n"
    else:
        ref_arg = ""
    # 没有对外业务码的表（code_field="id"）不会走编号查重，提示语也就没有意义
    unique_arg = (
        f'            unique_msg="{spec["unique_msg"]}",\n'
        if code_field != "id" and spec.get("unique_msg")
        else ""
    )

    class_body = f'''class {cls}Service(
    EldercareService[{cls}Model, {cls}CreateSchema, {cls}UpdateSchema, {cls}OutSchema]
):
    """{spec["title"]}服务。

    分页、关键字检索、编号唯一性与引用完整性校验都在 ``EldercareService``
    里完成，这里声明本表的业务码、可检索列与被引用的上游表。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud={cls}CRUD(auth, db),
            out_schema={cls}OutSchema,
            code_field="{code_field}",
            search_columns={search!r},
{ref_arg}{unique_arg}        )
'''
    doc = f'"""{spec["title"]} —— 服务层。"""\n\n'
    return doc + _import_block(pkg, cls, refs, class_body, tail, header) + class_body


def gen_controller(pkg: str, spec: dict) -> str:
    cls = stem(pkg)
    perm = spec["perm"]
    title = spec["title"]
    code_field = spec["code_field"]
    router = f"{cls}Router"

    extra_detail = ""
    if code_field != "id":
        extra_detail = f'''

@{router}.get(
    "/detail-by-code/{{{code_field}}}",
    summary="按业务码获取{title}详情",
    response_model=ResponseSchema[{cls}OutSchema],
)
async def get_{pkg}_by_code_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["{perm}:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    {code_field}: Annotated[str, Path(description="{title}业务码", max_length=32)],
) -> JSONResponse:
    result_dict: {cls}OutSchema = await {cls}Service(auth, db).detail_by_code(code={code_field})
    return SuccessResponse(data=result_dict, msg="获取{title}详情成功")
'''

    return f'''"""{title} —— HTTP 接口层。

路由前缀 ``/eldercare/{pkg.replace("_", "-")}``，权限标识 ``{perm}:*``。
控制器只做「取参 → 调 Service → 包响应」，不写业务规则，也不接触 ORM 对象。
"""

from typing import Annotated

from fastapi import APIRouter, Body, Depends, Path, Query, Security, status
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.response import ResponseSchema, SuccessResponse
from app.core.base_schema import AuthSchema, PageResultSchema, PaginationQueryParam
from app.core.dependencies import AuthPermission, db_getter
from app.core.router_class import OperationLogRoute

from .schema import (
    {cls}CreateSchema,
    {cls}OutSchema,
    {cls}QueryParam,
    {cls}UpdateSchema,
)
from .service import {cls}Service

{router} = APIRouter(route_class=OperationLogRoute, prefix="/{route_prefix(pkg)}", tags=["居家养老-{title}"])


@{router}.get("/detail/{{id}}", summary="获取{title}详情", response_model=ResponseSchema[{cls}OutSchema])
async def get_{pkg}_detail_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["{perm}:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
) -> JSONResponse:
    result_dict: {cls}OutSchema = await {cls}Service(auth, db).detail(id=id)
    return SuccessResponse(data=result_dict, msg="获取{title}详情成功")
{extra_detail}

@{router}.get("/list", summary="分页查询{title}", response_model=ResponseSchema[PageResultSchema[{cls}OutSchema]])
async def get_{pkg}_list_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["{perm}:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    page: Annotated[PaginationQueryParam, Depends()],
    search: Annotated[{cls}QueryParam, Query()],
) -> JSONResponse:
    result_dict: PageResultSchema[{cls}OutSchema] = await {cls}Service(auth, db).page(
        page_no=page.page_no,
        page_size=page.page_size,
        search=search,
        order_by=page.order_by,
    )
    return SuccessResponse(data=result_dict, msg="查询{title}列表成功")


@{router}.get("/all", summary="查询{title}全量列表", response_model=ResponseSchema[list[{cls}OutSchema]])
async def get_{pkg}_all_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["{perm}:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    search: Annotated[{cls}QueryParam, Query()],
) -> JSONResponse:
    result_list: list[{cls}OutSchema] = await {cls}Service(auth, db).get_list(search=search)
    return SuccessResponse(data=result_list, msg="查询{title}列表成功")


@{router}.post(
    "/create",
    status_code=status.HTTP_201_CREATED,
    summary="创建{title}",
    response_model=ResponseSchema[{cls}OutSchema],
)
async def create_{pkg}_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["{perm}:create"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    data: Annotated[{cls}CreateSchema, Body(description="{title}创建参数")],
) -> JSONResponse:
    result_dict: {cls}OutSchema = await {cls}Service(auth, db).create(data=data)
    return SuccessResponse(data=result_dict, msg="创建{title}成功")


@{router}.put("/update/{{id}}", summary="修改{title}", response_model=ResponseSchema[{cls}OutSchema])
async def update_{pkg}_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["{perm}:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
    data: Annotated[{cls}UpdateSchema, Body(description="{title}修改参数")],
) -> JSONResponse:
    result_dict: {cls}OutSchema = await {cls}Service(auth, db).update(id=id, data=data)
    return SuccessResponse(data=result_dict, msg="修改{title}成功")


@{router}.delete("/delete", summary="删除{title}", response_model=ResponseSchema[None])
async def delete_{pkg}_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["{perm}:delete"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await {cls}Service(auth, db).delete(ids=ids)
    return SuccessResponse(msg="删除{title}成功")


@{router}.patch("/restore", summary="恢复{title}", response_model=ResponseSchema[None])
async def restore_{pkg}_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["{perm}:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await {cls}Service(auth, db).restore(ids=ids)
    return SuccessResponse(msg="恢复{title}成功")
'''


def gen_registry() -> None:
    lines = [
        '"""居家养老业务域 —— 路由与模型导出注册表。',
        "",
        "本文件由 ``gen_modules.py`` 生成，只做两件事：",
        "",
        "1. 汇总 21 个模块的 ``*Router`` 与 1 个只读统计路由，供 ``app/api/v1/routers.py`` 挂到 ``/eldercare`` 前缀下；",
        "2. 汇总 21 个 ``*Model``，让 ``from app.modules.eldercare import MODELS`` 能一次拿到全部映射类。",
        "",
        "统计模块没有物理表，因此只进 ``ELDERCARE_ROUTERS``、不进 ``MODELS``。",
        "",
        "新增模块时改 ``gen_modules.py`` 的 MODULES 规格再重跑，不需要手工维护本文件。",
        '"""',
        "",
    ]
    # 路由与模型 import 合成一个块并按模块路径排序，保证 ``ruff check`` 的 I001 恒过；
    # 模块顺序仍以 MODULES / EXTRA_ROUTERS 为准体现在下方 ELDERCARE_ROUTERS、MODELS 列表里。
    imports: list[str] = []
    for pkg in MODULES:
        imports.append(f"from app.modules.eldercare.{pkg}.controller import {stem(pkg)}Router")
    for pkg, router_name in EXTRA_ROUTERS:
        imports.append(f"from app.modules.eldercare.{pkg}.controller import {router_name}")
    for pkg in MODULES:
        model_name = MODEL_CLASS.get(pkg, stem(pkg) + "Model")
        imports.append(f"from app.modules.eldercare.{pkg}.model import {model_name}")
    lines.extend(sorted(imports))
    lines.append("")

    lines.append("ELDERCARE_ROUTERS = [")
    for pkg in MODULES:
        lines.append(f"    {stem(pkg)}Router,")
    for _pkg, router_name in EXTRA_ROUTERS:
        lines.append(f"    {router_name},")
    lines.append("]")
    lines.append("")

    lines.append("MODELS = [")
    for pkg in MODULES:
        model_name = MODEL_CLASS.get(pkg, stem(pkg) + "Model")
        lines.append(f"    {model_name},")
    lines.append("]")
    lines.append("")

    lines.append('__all__ = ["ELDERCARE_ROUTERS", "MODELS"]')
    lines.append("")
    (ROOT / "__init__.py").write_text("\n".join(lines), encoding="utf-8")


KEEP_MARK = "    # ── 手写业务规则以下由开发者维护，生成器只追加、不覆盖 ──\n"

#: 模块级手写段：位于最后一个 import 之后、``class XService(`` 之前。
#: 典型内容是手写段要用的模块级常量（如 ``_MONTH_RE = re.compile(...)``）。
#: 这些名字不属于类的任何成员，``KEEP_MARK`` 之后的「类尾」抓不到它们 ——
#: 若只保留类尾，每次重跑生成器都会把这类常量连同 ``import re`` 一起抹掉，
#: 而症状是运行期 ``NameError``，不是生成期的报错。
_HEADER_RE = re.compile(r"\A(?:[^\n]*\n)*?(class\s+\w+Service\b)", re.M)


def _split_tail(old: str) -> str:
    idx = old.find(KEEP_MARK)
    return "" if idx < 0 else old[idx + len(KEEP_MARK):]


def _split_header(old: str) -> str:
    """取出旧文件的模块级手写段（import 之后、类定义之前）。"""
    m = _HEADER_RE.search(old)
    if not m:
        return ""
    head = old[: m.start(1)]
    # 逐行扫描，丢掉 docstring / import / 空行，剩下的就是手写的模块级语句
    kept: list[str] = []
    in_doc = False
    for line in head.splitlines():
        s = line.strip()
        if not in_doc and (s.startswith('"""') or s.startswith("'''")):
            in_doc = not (s.endswith('"""') and len(s) > 3) and not (s.endswith("'''") and len(s) > 3)
            continue
        if in_doc:
            if s.endswith('"""') or s.endswith("'''"):
                in_doc = False
            continue
        if not s or s.startswith("#"):
            continue
        if s.startswith(("import ", "from ")):
            continue
        kept.append(line)
    return "\n".join(kept).strip("\n")


def split_handwritten(path: Path, generated: str) -> str:
    """合并「生成段」与「手写段」。

    业务规则（状态机、跨表勾稽、轨迹联动）不该塞进模板字符串里 —— 模板越写
    越像一门小语言，读的人反而不知道最终代码长什么样。约定：``service.py``
    里 ``KEEP_MARK`` 之后的全部内容视为手写段，重跑生成器时原样保留。

    另有两处也属于手写内容，必须一并保留，否则重跑即丢：

    - **模块级语句**（import 与类定义之间，如 ``_MONTH_RE``）—— 见 ``_split_header``；
    - **类体内的其它成员**（``__init__`` 之外的辅助方法、类常量），由调用方
      通过 ``gen_service(..., tail=...)`` 之外的 ``header`` 参数传入。

    生成段（docstring / import / ``__init__``）始终是重写目标，因此
    ``_import_block`` 必须把保留下来的手写段也算进「用到了哪些名字」。
    """
    if not path.exists():
        return generated
    old = path.read_text(encoding="utf-8")
    header = _split_header(old)
    tail = _split_tail(old)
    return _compose(generated, header, tail) if (header or tail) else generated


def _compose(generated: str, header: str, tail: str) -> str:
    """把生成段、模块级手写段、类尾手写段拼成一个文件。"""
    if not header:
        return generated.rstrip("\n") + ("\n\n" + KEEP_MARK + tail.rstrip("\n") + "\n" if tail else "\n")
    # 生成段 = docstring + import + "\n\n\n" + 类体
    marker = "\n\n\n"
    idx = generated.find(marker)
    if idx < 0:
        return generated.rstrip("\n") + "\n"
    imports, body = generated[:idx], generated[idx + len(marker):]
    out = imports.rstrip("\n") + "\n\n" + header.strip("\n") + "\n\n\n" + body.rstrip("\n") + "\n"
    if tail:
        out += "\n" + KEEP_MARK + tail.rstrip("\n") + "\n"
    return out


def main() -> None:
    for pkg, spec in MODULES.items():
        d = ROOT / pkg
        if not d.exists():
            raise SystemExit(f"模块目录不存在：{d}")
        (d / "schema.py").write_text(gen_schema(pkg, spec), encoding="utf-8")
        (d / "crud.py").write_text(gen_crud(pkg, spec), encoding="utf-8")
        svc = d / "service.py"
        old = svc.read_text(encoding="utf-8") if svc.exists() else ""
        header, tail = _split_header(old), _split_tail(old)
        svc.write_text(split_handwritten(svc, gen_service(pkg, spec, tail, header)), encoding="utf-8")
        (d / "controller.py").write_text(gen_controller(pkg, spec), encoding="utf-8")
        for _ in ("schema", "crud", "service", "controller"):
            init = d / "__init__.py"
            if not init.exists():
                init.write_text("", encoding="utf-8")
        print(f"  生成 {pkg:14s} schema/crud/service/controller")
    gen_registry()
    print(f"共 {len(MODULES)} 个模块，{len(MODULES) * 4} 个文件 + __init__.py")


if __name__ == "__main__":
    main()
