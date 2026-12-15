"""服务工单 —— HTTP 接口层。

路由前缀 ``/eldercare/order``，权限标识 ``module_eldercare:order:*``。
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
    OrderCreateSchema,
    OrderOutSchema,
    OrderQueryParam,
    OrderUpdateSchema,
)
from .service import OrderService

OrderRouter = APIRouter(route_class=OperationLogRoute, prefix="/order", tags=["居家养老-服务工单"])


@OrderRouter.get("/detail/{id}", summary="获取服务工单详情", response_model=ResponseSchema[OrderOutSchema])
async def get_order_detail_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:order:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
) -> JSONResponse:
    result_dict: OrderOutSchema = await OrderService(auth, db).detail(id=id)
    return SuccessResponse(data=result_dict, msg="获取服务工单详情成功")


@OrderRouter.get(
    "/detail-by-code/{order_id}",
    summary="按业务码获取服务工单详情",
    response_model=ResponseSchema[OrderOutSchema],
)
async def get_order_by_code_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:order:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    order_id: Annotated[str, Path(description="服务工单业务码", max_length=32)],
) -> JSONResponse:
    result_dict: OrderOutSchema = await OrderService(auth, db).detail_by_code(code=order_id)
    return SuccessResponse(data=result_dict, msg="获取服务工单详情成功")


@OrderRouter.get("/list", summary="分页查询服务工单", response_model=ResponseSchema[PageResultSchema[OrderOutSchema]])
async def get_order_list_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:order:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    page: Annotated[PaginationQueryParam, Depends()],
    search: Annotated[OrderQueryParam, Query()],
) -> JSONResponse:
    result_dict: PageResultSchema[OrderOutSchema] = await OrderService(auth, db).page(
        page_no=page.page_no,
        page_size=page.page_size,
        search=search,
        order_by=page.order_by,
    )
    return SuccessResponse(data=result_dict, msg="查询服务工单列表成功")


@OrderRouter.get("/all", summary="查询服务工单全量列表", response_model=ResponseSchema[list[OrderOutSchema]])
async def get_order_all_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:order:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    search: Annotated[OrderQueryParam, Query()],
) -> JSONResponse:
    result_list: list[OrderOutSchema] = await OrderService(auth, db).get_list(search=search)
    return SuccessResponse(data=result_list, msg="查询服务工单列表成功")


@OrderRouter.post(
    "/create",
    status_code=status.HTTP_201_CREATED,
    summary="创建服务工单",
    response_model=ResponseSchema[OrderOutSchema],
)
async def create_order_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:order:create"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    data: Annotated[OrderCreateSchema, Body(description="服务工单创建参数")],
) -> JSONResponse:
    result_dict: OrderOutSchema = await OrderService(auth, db).create(data=data)
    return SuccessResponse(data=result_dict, msg="创建服务工单成功")


@OrderRouter.put("/update/{id}", summary="修改服务工单", response_model=ResponseSchema[OrderOutSchema])
async def update_order_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:order:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
    data: Annotated[OrderUpdateSchema, Body(description="服务工单修改参数")],
) -> JSONResponse:
    result_dict: OrderOutSchema = await OrderService(auth, db).update(id=id, data=data)
    return SuccessResponse(data=result_dict, msg="修改服务工单成功")


@OrderRouter.delete("/delete", summary="删除服务工单", response_model=ResponseSchema[None])
async def delete_order_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:order:delete"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await OrderService(auth, db).delete(ids=ids)
    return SuccessResponse(msg="删除服务工单成功")


@OrderRouter.patch("/restore", summary="恢复服务工单", response_model=ResponseSchema[None])
async def restore_order_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:order:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await OrderService(auth, db).restore(ids=ids)
    return SuccessResponse(msg="恢复服务工单成功")
