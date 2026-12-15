"""统计报表 —— 数据契约（总览 / 结算 / 对账 / 报表）。

统计模块只有读接口，没有对应的物理表，因此本文件里没有 Create / Update /
QueryParam：四个出参模型就是四条只读接口的完整契约。
金额字段沿用本域口径，单位一律为「分」。
"""

from pydantic import BaseModel, Field


class StatusCountSchema(BaseModel):
    """按状态分组的一行计数。

    ``label`` 由后端给出中文名而不是让前端查表：同一状态值在工单、账单上
    含义不同，跨页面的口径必须只有一个来源，否则前端各自维护一张映射表，
    迟早出现「订单页显示已结算、报表页显示已完成」这种对不上的情况。
    """

    status: int = Field(..., description="状态值")
    label: str = Field(..., description="状态中文名")
    count: int = Field(..., description="该状态的记录数")


class CategoryCountSchema(BaseModel):
    """按六助分类分组的一行计数与金额。"""

    category: int = Field(..., description="六助分类：1=助餐 / 2=助浴 / 3=助洁 / 4=助医 / 5=助行 / 6=助急")
    label: str = Field(..., description="分类中文名")
    count: int = Field(..., description="该分类的工单数")
    amount: int = Field(..., description="该分类的工单总额（分）")


class WeekCountSchema(BaseModel):
    """近 7 天工单量：``labels`` 与 ``counts`` 一一对应。

    拆成两个平行数组而不是 ``[{date, count}]``，是直接对齐 ECharts
    折线图的 ``xAxis.data`` + ``series.data``，前端不必再 map 一次。
    """

    labels: list[str] = Field(..., description="日期标签 MM-DD，共 7 个，末位为今天")
    counts: list[int] = Field(..., description="对应日期的工单数，共 7 个")


class ElderOverviewSchema(BaseModel):
    """老人档案总览。"""

    total: int = Field(..., description="在册老人数（不含已删除）")
    in_service: int = Field(..., description="在服务老人数（service_status=1）")


class OrderOverviewSchema(BaseModel):
    """工单总览。"""

    total: int = Field(..., description="工单总数")
    unpaid: int = Field(..., description="完成但未结算的工单数（status=4）")
    by_status: list[StatusCountSchema] = Field(..., description="按状态分组的工单数，按状态值升序")


class AlertOverviewSchema(BaseModel):
    """预警总览。"""

    total: int = Field(..., description="预警总数")
    open: int = Field(..., description="待响应 / 已响应但未处置的预警数（status 0 或 1）")
    overtime: int = Field(..., description="未闭环且已超出该等级响应时限的预警数")


class CaregiverOverviewSchema(BaseModel):
    """护理员总览。"""

    total: int = Field(..., description="护理员总数")
    on_duty: int = Field(..., description="在岗护理员数（work_status 0 空闲 / 1 服务中）")


class ProviderOverviewSchema(BaseModel):
    """服务商总览。"""

    total: int = Field(..., description="服务商总数")
    active: int = Field(..., description="在营服务商数（status=0）")


class OverviewOutSchema(BaseModel):
    """总览工作台出参。"""

    today: str = Field(..., description="统计基准日 YYYY-MM-DD（服务器展示时区）")
    elder: ElderOverviewSchema = Field(..., description="老人档案总览")
    order: OrderOverviewSchema = Field(..., description="工单总览")
    alert: AlertOverviewSchema = Field(..., description="预警总览")
    caregiver: CaregiverOverviewSchema = Field(..., description="护理员总览")
    provider: ProviderOverviewSchema = Field(..., description="服务商总览")
    week: WeekCountSchema = Field(..., description="近 7 天工单量")
    pending_settle: int = Field(..., description="待结算工单数（status=4）")


class SettleTotalsSchema(BaseModel):
    """结算汇总合计。"""

    orders: int = Field(..., description="结算周期内工单总数")
    amount: int = Field(..., description="工单总额（分）")
    subsidy: int = Field(..., description="补贴金额（分）")
    self: int = Field(..., description="自费金额（分）")


class SettleRowSchema(BaseModel):
    """按服务商汇总的一行结算数据。"""

    provider_id: str = Field(..., description="服务商ID")
    provider_name: str = Field(..., description="服务商名称")
    orders: int = Field(..., description="该服务商本月工单数")
    amount: int = Field(..., description="工单总额（分）")
    subsidy: int = Field(..., description="补贴金额（分）")
    self: int = Field(..., description="自费金额（分）")
    status: str = Field(..., description="对账状态：已对账 / 待对账 / 差异挂起")


class SettleOutSchema(BaseModel):
    """月度结算汇总出参。"""

    month: str = Field(..., description="结算月份 YYYY-MM")
    totals: SettleTotalsSchema = Field(..., description="全部服务商合计")
    rows: list[SettleRowSchema] = Field(..., description="按服务商汇总，按金额降序")


class ReconcileCheckSchema(BaseModel):
    """一条勾稽校验的汇总结果。"""

    key: str = Field(..., description="校验标识：order_amount / bill_vs_order / payment_vs_bill / subsidy_vs_order")
    label: str = Field(..., description="校验中文名")
    total: int = Field(..., description="参与校验的行数")
    passed: int = Field(..., description="勾稽一致的行数")
    failed: int = Field(..., description="勾稽不一致的行数")
    ok: bool = Field(..., description="是否全部一致（无数据也算一致）")


class ReconcileDiscrepancySchema(BaseModel):
    """一条勾稽差异明细。

    三类业务主键都允许为空：不同校验各自能定位到的粒度不同 ——
    工单级勾稽只有 ``order_id``，支付对账还要指到具体哪条流水。
    """

    kind: str = Field(..., description="差异类型，与 ReconcileCheckSchema.key 对应")
    order_id: str | None = Field(None, description="工单ID")
    bill_id: str | None = Field(None, description="账单ID")
    payment_id: int | None = Field(None, description="支付流水主键ID")
    expected: int = Field(..., description="按上游口径应有的金额（分）")
    actual: int = Field(..., description="实际落库的金额（分）")
    detail: str = Field(..., description="差异说明")


class ReconcileOutSchema(BaseModel):
    """月度对账出参。"""

    month: str = Field(..., description="对账月份 YYYY-MM")
    checks: list[ReconcileCheckSchema] = Field(..., description="四项勾稽校验的汇总")
    discrepancies: list[ReconcileDiscrepancySchema] = Field(..., description="差异明细，最多 50 条")


class ReportOrderSchema(BaseModel):
    """报表区间内的工单统计。"""

    total: int = Field(..., description="工单总数")
    amount: int = Field(..., description="工单总额（分）")
    subsidy: int = Field(..., description="补贴金额（分）")
    self: int = Field(..., description="自费金额（分）")
    by_category: list[CategoryCountSchema] = Field(..., description="按六助分类分组")
    by_status: list[StatusCountSchema] = Field(..., description="按状态分组")


class ReportAlertSchema(BaseModel):
    """报表区间内的预警统计。"""

    total: int = Field(..., description="预警总数")
    avg_response_minutes: float = Field(..., description="已响应预警的平均响应时长（分钟，保留 1 位小数）")
    overtime: int = Field(..., description="超出响应时限的预警数")


class ReportProviderSchema(BaseModel):
    """报表区间内按服务商的产能与信用。"""

    provider_id: str = Field(..., description="服务商ID")
    provider_name: str = Field(..., description="服务商名称")
    score: int = Field(..., description="信用分（t_provider.credit_score）")
    orders: int = Field(..., description="区间内工单数")
    amount: int = Field(..., description="区间内工单总额（分）")


class ReportMonthSchema(BaseModel):
    """报表区间内按自然月分桶的一行。"""

    month: str = Field(..., description="月份 YYYY-MM")
    orders: int = Field(..., description="该月工单数")
    amount: int = Field(..., description="该月工单总额（分）")


class ReportOutSchema(BaseModel):
    """区间统计报表出参。"""

    start: str = Field(..., description="统计起始日 YYYY-MM-DD（含）")
    end: str = Field(..., description="统计截止日 YYYY-MM-DD（含）")
    order: ReportOrderSchema = Field(..., description="工单统计")
    alert: ReportAlertSchema = Field(..., description="预警统计")
    provider: list[ReportProviderSchema] = Field(..., description="服务商排行，按工单数降序")
    months: list[ReportMonthSchema] = Field(..., description="按自然月分桶")
