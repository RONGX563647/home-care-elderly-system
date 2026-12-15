"""智能设备 —— HTTP 接口层。

路由前缀 ``/eldercare/device``，权限标识 ``module_eldercare:device:*``。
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
    DeviceCreateSchema,
    DeviceOutSchema,
    DeviceQueryParam,
    DeviceUpdateSchema,
)
from .service import DeviceService

DeviceRouter = APIRouter(route_class=OperationLogRoute, prefix="/device", tags=["居家养老-智能设备"])


@DeviceRouter.get("/detail/{id}", summary="获取智能设备详情", response_model=ResponseSchema[DeviceOutSchema])
async def get_device_detail_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:device:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
) -> JSONResponse:
    result_dict: DeviceOutSchema = await DeviceService(auth, db).detail(id=id)
    return SuccessResponse(data=result_dict, msg="获取智能设备详情成功")


@DeviceRouter.get(
    "/detail-by-code/{device_id}",
    summary="按业务码获取智能设备详情",
    response_model=ResponseSchema[DeviceOutSchema],
)
async def get_device_by_code_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:device:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    device_id: Annotated[str, Path(description="智能设备业务码", max_length=32)],
) -> JSONResponse:
    result_dict: DeviceOutSchema = await DeviceService(auth, db).detail_by_code(code=device_id)
    return SuccessResponse(data=result_dict, msg="获取智能设备详情成功")


@DeviceRouter.get("/list", summary="分页查询智能设备", response_model=ResponseSchema[PageResultSchema[DeviceOutSchema]])
async def get_device_list_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:device:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    page: Annotated[PaginationQueryParam, Depends()],
    search: Annotated[DeviceQueryParam, Query()],
) -> JSONResponse:
    result_dict: PageResultSchema[DeviceOutSchema] = await DeviceService(auth, db).page(
        page_no=page.page_no,
        page_size=page.page_size,
        search=search,
        order_by=page.order_by,
    )
    return SuccessResponse(data=result_dict, msg="查询智能设备列表成功")


@DeviceRouter.get("/all", summary="查询智能设备全量列表", response_model=ResponseSchema[list[DeviceOutSchema]])
async def get_device_all_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:device:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    search: Annotated[DeviceQueryParam, Query()],
) -> JSONResponse:
    result_list: list[DeviceOutSchema] = await DeviceService(auth, db).get_list(search=search)
    return SuccessResponse(data=result_list, msg="查询智能设备列表成功")


@DeviceRouter.post(
    "/create",
    status_code=status.HTTP_201_CREATED,
    summary="创建智能设备",
    response_model=ResponseSchema[DeviceOutSchema],
)
async def create_device_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:device:create"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    data: Annotated[DeviceCreateSchema, Body(description="智能设备创建参数")],
) -> JSONResponse:
    result_dict: DeviceOutSchema = await DeviceService(auth, db).create(data=data)
    return SuccessResponse(data=result_dict, msg="创建智能设备成功")


@DeviceRouter.put("/update/{id}", summary="修改智能设备", response_model=ResponseSchema[DeviceOutSchema])
async def update_device_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:device:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
    data: Annotated[DeviceUpdateSchema, Body(description="智能设备修改参数")],
) -> JSONResponse:
    result_dict: DeviceOutSchema = await DeviceService(auth, db).update(id=id, data=data)
    return SuccessResponse(data=result_dict, msg="修改智能设备成功")


@DeviceRouter.delete("/delete", summary="删除智能设备", response_model=ResponseSchema[None])
async def delete_device_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:device:delete"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await DeviceService(auth, db).delete(ids=ids)
    return SuccessResponse(msg="删除智能设备成功")


@DeviceRouter.patch("/restore", summary="恢复智能设备", response_model=ResponseSchema[None])
async def restore_device_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:device:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await DeviceService(auth, db).restore(ids=ids)
    return SuccessResponse(msg="恢复智能设备成功")
