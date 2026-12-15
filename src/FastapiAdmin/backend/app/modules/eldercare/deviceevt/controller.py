"""设备事件 —— HTTP 接口层。

路由前缀 ``/eldercare/deviceevt``，权限标识 ``module_eldercare:deviceevt:*``。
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
    DeviceEventCreateSchema,
    DeviceEventOutSchema,
    DeviceEventQueryParam,
    DeviceEventUpdateSchema,
)
from .service import DeviceEventService

DeviceEventRouter = APIRouter(route_class=OperationLogRoute, prefix="/device-event", tags=["居家养老-设备事件"])


@DeviceEventRouter.get("/detail/{id}", summary="获取设备事件详情", response_model=ResponseSchema[DeviceEventOutSchema])
async def get_deviceevt_detail_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:deviceevt:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
) -> JSONResponse:
    result_dict: DeviceEventOutSchema = await DeviceEventService(auth, db).detail(id=id)
    return SuccessResponse(data=result_dict, msg="获取设备事件详情成功")


@DeviceEventRouter.get("/list", summary="分页查询设备事件", response_model=ResponseSchema[PageResultSchema[DeviceEventOutSchema]])
async def get_deviceevt_list_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:deviceevt:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    page: Annotated[PaginationQueryParam, Depends()],
    search: Annotated[DeviceEventQueryParam, Query()],
) -> JSONResponse:
    result_dict: PageResultSchema[DeviceEventOutSchema] = await DeviceEventService(auth, db).page(
        page_no=page.page_no,
        page_size=page.page_size,
        search=search,
        order_by=page.order_by,
    )
    return SuccessResponse(data=result_dict, msg="查询设备事件列表成功")


@DeviceEventRouter.get("/all", summary="查询设备事件全量列表", response_model=ResponseSchema[list[DeviceEventOutSchema]])
async def get_deviceevt_all_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:deviceevt:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    search: Annotated[DeviceEventQueryParam, Query()],
) -> JSONResponse:
    result_list: list[DeviceEventOutSchema] = await DeviceEventService(auth, db).get_list(search=search)
    return SuccessResponse(data=result_list, msg="查询设备事件列表成功")


@DeviceEventRouter.post(
    "/create",
    status_code=status.HTTP_201_CREATED,
    summary="创建设备事件",
    response_model=ResponseSchema[DeviceEventOutSchema],
)
async def create_deviceevt_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:deviceevt:create"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    data: Annotated[DeviceEventCreateSchema, Body(description="设备事件创建参数")],
) -> JSONResponse:
    result_dict: DeviceEventOutSchema = await DeviceEventService(auth, db).create(data=data)
    return SuccessResponse(data=result_dict, msg="创建设备事件成功")


@DeviceEventRouter.put("/update/{id}", summary="修改设备事件", response_model=ResponseSchema[DeviceEventOutSchema])
async def update_deviceevt_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:deviceevt:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
    data: Annotated[DeviceEventUpdateSchema, Body(description="设备事件修改参数")],
) -> JSONResponse:
    result_dict: DeviceEventOutSchema = await DeviceEventService(auth, db).update(id=id, data=data)
    return SuccessResponse(data=result_dict, msg="修改设备事件成功")


@DeviceEventRouter.delete("/delete", summary="删除设备事件", response_model=ResponseSchema[None])
async def delete_deviceevt_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:deviceevt:delete"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await DeviceEventService(auth, db).delete(ids=ids)
    return SuccessResponse(msg="删除设备事件成功")


@DeviceEventRouter.patch("/restore", summary="恢复设备事件", response_model=ResponseSchema[None])
async def restore_deviceevt_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:deviceevt:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await DeviceEventService(auth, db).restore(ids=ids)
    return SuccessResponse(msg="恢复设备事件成功")
