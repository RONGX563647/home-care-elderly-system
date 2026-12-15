"""住址网格 —— HTTP 接口层。

路由前缀 ``/eldercare/address``，权限标识 ``module_eldercare:address:*``。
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
    AddressCreateSchema,
    AddressOutSchema,
    AddressQueryParam,
    AddressUpdateSchema,
)
from .service import AddressService

AddressRouter = APIRouter(route_class=OperationLogRoute, prefix="/address", tags=["居家养老-住址网格"])


@AddressRouter.get("/detail/{id}", summary="获取住址网格详情", response_model=ResponseSchema[AddressOutSchema])
async def get_address_detail_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:address:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
) -> JSONResponse:
    result_dict: AddressOutSchema = await AddressService(auth, db).detail(id=id)
    return SuccessResponse(data=result_dict, msg="获取住址网格详情成功")


@AddressRouter.get(
    "/detail-by-code/{address_id}",
    summary="按业务码获取住址网格详情",
    response_model=ResponseSchema[AddressOutSchema],
)
async def get_address_by_code_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:address:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    address_id: Annotated[str, Path(description="住址网格业务码", max_length=32)],
) -> JSONResponse:
    result_dict: AddressOutSchema = await AddressService(auth, db).detail_by_code(code=address_id)
    return SuccessResponse(data=result_dict, msg="获取住址网格详情成功")


@AddressRouter.get("/list", summary="分页查询住址网格", response_model=ResponseSchema[PageResultSchema[AddressOutSchema]])
async def get_address_list_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:address:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    page: Annotated[PaginationQueryParam, Depends()],
    search: Annotated[AddressQueryParam, Query()],
) -> JSONResponse:
    result_dict: PageResultSchema[AddressOutSchema] = await AddressService(auth, db).page(
        page_no=page.page_no,
        page_size=page.page_size,
        search=search,
        order_by=page.order_by,
    )
    return SuccessResponse(data=result_dict, msg="查询住址网格列表成功")


@AddressRouter.get("/all", summary="查询住址网格全量列表", response_model=ResponseSchema[list[AddressOutSchema]])
async def get_address_all_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:address:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    search: Annotated[AddressQueryParam, Query()],
) -> JSONResponse:
    result_list: list[AddressOutSchema] = await AddressService(auth, db).get_list(search=search)
    return SuccessResponse(data=result_list, msg="查询住址网格列表成功")


@AddressRouter.post(
    "/create",
    status_code=status.HTTP_201_CREATED,
    summary="创建住址网格",
    response_model=ResponseSchema[AddressOutSchema],
)
async def create_address_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:address:create"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    data: Annotated[AddressCreateSchema, Body(description="住址网格创建参数")],
) -> JSONResponse:
    result_dict: AddressOutSchema = await AddressService(auth, db).create(data=data)
    return SuccessResponse(data=result_dict, msg="创建住址网格成功")


@AddressRouter.put("/update/{id}", summary="修改住址网格", response_model=ResponseSchema[AddressOutSchema])
async def update_address_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:address:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
    data: Annotated[AddressUpdateSchema, Body(description="住址网格修改参数")],
) -> JSONResponse:
    result_dict: AddressOutSchema = await AddressService(auth, db).update(id=id, data=data)
    return SuccessResponse(data=result_dict, msg="修改住址网格成功")


@AddressRouter.delete("/delete", summary="删除住址网格", response_model=ResponseSchema[None])
async def delete_address_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:address:delete"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await AddressService(auth, db).delete(ids=ids)
    return SuccessResponse(msg="删除住址网格成功")


@AddressRouter.patch("/restore", summary="恢复住址网格", response_model=ResponseSchema[None])
async def restore_address_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:address:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await AddressService(auth, db).restore(ids=ids)
    return SuccessResponse(msg="恢复住址网格成功")
