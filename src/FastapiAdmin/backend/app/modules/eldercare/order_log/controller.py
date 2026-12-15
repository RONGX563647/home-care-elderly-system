"""工单轨迹 —— HTTP 接口层。

路由前缀 ``/eldercare/order-log``，权限标识 ``module_eldercare:order_log:*``。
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
    OrderLogCreateSchema,
    OrderLogOutSchema,
    OrderLogQueryParam,
    OrderLogUpdateSchema,
)
from .service import OrderLogService

OrderLogRouter = APIRouter(route_class=OperationLogRoute, prefix="/order-log", tags=["居家养老-工单轨迹"])


@OrderLogRouter.get("/detail/{id}", summary="获取工单轨迹详情", response_model=ResponseSchema[OrderLogOutSchema])
async def get_order_log_detail_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:order_log:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
) -> JSONResponse:
    result_dict: OrderLogOutSchema = await OrderLogService(auth, db).detail(id=id)
    return SuccessResponse(data=result_dict, msg="获取工单轨迹详情成功")


@OrderLogRouter.get("/list", summary="分页查询工单轨迹", response_model=ResponseSchema[PageResultSchema[OrderLogOutSchema]])
async def get_order_log_list_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:order_log:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    page: Annotated[PaginationQueryParam, Depends()],
    search: Annotated[OrderLogQueryParam, Query()],
) -> JSONResponse:
    result_dict: PageResultSchema[OrderLogOutSchema] = await OrderLogService(auth, db).page(
        page_no=page.page_no,
        page_size=page.page_size,
        search=search,
        order_by=page.order_by,
    )
    return SuccessResponse(data=result_dict, msg="查询工单轨迹列表成功")


@OrderLogRouter.get("/all", summary="查询工单轨迹全量列表", response_model=ResponseSchema[list[OrderLogOutSchema]])
async def get_order_log_all_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:order_log:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    search: Annotated[OrderLogQueryParam, Query()],
) -> JSONResponse:
    result_list: list[OrderLogOutSchema] = await OrderLogService(auth, db).get_list(search=search)
    return SuccessResponse(data=result_list, msg="查询工单轨迹列表成功")


@OrderLogRouter.post(
    "/create",
    status_code=status.HTTP_201_CREATED,
    summary="创建工单轨迹",
    response_model=ResponseSchema[OrderLogOutSchema],
)
async def create_order_log_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:order_log:create"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    data: Annotated[OrderLogCreateSchema, Body(description="工单轨迹创建参数")],
) -> JSONResponse:
    result_dict: OrderLogOutSchema = await OrderLogService(auth, db).create(data=data)
    return SuccessResponse(data=result_dict, msg="创建工单轨迹成功")


@OrderLogRouter.put("/update/{id}", summary="修改工单轨迹", response_model=ResponseSchema[OrderLogOutSchema])
async def update_order_log_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:order_log:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
    data: Annotated[OrderLogUpdateSchema, Body(description="工单轨迹修改参数")],
) -> JSONResponse:
    result_dict: OrderLogOutSchema = await OrderLogService(auth, db).update(id=id, data=data)
    return SuccessResponse(data=result_dict, msg="修改工单轨迹成功")


@OrderLogRouter.delete("/delete", summary="删除工单轨迹", response_model=ResponseSchema[None])
async def delete_order_log_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:order_log:delete"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await OrderLogService(auth, db).delete(ids=ids)
    return SuccessResponse(msg="删除工单轨迹成功")


@OrderLogRouter.patch("/restore", summary="恢复工单轨迹", response_model=ResponseSchema[None])
async def restore_order_log_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:order_log:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await OrderLogService(auth, db).restore(ids=ids)
    return SuccessResponse(msg="恢复工单轨迹成功")
