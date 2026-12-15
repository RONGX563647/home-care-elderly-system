"""统计报表 —— HTTP 接口层。

路由前缀 ``/eldercare/stats``，权限标识 ``module_eldercare:stats:*``。
四个接口都是只读 GET：报表不产生业务数据，写接口一律不存在。
控制器只做「取参 → 调 Service → 包响应」，不写业务规则。
"""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Security
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.response import ResponseSchema, SuccessResponse
from app.core.base_schema import AuthSchema
from app.core.dependencies import AuthPermission, db_getter
from app.core.router_class import OperationLogRoute

from .schema import OverviewOutSchema, ReconcileOutSchema, ReportOutSchema, SettleOutSchema
from .service import StatsService

StatsRouter = APIRouter(route_class=OperationLogRoute, prefix="/stats", tags=["居家养老-统计"])

_MONTH_DESCRIPTION = "统计月份，格式 yyyy-MM"


@StatsRouter.get("/overview", summary="获取总览统计数据", response_model=ResponseSchema[OverviewOutSchema])
async def get_stats_overview_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:stats:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
) -> JSONResponse:
    result_dict: OverviewOutSchema = await StatsService(auth, db).overview()
    return SuccessResponse(data=result_dict, msg="获取总览统计数据成功")


@StatsRouter.get("/settle", summary="获取月度结算汇总", response_model=ResponseSchema[SettleOutSchema])
async def get_stats_settle_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:stats:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    month: Annotated[str, Query(description=_MONTH_DESCRIPTION)],
) -> JSONResponse:
    result_dict: SettleOutSchema = await StatsService(auth, db).settle(month=month)
    return SuccessResponse(data=result_dict, msg="获取月度结算汇总成功")


@StatsRouter.get("/reconcile", summary="获取月度对账结果", response_model=ResponseSchema[ReconcileOutSchema])
async def get_stats_reconcile_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:stats:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    month: Annotated[str, Query(description=_MONTH_DESCRIPTION)],
) -> JSONResponse:
    result_dict: ReconcileOutSchema = await StatsService(auth, db).reconcile(month=month)
    return SuccessResponse(data=result_dict, msg="获取月度对账结果成功")


@StatsRouter.get("/report", summary="获取区间统计报表", response_model=ResponseSchema[ReportOutSchema])
async def get_stats_report_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:stats:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    start: Annotated[date | None, Query(description="起始日期 YYYY-MM-DD（含），缺省为本月 1 日")] = None,
    end: Annotated[date | None, Query(description="截止日期 YYYY-MM-DD（含），缺省为今天")] = None,
) -> JSONResponse:
    result_dict: ReportOutSchema = await StatsService(auth, db).report(start=start, end=end)
    return SuccessResponse(data=result_dict, msg="获取区间统计报表成功")
