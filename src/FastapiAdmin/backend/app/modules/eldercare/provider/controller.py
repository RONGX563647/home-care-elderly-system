"""服务商 —— HTTP 接口层。

路由前缀 ``/eldercare/provider``，权限标识 ``module_eldercare:provider:*``。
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
    ProviderCreateSchema,
    ProviderOutSchema,
    ProviderQueryParam,
    ProviderUpdateSchema,
)
from .service import ProviderService

ProviderRouter = APIRouter(route_class=OperationLogRoute, prefix="/provider", tags=["居家养老-服务商"])


@ProviderRouter.get("/detail/{id}", summary="获取服务商详情", response_model=ResponseSchema[ProviderOutSchema])
async def get_provider_detail_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:provider:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
) -> JSONResponse:
    result_dict: ProviderOutSchema = await ProviderService(auth, db).detail(id=id)
    return SuccessResponse(data=result_dict, msg="获取服务商详情成功")


@ProviderRouter.get(
    "/detail-by-code/{provider_id}",
    summary="按业务码获取服务商详情",
    response_model=ResponseSchema[ProviderOutSchema],
)
async def get_provider_by_code_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:provider:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    provider_id: Annotated[str, Path(description="服务商业务码", max_length=32)],
) -> JSONResponse:
    result_dict: ProviderOutSchema = await ProviderService(auth, db).detail_by_code(code=provider_id)
    return SuccessResponse(data=result_dict, msg="获取服务商详情成功")


@ProviderRouter.get("/list", summary="分页查询服务商", response_model=ResponseSchema[PageResultSchema[ProviderOutSchema]])
async def get_provider_list_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:provider:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    page: Annotated[PaginationQueryParam, Depends()],
    search: Annotated[ProviderQueryParam, Query()],
) -> JSONResponse:
    result_dict: PageResultSchema[ProviderOutSchema] = await ProviderService(auth, db).page(
        page_no=page.page_no,
        page_size=page.page_size,
        search=search,
        order_by=page.order_by,
    )
    return SuccessResponse(data=result_dict, msg="查询服务商列表成功")


@ProviderRouter.get("/all", summary="查询服务商全量列表", response_model=ResponseSchema[list[ProviderOutSchema]])
async def get_provider_all_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:provider:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    search: Annotated[ProviderQueryParam, Query()],
) -> JSONResponse:
    result_list: list[ProviderOutSchema] = await ProviderService(auth, db).get_list(search=search)
    return SuccessResponse(data=result_list, msg="查询服务商列表成功")


@ProviderRouter.post(
    "/create",
    status_code=status.HTTP_201_CREATED,
    summary="创建服务商",
    response_model=ResponseSchema[ProviderOutSchema],
)
async def create_provider_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:provider:create"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    data: Annotated[ProviderCreateSchema, Body(description="服务商创建参数")],
) -> JSONResponse:
    result_dict: ProviderOutSchema = await ProviderService(auth, db).create(data=data)
    return SuccessResponse(data=result_dict, msg="创建服务商成功")


@ProviderRouter.put("/update/{id}", summary="修改服务商", response_model=ResponseSchema[ProviderOutSchema])
async def update_provider_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:provider:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
    data: Annotated[ProviderUpdateSchema, Body(description="服务商修改参数")],
) -> JSONResponse:
    result_dict: ProviderOutSchema = await ProviderService(auth, db).update(id=id, data=data)
    return SuccessResponse(data=result_dict, msg="修改服务商成功")


@ProviderRouter.delete("/delete", summary="删除服务商", response_model=ResponseSchema[None])
async def delete_provider_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:provider:delete"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await ProviderService(auth, db).delete(ids=ids)
    return SuccessResponse(msg="删除服务商成功")


@ProviderRouter.patch("/restore", summary="恢复服务商", response_model=ResponseSchema[None])
async def restore_provider_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:provider:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await ProviderService(auth, db).restore(ids=ids)
    return SuccessResponse(msg="恢复服务商成功")
